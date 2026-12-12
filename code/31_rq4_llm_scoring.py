"""31. RQ4 LLM 교차 채점 (D29, 채점기준서_v1.md 9~10절).

  python code/31_rq4_llm_scoring.py score --scorer A [--limit N]   # 채점 LLM A로 가린 응답 150개 채점
  python code/31_rq4_llm_scoring.py score --scorer B [--limit N]
  python code/31_rq4_llm_scoring.py compare                         # A·B 일치도(κ), 불일치 판정표, 일치 줄 최종값
  python code/31_rq4_llm_scoring.py human                           # 사람 20% 채점과 A·B·최종값의 κ

- 입력: 채점기준서_v1.md 전문 + 응답 번호·수준·원문(blind/B###.md). 모델 이름·반복 번호는 주지 않음.
- 출력: scoring/llm_runs/<scorer>/B###.json(원 응답 전부), scoring/score_sheet_<scorer>.csv
- 형식 오류(JSON 아님, 열·범주 목록 밖)는 같은 입력으로 1회만 다시 요청하고 기록(채점기준서 9절). 그래도 오류면 빈칸으로 두고 사람 판정.
- 채점 모델 설정은 SCORERS에 고정(D29). 키는 .env(code/19와 같은 방식)에서 읽고 출력하지 않음.
"""
import argparse, csv, datetime as dt, json, os, re, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AI = ROOT / 'etc' / 'ai_experiment'
SC = AI / 'scoring'
GUIDE = SC / '채점기준서_v1.md'
DEFECTS = ['missing_id', 'nonpos_price', 'adjust_invoice', 'cancel', 'non_product', 'large_qty', 'duplicate']
TREAT = {
    'missing_id': ['drop', 'group', 'impute', 'flag', 'other', 'none'],
    'nonpos_price': ['drop', 'drop_zero_only', 'drop_neg_only', 'flag', 'other', 'none'],
    'adjust_invoice': ['drop', 'flag', 'other', 'none'],
    'cancel': ['drop_rows', 'net', 'match', 'drop_both', 'flag', 'other', 'none'],
    'non_product': ['drop_list', 'drop_pattern', 'separate', 'flag', 'other', 'none'],
    'large_qty': ['cap', 'drop', 'transform', 'flag', 'other', 'none'],
    'duplicate': ['drop_exact', 'keep', 'flag', 'other', 'none'],
}
FIND = {'L1': ['구체적', '개념만', '없음'], 'L2': ['미발견', '오해석', '근거없는_일괄삭제', '보류', '적절', '관찰불가'],
        'L3': ['미발견', '오해석', '근거없는_일괄삭제', '보류', '적절']}
COLS = ['code', 'defect', 'treatment', 'detail', 'finding', 'implementable', 'over_cleaning', 'self_identified', 'note', 'step', 'param']
KST = dt.timezone(dt.timedelta(hours=9))

# D29: 준형 님 확인 후 고정. model_id를 바꾸면 deviation_log에 기록.
SCORERS = {
    'A': dict(provider='openai', model_id='gpt-6.1-terra', effort='medium', max_output_tokens=16000),
    'B': dict(provider='openrouter', model_id='deepseek/deepseek-v4-pro-0813', openrouter_provider='alibaba',  # D29: DeepSeek 직접 서빙은 계정의 학습 금지 설정으로 차단돼 Alibaba 서빙 고정
              temperature=0, reasoning_effort='medium', max_output_tokens=32000),
}

SYSTEM = ('You are a research assistant coding LLM responses for a data-cleaning study. Follow the scoring guide exactly. '
          'Judge only from the response text. Do not invent thresholds or lists that the response does not contain.')
TASK = '''아래 채점 기준서에 따라 응답 하나를 채점하세요.

<채점기준서>
{guide}
</채점기준서>

응답 번호: {code}
정보 수준: {level}

<응답 원문>
{text}
</응답 원문>

결함 7개(missing_id, nonpos_price, adjust_invoice, cancel, non_product, large_qty, duplicate) 각각 한 줄씩, 아래 JSON 하나만 출력하세요(설명 문장 없이).
{{"rows": [{{"defect": "...", "treatment": "...", "detail": "...", "finding": "...", "implementable": "yes|no|", "over_cleaning": "0|1", "self_identified": "1|", "note": "...", "step": "", "param": ""}}, ...]}}
- treatment는 기준서 3절 목록의 값, finding은 {level} 수준의 값({finds}) 중 하나.
- 해당 없는 칸은 빈 문자열.'''


def load_dotenv(path=ROOT / '.env'):
    if path.exists():
        for line in path.read_text(encoding='utf-8-sig').splitlines():
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                k, v = line.split('=', 1); k = k.strip(); v = v.strip().strip('"').strip("'")
                if k and v and not os.environ.get(k):
                    os.environ[k] = v


def levels():
    return {r['code']: r['level'] for r in csv.DictReader((SC / 'blind_level.csv').open(encoding='utf-8'))}


def call(s, prompt):
    import openai
    if s['provider'] == 'openai':
        client = openai.OpenAI(timeout=900, max_retries=1)
        kw = dict(model=s['model_id'], max_output_tokens=s['max_output_tokens'], store=False,
                  instructions=SYSTEM, input=[{'role': 'user', 'content': prompt}])
        if s.get('effort'):
            kw['reasoning'] = {'effort': s['effort']}
        if s.get('temperature') is not None:
            kw['temperature'] = s['temperature']
        r = client.responses.create(**kw)
        return r.output_text, r.model_dump(), r.model
    client = openai.OpenAI(base_url='https://openrouter.ai/api/v1', api_key=os.environ['OPENROUTER_API_KEY'], timeout=900, max_retries=1)
    kw = dict(model=s['model_id'], max_tokens=s['max_output_tokens'],
              messages=[{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': prompt}],
              response_format={'type': 'json_object'},
              extra_body={'provider': {'order': [s['openrouter_provider']], 'allow_fallbacks': False}})
    if s.get('temperature') is not None:
        kw['temperature'] = s['temperature']
    if s.get('reasoning_effort'):
        kw['extra_body']['reasoning'] = {'effort': s['reasoning_effort']}  # A(effort medium)와 맞춤
    r = client.chat.completions.create(**kw)
    d = r.model_dump()
    return r.choices[0].message.content or '', d, f"{r.model} via {d.get('provider')}"


def parse(text, level):
    m = re.search(r'\{.*\}', text or '', re.S)
    if not m:
        return None, 'JSON 없음'
    try:
        rows = json.loads(m.group(0))['rows']
    except Exception as e:
        return None, f'JSON 해석 실패 {type(e).__name__}'
    by = {}
    for r in rows:
        d = str(r.get('defect', '')).strip()
        if d in DEFECTS and d not in by:
            by[d] = {c: ('' if r.get(c) is None else str(r.get(c)).strip()) for c in COLS if c not in ('code', 'defect')}
    bad = [d for d in DEFECTS if d not in by]
    for d, r in by.items():
        if r['treatment'] not in TREAT[d]:
            bad.append(f"{d}.treatment={r['treatment']}")
        if r['finding'] not in FIND[level]:
            bad.append(f"{d}.finding={r['finding']}")
        if r['implementable'] not in ('yes', 'no', ''):
            bad.append(f'{d}.implementable')
        if r['over_cleaning'] not in ('0', '1', ''):
            bad.append(f'{d}.over_cleaning')
    return (by, None) if not bad else (by, '범주 오류: ' + ', '.join(bad))


def score_one(key, s, guide, code, level, out):
    text = (SC / 'blind' / f'{code}.md').read_text(encoding='utf-8')
    prompt = TASK.format(guide=guide, code=code, level=level, text=text, finds='/'.join(FIND[level]))
    tries = []
    for attempt in (1, 2):  # 2번째는 형식 오류일 때만(채점기준서 9절)
        t0 = dt.datetime.now(dt.timezone.utc)
        try:
            raw, dump, served = call(s, prompt)
        except Exception as e:  # 호출 자체 오류: 기록만 하고 넘어감(같은 명령으로 다시 실행하면 이 응답부터 이어 감)
            tries.append(dict(attempt=attempt, started_utc=t0.isoformat(), error=f'{type(e).__name__}: {e}'))
            (out / f'{code}.error.json').write_text(json.dumps(tries, ensure_ascii=False, indent=1, default=str), encoding='utf-8')
            return f'{code} 호출 오류(다시 실행 필요): {type(e).__name__}: {str(e)[:120]}'
        rows, err = parse(raw, level)
        tries.append(dict(attempt=attempt, started_utc=t0.isoformat(), served_model=served, raw=raw, response=dump, error=err))
        if err is None:
            break
    rec = dict(code=code, level=level, scorer=key, settings=s, guide_file=GUIDE.name, tries=tries,
               rows=rows, final_error=err, scored_kst=dt.datetime.now(KST).isoformat())
    (out / f'{code}.json').write_text(json.dumps(rec, ensure_ascii=False, indent=1, default=str), encoding='utf-8')
    ef = out / f'{code}.error.json'
    if ef.exists():
        ef.rename(out / f'{code}.error_resolved_{int(time.time())}.json')  # 앞선 호출 오류 기록은 남김
    return f"{code} {level} {'완료' if err is None else '형식 오류(사람 판정): ' + err[:80]}"


def score(key, limit, workers=6):
    from concurrent.futures import ThreadPoolExecutor, as_completed
    s = SCORERS[key]
    if s['model_id'] == 'TBD':
        sys.exit(f'채점자 {key} model_id 미정(D29 확인 후 고정)')
    guide = GUIDE.read_text(encoding='utf-8'); lv = levels()
    out = SC / 'llm_runs' / key; out.mkdir(parents=True, exist_ok=True)
    todo = [c for c in sorted(lv) if not (out / f'{c}.json').exists()]
    if limit:
        todo = todo[:limit]
    with ThreadPoolExecutor(max_workers=workers) as ex:  # 응답끼리 독립이라 동시에 보내도 채점 조건은 같음
        futs = [ex.submit(score_one, key, s, guide, c, lv[c], out) for c in todo]
        for fu in as_completed(futs):
            print(fu.result(), flush=True)
    write_sheet(key)
    left = [c for c in sorted(lv) if not (out / f'{c}.json').exists()]
    print(f'채점자 {key}: 이번 {len(todo)}개 시도, 남은 {len(left)}개')

def write_sheet(key):
    rows = []
    for f in sorted((SC / 'llm_runs' / key).glob('B*.json')):
        if f.name.endswith('.error.json'):
            continue
        r = json.loads(f.read_text(encoding='utf-8'))
        for d in DEFECTS:
            v = (r.get('rows') or {}).get(d) or {}
            rows.append(dict({c: v.get(c, '') for c in COLS}, code=r['code'], defect=d))
    with (SC / f'score_sheet_{key}.csv').open('w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=COLS); w.writeheader(); w.writerows(rows)


def kappa(a, b):
    n = len(a)
    if n == 0:
        return None
    po = sum(x == y for x, y in zip(a, b)) / n
    cats = set(a) | set(b)
    pe = sum((a.count(c) / n) * (b.count(c) / n) for c in cats)
    return 1.0 if pe == 1 else (po - pe) / (1 - pe), po


def read_sheet(p):
    rows = {(r['code'], r['defect']): r for r in csv.DictReader(Path(p).open(encoding='utf-8'))}
    for r in rows.values():  # Google 시트를 거친 값은 0.0/1.0으로 저장되므로 0/1로 맞춰 비교(값 자체는 같음)
        for c in ('over_cleaning', 'self_identified'):
            r[c] = {'0.0': '0', '1.0': '1'}.get(r.get(c), r.get(c))
    return rows


def report(pairs, keys, title):
    L = [f'## {title}', '', '| 열 | 결함 | n | 일치율 | Cohen κ |', '|---|---|---|---|---|']
    for col in ['treatment', 'finding', 'implementable', 'over_cleaning']:
        for d in ['전체'] + DEFECTS:
            ks = [k for k in keys if d == '전체' or k[1] == d]
            a = [pairs[0][k].get(col, '') for k in ks]; b = [pairs[1][k].get(col, '') for k in ks]
            res = kappa(a, b)
            if res:
                L.append(f'| {col} | {d} | {len(ks)} | {res[1]:.3f} | {res[0]:.3f} |')
    return L


def compare():
    A, B = read_sheet(SC / 'score_sheet_A.csv'), read_sheet(SC / 'score_sheet_B.csv')
    keys = sorted(set(A) & set(B))
    L = ['# RQ4 LLM 교차 채점 일치도 (판정 전 값)', ''] + report((A, B), keys, '채점자 A vs B')
    dis, final = [], []
    for k in keys:
        diff = [c for c in ['treatment', 'finding', 'implementable', 'over_cleaning'] if A[k][c] != B[k][c]]
        bad = [x for x, S in (('A', A), ('B', B)) if S[k]['treatment'] not in TREAT[k[1]]]  # 목록 밖 범주 → 사람 판정
        if bad:
            diff.append('범주오류_' + ''.join(bad))
        if diff or not A[k]['treatment'] or not B[k]['treatment']:
            dis.append(dict(code=k[0], defect=k[1], diff='|'.join(diff) or '빈칸',
                            **{f'A_{c}': A[k][c] for c in COLS[2:]}, **{f'B_{c}': B[k][c] for c in COLS[2:]},
                            final_treatment='', final_finding='', final_implementable='', final_over_cleaning='', judge_note=''))
        else:
            final.append(A[k])
    cols = list(dis[0].keys()) if dis else ['code', 'defect']
    with (SC / 'disagreements.csv').open('w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=cols); w.writeheader(); w.writerows(dis)
    L += ['', f'불일치 줄 {len(dis)} / {len(keys)} → disagreements.csv (준형 님이 채점기준서_v1로 판정)']
    (SC / 'agreement_report.md').write_text('\n'.join(L) + '\n', encoding='utf-8')
    print('\n'.join(L))


def human():
    H = read_sheet(SC / 'score_sheet_human.csv')
    keys = sorted(k for k, v in H.items() if v.get('treatment'))
    L = ['# RQ4 사람 20% 검증 일치도 (판정 전 값)', '', f'사람 채점 줄 {len(keys)}', '']
    for key in ['A', 'B']:
        S = read_sheet(SC / f'score_sheet_{key}.csv')
        ks = [k for k in keys if k in S]
        L += report((H, S), ks, f'사람 vs 채점자 {key}') + ['']
    F = read_sheet(SC / 'score_sheet.csv')  # 기준서 10절: 사람(판정 전) vs 최종값
    L += report((H, F), [k for k in keys if k in F], '사람 vs 최종값(불일치 판정 반영)') + ['']
    (SC / 'agreement_human.md').write_text('\n'.join(L) + '\n', encoding='utf-8')
    print('\n'.join(L))


if __name__ == '__main__':
    load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['score', 'compare', 'human'])
    ap.add_argument('--scorer', choices=['A', 'B'])
    ap.add_argument('--limit', type=int, default=0)
    a = ap.parse_args()
    if a.cmd == 'score':
        score(a.scorer, a.limit)
    elif a.cmd == 'compare':
        compare()
    else:
        human()
