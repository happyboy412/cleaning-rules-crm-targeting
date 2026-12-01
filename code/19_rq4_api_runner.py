"""RQ4 API 실행기 (prereg-v3, D18).

설계: etc/ai_experiment/RQ4_v3_design.md, 설정: etc/ai_experiment/rq4_config.json
- 모델 4종 × 정보 수준 L1·L2·L3 × 반복 n회(1단계 10회, 확대 규칙 충족 시 20회까지).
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
API 키는 환경 변수(ANTHROPIC_API_KEY, OPENAI_API_KEY, GEMINI_API_KEY)에서만 읽는다. 코드·기록에 키를 쓰지 않는다.
"""
import argparse, csv, datetime as dt, hashlib, json, os, random, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AI = ROOT / 'etc' / 'ai_experiment'
CFG = json.loads((AI / 'rq4_config.json').read_text(encoding='utf-8'))
RUNS = AI / 'api_runs'
KST = dt.timezone(dt.timedelta(hours=9))
RECOG_Q = CFG['recognition_question']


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


CALL = {'anthropic': call_anthropic, 'openai': call_openai, 'google': call_gemini}


def settings_record(m):
    return {k: m.get(k) for k in ['provider', 'model_id', 'max_output_tokens', 'effort', 'temperature', 'thinking_level']}


def run(stage, dry, limit):
    plan = list(csv.DictReader((AI / f'plan_stage{stage}.csv').open(encoding='utf-8')))
    if not dry:
        check_frozen()
    RUNS.mkdir(exist_ok=True)
    done = 0
    for row in plan:
        out = RUNS / f"{row['run_id']}.json"
        if out.exists():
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
    frozen 여부와 무관하게 실행할 수 있다(본 실행 120회와 섞이지 않음)."""
    SMOKE.mkdir(exist_ok=True)
    env = {'anthropic': 'ANTHROPIC_API_KEY', 'openai': 'OPENAI_API_KEY', 'google': 'GEMINI_API_KEY'}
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


def list_models():
    if os.environ.get('ANTHROPIC_API_KEY'):
        import anthropic
        print('anthropic:', [x.id for x in anthropic.Anthropic().models.list()])
    if os.environ.get('OPENAI_API_KEY'):
        import openai
        print('openai:', sorted(x.id for x in openai.OpenAI().models.list()))
    if os.environ.get('GEMINI_API_KEY'):
        from google import genai
        print('google:', [x.name for x in genai.Client().models.list()])


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['plan', 'run', 'list-models', 'smoke'])
    ap.add_argument('--stage', type=int, default=1, choices=[1, 2])
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--models', default='', help='smoke에서 검증할 모델 key(쉼표 구분), 비우면 전부')
    a = ap.parse_args()
    if a.cmd == 'plan':
        make_plan(a.stage)
    elif a.cmd == 'run':
        run(a.stage, a.dry_run, a.limit)
    elif a.cmd == 'smoke':
        smoke([k for k in a.models.split(',') if k])
    else:
        list_models()
