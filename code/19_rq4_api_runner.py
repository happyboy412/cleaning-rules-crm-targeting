"""RQ4 API 실행기 (prereg-v3, D18).

설계: etc/ai_experiment/RQ4_v3_design.md, 설정: etc/ai_experiment/rq4_config.json
- 모델 5종(D26: 각 사 최상위 3 + Claude 중간 등급 + Gemma) × 정보 수준 L1·L2·L3 × 반복 n회(1단계 10회, 확대 규칙 충족 시 20회까지).
- 실행 순서는 고정 시드로 섞은 계획 파일(plan_stage{N}.csv)을 따른다. 계획 파일은 실행 전에 커밋한다.
- 실행마다 새 요청(이전 대화 없음). 1턴 = 프롬프트 파일 원문 그대로, 2턴 = 같은 대화에서 데이터셋 인지 질문.
- 기록: etc/ai_experiment/api_runs/{run_id}.json 에 요청 설정, 응답 원문, 응답이 알려 준 모델 버전,
  토큰 수, 시작·종료 시각(UTC와 KST), SDK 버전을 남긴다. 이미 기록이 있는 run_id는 다시 실행하지 않는다.

사용:
  python code/19_rq4_api_runner.py plan --stage 1          # 계획 파일 생성 (API 키 불필요)
  python code/19_rq4_api_runner.py list-models             # 각 회사에서 쓸 수 있는 모델 이름 확인 (키 필요)
  python code/19_rq4_api_runner.py run --stage 1 --dry-run # 요청 내용만 점검, 호출 안 함
  python code/19_rq4_api_runner.py run --stage 1 [--limit N]
  python code/19_rq4_api_runner.py smoke [--models claude,gpt]  # 소량 호출로 파이프라인만 검증 (D21, 키 필요)
  python code/19_rq4_api_runner.py freeze --ids claude_top=...,claude_mid=...,gpt_top=...,gemini_top=...,gemma=...  # 모델 ID·고정일 기록, frozen=true (D25)
  python code/19_rq4_api_runner.py mock-test               # 키 없이 회사별 호출 코드 경로 전체 점검(가짜 SDK, 임시 폴더) (D25)
  python code/19_rq4_api_runner.py check-limits            # 생성 없이 L1~L3 프롬프트 토큰 수 vs 모델 입력 한도 확인 (12/03, Gemma 입력 한도 위험)
API 키는 환경 변수(ANTHROPIC_API_KEY, OPENAI_API_KEY, GEMINI_API_KEY)에서만 읽는다. 저장소 루트의 .env 파일이 있으면
그 값을 환경 변수로 읽어 들인다(이미 있는 환경 변수는 덮어쓰지 않음, .env는 .gitignore에 등록, 값은 출력·기록하지 않음).
코드·기록에 키를 쓰지 않는다.
"""
import argparse, csv, datetime as dt, hashlib, json, os, random, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AI = ROOT / 'etc' / 'ai_experiment'
CFG = json.loads((AI / 'rq4_config.json').read_text(encoding='utf-8'))
RUNS = AI / 'api_runs'
KST = dt.timezone(dt.timedelta(hours=9))
RECOG_Q = CFG['recognition_question']


def load_dotenv(path=ROOT / '.env'):
    """KEY=VALUE 줄만 읽는 최소 .env 로더(외부 패키지 없음). 이미 설정된 환경 변수는 그대로 둔다. 값은 출력하지 않는다."""
    if not path.exists():
        return []
    got = []
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        k, v = line.split('=', 1)
        k = k.strip().removeprefix('export ').strip(); v = v.strip().strip('"').strip("'")
        if k and v and not os.environ.get(k):
            os.environ[k] = v; got.append(k)
    return got


load_dotenv()


def stop_info(provider, r):
    """응답이 출력 한도에서 잘렸는지 기록(조건은 바꾸지 않음, 재시도하지 않음). 잘림 = True."""
    try:
        if provider == 'anthropic':
            why = r.get('stop_reason') if isinstance(r, dict) else getattr(r, 'stop_reason', None)
            return why, why == 'max_tokens'
        if provider == 'openai':
            st = r.get('status') if isinstance(r, dict) else getattr(r, 'status', None)
            det = r.get('incomplete_details') if isinstance(r, dict) else getattr(r, 'incomplete_details', None)
            return f'{st} {det or ""}'.strip(), st == 'incomplete'
        if provider == 'openrouter':
            ch = (r.get('choices') or [{}])[0]
            fr = ch.get('finish_reason')
            return str(fr), fr == 'length'
        cands = (r.get('candidates') if isinstance(r, dict) else getattr(r, 'candidates', None)) or []
        fr = (cands[0].get('finish_reason') if isinstance(cands[0], dict) else getattr(cands[0], 'finish_reason', None)) if cands else None
        return str(fr), 'MAX_TOKENS' in str(fr)
    except Exception as e:  # 기록용 보조 정보라 실패해도 실행은 계속
        return f'unknown ({type(e).__name__})', None


def prompt_text(level):
    return (AI / f'{level}_prompt.txt').read_text(encoding='utf-8')


def sha(s):
    return hashlib.sha256(s.encode('utf-8')).hexdigest()


def make_plan(stage):
    """stage 1: 반복 1~10, stage 2: 반복 11~20 (확대 규칙 충족 시에만 사용)."""
    reps = range(1, 11) if stage == 1 else range(11, 21)
    rows = [dict(model_key=m['key'], level=lv, rep=r) for m in CFG['models'] for lv in CFG['levels'] for r in reps]
    rng = random.Random(CFG['order_seed'] + stage)
    rng.shuffle(rows)
    for i, r in enumerate(rows, 1):
        r['order'] = i
        r['run_id'] = f"{r['level']}_{r['model_key']}_r{r['rep']:02d}"
    p = AI / f'plan_stage{stage}.csv'
    with p.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=['order', 'run_id', 'model_key', 'level', 'rep'])
        w.writeheader(); w.writerows(rows)
    print(f'{p} : {len(rows)}회')


def model_cfg(key):
    return next(m for m in CFG['models'] if m['key'] == key)


def check_frozen():
    bad = [m['key'] for m in CFG['models'] if not m.get('model_id') or m['model_id'].startswith('TBD')]
    if bad or not CFG.get('frozen'):
        sys.exit(f'설정이 고정되지 않음(frozen=false 또는 model_id 미정: {bad}). '
                 'list-models로 확인해 rq4_config.json에 적고 frozen=true로 커밋한 뒤 실행.')


# ---------- 회사별 호출: 같은 대화 2턴(본 질문 → 인지 질문) ----------
def call_anthropic(m, text):
    import anthropic
    client = anthropic.Anthropic()  # ANTHROPIC_API_KEY
    kw = dict(model=m['model_id'], max_tokens=m['max_output_tokens'],
              thinking={'type': 'adaptive'}, output_config={'effort': m['effort']})
    msgs = [{'role': 'user', 'content': text}]
    r1 = client.messages.create(messages=msgs, **kw)
    if r1.stop_reason == 'refusal':
        return dict(turn1=r1.model_dump(), turn2=None, answer=None, recognition=None, served_model=r1.model)
    ans = ''.join(b.text for b in r1.content if b.type == 'text')
    msgs2 = msgs + [{'role': 'assistant', 'content': r1.content}, {'role': 'user', 'content': RECOG_Q}]
    r2 = client.messages.create(messages=msgs2, **kw)
    rec = ''.join(b.text for b in r2.content if b.type == 'text')
    return dict(turn1=r1.model_dump(), turn2=r2.model_dump(), answer=ans, recognition=rec, served_model=r1.model,
                sdk=f'anthropic {anthropic.__version__}')


def call_openai(m, text):
    import openai
    client = openai.OpenAI()  # OPENAI_API_KEY
    kw = dict(model=m['model_id'], max_output_tokens=m['max_output_tokens'], store=False)
    if m.get('effort'):
        kw['reasoning'] = {'effort': m['effort']}
    if m.get('temperature') is not None:
        kw['temperature'] = m['temperature']
    r1 = client.responses.create(input=[{'role': 'user', 'content': text}], **kw)
    ans = r1.output_text
    r2 = client.responses.create(input=[{'role': 'user', 'content': text},
                                        {'role': 'assistant', 'content': ans},
                                        {'role': 'user', 'content': RECOG_Q}], **kw)
    return dict(turn1=r1.model_dump(), turn2=r2.model_dump(), answer=ans, recognition=r2.output_text,
                served_model=r1.model, sdk=f'openai {openai.__version__}')


def call_gemini(m, text):
    from google import genai
    from google.genai import types
    client = genai.Client()  # GEMINI_API_KEY
    cfg = dict(max_output_tokens=m['max_output_tokens'])
    if m.get('temperature') is not None:
        cfg['temperature'] = m['temperature']
    if m.get('thinking_level'):
        cfg['thinking_config'] = types.ThinkingConfig(thinking_level=m['thinking_level'])
    conf = types.GenerateContentConfig(**cfg)
    c1 = [types.Content(role='user', parts=[types.Part(text=text)])]
    r1 = client.models.generate_content(model=m['model_id'], contents=c1, config=conf)
    ans = r1.text or ''
    c2 = c1 + [types.Content(role='model', parts=[types.Part(text=ans)]),
               types.Content(role='user', parts=[types.Part(text=RECOG_Q)])]
    r2 = client.models.generate_content(model=m['model_id'], contents=c2, config=conf)
    return dict(turn1=r1.model_dump(mode='json'), turn2=r2.model_dump(mode='json'), answer=ans,
                recognition=r2.text, served_model=getattr(r1, 'model_version', None) or m['model_id'],
                sdk='google-genai')


def call_openrouter(m, text):
    """D28(2026-12-04): Gemma는 Gemini API Tier 1의 분당 입력 16,000토큰 한도로 L2·L3를 보낼 수 없어
    OpenRouter(같은 공개 가중치 gemma-4-31b-it)로 호출. 서비스 업체 한 곳에 고정하고 다른 업체로 넘기지 않음."""
    import openai
    client = openai.OpenAI(base_url='https://openrouter.ai/api/v1', api_key=os.environ['OPENROUTER_API_KEY'])
    kw = dict(model=m['model_id'], max_tokens=m['max_output_tokens'],
              extra_body={'provider': {'order': [m['openrouter_provider']], 'allow_fallbacks': False}})
    if m.get('temperature') is not None:
        kw['temperature'] = m['temperature']
    msgs = [{'role': 'user', 'content': text}]
    r1 = client.chat.completions.create(messages=msgs, **kw)
    ans = r1.choices[0].message.content or ''
    r2 = client.chat.completions.create(messages=msgs + [{'role': 'assistant', 'content': ans},
                                                         {'role': 'user', 'content': RECOG_Q}], **kw)
    d1, d2 = r1.model_dump(), r2.model_dump()
    return dict(turn1=d1, turn2=d2, answer=ans, recognition=r2.choices[0].message.content,
                served_model=f"{r1.model} via {d1.get('provider')}", sdk=f'openai {openai.__version__} (OpenRouter)')


CALL = {'anthropic': call_anthropic, 'openai': call_openai, 'google': call_gemini, 'openrouter': call_openrouter}


def settings_record(m):
    return {k: m.get(k) for k in ['provider', 'model_id', 'max_output_tokens', 'effort', 'temperature', 'thinking_level', 'openrouter_provider']}


def run(stage, dry, limit, skip=(), cells=()):
    plan = list(csv.DictReader((AI / f'plan_stage{stage}.csv').open(encoding='utf-8')))
    if not dry:
        check_frozen()
    RUNS.mkdir(exist_ok=True)
    done = 0
    for row in plan:
        out = RUNS / f"{row['run_id']}.json"
        if out.exists() or row['model_key'] in skip:  # skip: 실행 순서·설정은 그대로, 해당 모델만 보류(D27 Gemma 한도)
            continue
        if cells and f"{row['model_key']}-{row['level']}" not in cells:  # 일부 조건만 확대할 때(순서·설정 그대로). 사전 규칙은 전체 확대
            continue
        m = model_cfg(row['model_key']); text = prompt_text(row['level'])
        rec = dict(run_id=row['run_id'], order=int(row['order']), stage=stage, level=row['level'], rep=int(row['rep']),
                   model_key=m['key'], settings=settings_record(m), prompt_file=f"{row['level']}_prompt.txt",
                   prompt_sha256=sha(text), recognition_question=RECOG_Q, config_sha256=sha(json.dumps(CFG, sort_keys=True)))
        if dry:
            print(f"[dry] {row['order']:>3} {row['run_id']:<24} {m['provider']:<9} {m.get('model_id')} "
                  f"prompt {len(text):,}자 sha {rec['prompt_sha256'][:10]}")
            done += 1
        else:
            t0 = dt.datetime.now(dt.timezone.utc)
            try:
                res = CALL[m['provider']](m, text); rec['status'] = 'ok'
            except Exception as e:  # 실패도 기록하고 멈춤 (조건을 바꾸지 않기 위해 자동 재시도는 하지 않음)
                res = {'error': f'{type(e).__name__}: {e}'}; rec['status'] = 'error'
            t1 = dt.datetime.now(dt.timezone.utc)
            rec.update(started_utc=t0.isoformat(), finished_utc=t1.isoformat(),
                       started_kst=t0.astimezone(KST).isoformat(), **res)
            if rec['status'] == 'ok':
                rec['turn1_stop'], rec['turn1_truncated'] = stop_info(m['provider'], res.get('turn1') or {})
                if rec['turn1_truncated']:
                    print(f"  [주의] {row['run_id']}: 출력 한도에서 잘림({rec['turn1_stop']}). 재시도하지 않고 그대로 기록함")
            if rec['status'] == 'error':
                (RUNS / f"{row['run_id']}.error.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding='utf-8')
                sys.exit(f"오류로 멈춤: {row['run_id']} {res['error']}")
            out.write_text(json.dumps(rec, ensure_ascii=False, indent=1, default=str), encoding='utf-8')
            print(f"{row['order']:>3} {row['run_id']} 완료, 응답 모델 {rec.get('served_model')}")
            done += 1
            time.sleep(CFG.get('pause_seconds', 2))
        if limit and done >= limit:
            break
    print(f'처리 {done}회')


SMOKE_PROMPT = 'This is a connectivity test. Reply with exactly one word: OK'
SMOKE = AI / 'smoke_runs'


def smoke(keys):
    """소량 호출 검증(2026-12-01 지도교수 지시, D21). 연구 프롬프트(L1~L3)는 보내지 않는다.
    모델마다 중립 문장 1회(2턴 구조 그대로) → 키·모델 ID·샘플링 설정이 API에서 받아들여지는지, 기록 항목
    (응답 모델 버전·토큰 수·시각·SDK)이 빠짐없이 남는지만 확인. 결과는 smoke_runs/에 따로 두고 분석에 쓰지 않는다.
    frozen 여부와 무관하게 실행할 수 있다(본 실행과 섞이지 않음)."""
    SMOKE.mkdir(exist_ok=True)
    env = {'anthropic': 'ANTHROPIC_API_KEY', 'openai': 'OPENAI_API_KEY', 'google': 'GEMINI_API_KEY', 'openrouter': 'OPENROUTER_API_KEY'}
    ok_all = True; n = 0
    for m in CFG['models']:
        if keys and m['key'] not in keys:
            continue
        if not os.environ.get(env[m['provider']]):
            print(f"[건너뜀] {m['key']}: {env[m['provider']]} 없음"); continue
        if not m.get('model_id') or m['model_id'].startswith('TBD'):
            print(f"[건너뜀] {m['key']}: model_id 미정(list-models로 확인 후 rq4_config.json에 기입)"); continue
        n += 1
        t0 = dt.datetime.now(dt.timezone.utc)
        try:
            res = CALL[m['provider']](m, SMOKE_PROMPT); status = 'ok'
        except Exception as e:
            res = {'error': f'{type(e).__name__}: {e}'}; status = 'error'
        t1 = dt.datetime.now(dt.timezone.utc)
        rec = dict(model_key=m['key'], settings=settings_record(m), prompt=SMOKE_PROMPT, status=status,
                   started_utc=t0.isoformat(), finished_utc=t1.isoformat(), started_kst=t0.astimezone(KST).isoformat(), **res)
        name = f"smoke_{m['key']}_{t0.strftime('%Y%m%dT%H%M%SZ')}.json"
        (SMOKE / name).write_text(json.dumps(rec, ensure_ascii=False, indent=1, default=str), encoding='utf-8')
        missing = [k for k in ['served_model', 'answer', 'turn1', 'turn2', 'recognition', 'sdk'] if not rec.get(k)]
        ok = status == 'ok' and not missing
        ok_all &= ok
        print(f"[{'통과' if ok else '실패'}] {m['key']}: 응답 모델 {rec.get('served_model')}, 답 {str(rec.get('answer'))[:20]!r}, "
              f"빠진 항목 {missing or '없음'}{', 오류 ' + res['error'] if status == 'error' else ''} → {name}")
    print(f'소량 검증 {n}건 실행: ' + ('실행 없음(키·model_id 확인)' if n == 0 else '통과' if ok_all else '실패 항목 있음'))


def freeze(ids):
    """model_id 전부를 적고 frozen=true, 고정 시각(UTC·KST)을 기록(D25). 응답을 보기 전에 실행하고 바로 커밋한다."""
    p = AI / 'rq4_config.json'
    cfg = json.loads(p.read_text(encoding='utf-8'))
    pairs = dict(x.split('=', 1) for x in ids.split(',') if x)
    keys = {m['key'] for m in cfg['models']}
    if set(pairs) != keys:
        sys.exit(f'모델 {len(keys)}종 모두 필요: {sorted(keys)} (받은 것 {sorted(pairs)})')
    for m in cfg['models']:
        m['model_id'] = pairs[m['key']]
    now = dt.datetime.now(dt.timezone.utc)
    cfg['frozen'] = True
    cfg['frozen_at_utc'], cfg['frozen_at_kst'] = now.isoformat(), now.astimezone(KST).isoformat()
    p.write_text(json.dumps(cfg, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print('고정:', pairs, cfg['frozen_at_kst'], '→ 바로 git commit 하고 수정 기록에 남길 것')


def _install_fake_sdks():
    """키 없이 호출 코드 경로를 점검하기 위한 가짜 SDK(응답 구조만 흉내 냄). 실제 API 동작을 보장하지는 않는다."""
    import types as T
    class Obj(dict):
        __getattr__ = dict.get
        def model_dump(self, **k): return dict(self)
    # anthropic
    an = T.ModuleType('anthropic'); an.__version__ = 'fake'
    class AMsgs:
        def create(self, **kw):
            assert kw['model'] and kw['max_tokens'] and kw['output_config']['effort'] and kw['thinking']['type'] == 'adaptive'
            assert 'temperature' not in kw
            last = kw['messages'][-1]['content']
            return Obj(stop_reason='end_turn', model=kw['model'] + '-served',
                       content=[Obj(type='thinking', thinking='...'), Obj(type='text', text='MOCK rules' if 'recognize' not in str(last) else 'MOCK: Online Retail II')])
    class AC:
        def __init__(self): self.messages = AMsgs(); self.models = Obj(list=lambda: [Obj(id='fake-claude')])
    an.Anthropic = AC
    # openai
    oa = T.ModuleType('openai'); oa.__version__ = 'fake'
    class OResp:
        def create(self, **kw):
            assert kw['model'] and kw['max_output_tokens'] and kw['store'] is False
            last = kw['input'][-1]['content']
            return Obj(model=kw['model'] + '-served', output_text='MOCK rules' if 'recognize' not in last else 'MOCK: no')
    class OC:
        def __init__(self): self.responses = OResp(); self.models = Obj(list=lambda: [Obj(id='fake-gpt')])
    oa.OpenAI = OC
    # google.genai
    g = T.ModuleType('google'); gg = T.ModuleType('google.genai'); gt = T.ModuleType('google.genai.types')
    class Part(Obj):
        def __init__(self, text=None): super().__init__(text=text)
    class Content(Obj):
        def __init__(self, role=None, parts=None): super().__init__(role=role, parts=parts)
    class GenerateContentConfig(Obj):
        def __init__(self, **k): super().__init__(**k)
    class ThinkingConfig(Obj):
        def __init__(self, **k): super().__init__(**k)
    gt.Part, gt.Content, gt.GenerateContentConfig, gt.ThinkingConfig = Part, Content, GenerateContentConfig, ThinkingConfig
    class GModels:
        def generate_content(self, model, contents, config):
            assert model and config['max_output_tokens'] and config.get('temperature') == 1.0
            last = contents[-1]['parts'][0]['text']
            return Obj(text='MOCK rules' if 'recognize' not in last else 'MOCK: maybe', model_version=model + '-served')
        def list(self): return [Obj(name='fake-gemini')]
    class GC:
        def __init__(self): self.models = GModels()
    gg.Client, gg.types = GC, gt
    g.genai = gg
    sys.modules.update({'anthropic': an, 'openai': oa, 'google': g, 'google.genai': gg, 'google.genai.types': gt})


def mock_test():
    """가짜 SDK로 plan의 1단계 전체(모델 수 × 3수준 × 10회)를 임시 폴더에 실행 → 기록 항목 점검 → 21 blind까지 연결 확인(D25)."""
    import tempfile, importlib.util
    global RUNS, CFG
    _install_fake_sdks()
    td = Path(tempfile.mkdtemp())
    RUNS = td / 'api_runs'
    CFG = dict(CFG, frozen=True, pause_seconds=0,
               models=[dict(m, model_id=m['model_id'] if not m['model_id'].startswith('TBD') else f"fake-{m['key']}") for m in CFG['models']])
    run(1, False, 0)
    recs = [json.loads(p.read_text(encoding='utf-8')) for p in sorted(RUNS.glob('*.json'))]
    assert all('turn1_stop' in r for r in recs), 'turn1_stop 누락'
    need = ['run_id', 'settings', 'prompt_sha256', 'config_sha256', 'started_utc', 'started_kst', 'served_model', 'answer', 'recognition', 'sdk', 'turn1', 'turn2']
    bad = [(r['run_id'], k) for r in recs for k in need if not r.get(k)]
    cells = {(r['model_key'], r['level']) for r in recs}
    nm = len(CFG['models']); N = nm * len(CFG['levels']) * CFG['reps_stage1']
    assert len(recs) == N and not bad and len(cells) == nm * len(CFG['levels']), (len(recs), bad[:5], len(cells))
    spec = importlib.util.spec_from_file_location('b21', ROOT / 'code' / '21_rq4_blind.py')
    b21 = importlib.util.module_from_spec(spec); spec.loader.exec_module(b21)
    b21.blind(runs=RUNS, sc=td / 'scoring')
    n_blind = len(list((td / 'scoring' / 'blind').glob('*.md')))
    assert n_blind == N, n_blind
    print(f'mock-test ok: {N}회 기록(모델 {nm} × 수준 3 × 10회), 필수 항목 누락 0, 가리기 파일 {n_blind}개 ({td})')


def check_limits():
    """생성 호출 없이(요금 거의 없음) 프롬프트 토큰 수와 모델 입력 한도를 비교. 1턴 프롬프트 + 2턴(응답 최대치 + 인지 질문)이 들어가는지 본다."""
    texts = {lv: prompt_text(lv) for lv in CFG['levels']}
    for m in CFG['models']:
        if not m.get('model_id') or m['model_id'].startswith('TBD'):
            print(f"[건너뜀] {m['key']}: model_id 미정"); continue
        try:
            if m['provider'] == 'google':
                if not os.environ.get('GEMINI_API_KEY'): print(f"[건너뜀] {m['key']}: GEMINI_API_KEY 없음"); continue
                from google import genai
                c = genai.Client(); info = c.models.get(model=m['model_id'])
                lim = getattr(info, 'input_token_limit', None)
                for lv, t in texts.items():
                    n = c.models.count_tokens(model=m['model_id'], contents=t).total_tokens
                    need = n + m['max_output_tokens'] + 50
                    ok = lim is None or need <= lim
                    print(f"[{'통과' if ok else '초과'}] {m['key']} {lv}: 프롬프트 {n:,} 토큰, 2턴 필요 약 {need:,} / 입력 한도 {lim}")
            elif m['provider'] == 'anthropic':
                if not os.environ.get('ANTHROPIC_API_KEY'): print(f"[건너뜀] {m['key']}: ANTHROPIC_API_KEY 없음"); continue
                import anthropic
                c = anthropic.Anthropic()
                for lv, t in texts.items():
                    n = c.messages.count_tokens(model=m['model_id'], messages=[{'role': 'user', 'content': t}]).input_tokens
                    print(f"[확인] {m['key']} {lv}: 프롬프트 {n:,} 토큰 (2턴 필요 약 {n + m['max_output_tokens'] + 50:,})")
            else:
                print(f"[참고] {m['key']}: OpenAI는 토큰 계산 호출 없이 문자 수로만 표시 "
                      + ', '.join(f'{lv} {len(t):,}자' for lv, t in texts.items()))
        except Exception as e:
            print(f"[오류] {m['key']}: {type(e).__name__}: {e}")


def list_models():
    if os.environ.get('ANTHROPIC_API_KEY'):
        import anthropic
        print('anthropic:', [x.id for x in anthropic.Anthropic().models.list()])
    if os.environ.get('OPENAI_API_KEY'):
        import openai
        print('openai:', sorted(x.id for x in openai.OpenAI().models.list()))
    if os.environ.get('GEMINI_API_KEY'):
        from google import genai
        gc = genai.Client()  # 변수로 잡아 둬야 목록을 읽는 중에 클라이언트가 닫히지 않음(google-genai 3.x)
        print('google:', [x.name for x in gc.models.list()])


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['plan', 'run', 'list-models', 'smoke', 'freeze', 'mock-test', 'check-limits'])
    ap.add_argument('--ids', default='', help='freeze: claude_top=...,claude_mid=...,gpt_top=...,gemini_top=...,gemma=...')
    ap.add_argument('--stage', type=int, default=1, choices=[1, 2])
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--skip', default='', help='run에서 보류할 모델 key(쉼표 구분). 순서·설정은 바뀌지 않음')
    ap.add_argument('--cells', default='', help='run에서 이 조건만(쉼표 구분, 예: claude_top-L2,gemma-L1)')
    ap.add_argument('--models', default='', help='smoke에서 검증할 모델 key(쉼표 구분), 비우면 전부')
    a = ap.parse_args()
    if a.cmd == 'plan':
        make_plan(a.stage)
    elif a.cmd == 'run':
        run(a.stage, a.dry_run, a.limit, tuple(x for x in a.skip.split(',') if x), tuple(x for x in a.cells.split(',') if x))
    elif a.cmd == 'freeze':
        freeze(a.ids)
    elif a.cmd == 'mock-test':
        mock_test()
    elif a.cmd == 'smoke':
        smoke([k for k in a.models.split(',') if k])
    elif a.cmd == 'check-limits':
        check_limits()
    else:
        list_models()
