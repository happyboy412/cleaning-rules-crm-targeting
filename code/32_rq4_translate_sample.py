"""32. RQ4 사람 채점 표본 30개 응답의 한국어 직역본 (D30, 읽기 보조용).

  python code/32_rq4_translate_sample.py            # 표본 30개 번역 (이미 있는 번호는 건너뜀)
  python code/32_rq4_translate_sample.py --limit 1  # 1개만 시험
  python code/32_rq4_translate_sample.py --set adjudication  # 불일치판정 대상 응답(134개) 번역·합본

- 입력: scoring/human_sample_codes.csv, scoring/blind/B###.md (모델 이름 가린 원문)
- 출력: scoring/blind_ko/B###.md, scoring/blind_ko/응답원문_한국어번역.md (30개 합본)
- 번역 모델은 실험 대상(RQ4 5개)·채점 모델(A·B)과 겹치지 않게 고름. 판정·요약·보충 없이 직역만 지시.
- 채점은 영어 원문 기준이고 번역은 읽기 보조. 키는 .env에서 읽고 출력하지 않음.
"""
import argparse, csv, json, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SC = ROOT / 'etc' / 'ai_experiment' / 'scoring'
OUT = SC / 'blind_ko'
MODEL = dict(model_id='gpt-6.2-sol', effort='low', max_output_tokens=32000)  # D30
INSTR = ('Translate the following markdown text into Korean, literally and completely. '
         'Keep the markdown structure, numbering, code, column names, item codes, numbers, thresholds and formulas exactly as they are. '
         'Do not summarize, omit, add explanations, evaluate, or correct anything. Output only the translation.')


def load_dotenv(path=ROOT / '.env'):
    import os
    if path.exists():
        for line in path.read_text(encoding='utf-8-sig').splitlines():
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                k, v = line.split('=', 1); k = k.strip(); v = v.strip().strip('"').strip("'")
                if k and v and not os.environ.get(k):
                    os.environ[k] = v


def one(code):
    dst = OUT / f'{code}.md'
    if dst.exists():
        return code, 'skip'
    import openai
    src = (SC / 'blind' / f'{code}.md').read_text(encoding='utf-8')
    r = openai.OpenAI(timeout=900, max_retries=2).responses.create(
        model=MODEL['model_id'], instructions=INSTR, input=[{'role': 'user', 'content': src}],
        reasoning={'effort': MODEL['effort']}, max_output_tokens=MODEL['max_output_tokens'], store=False)
    if r.status != 'completed':
        return code, f'미완료 {r.status}'
    dst.write_text(r.output_text.strip() + '\n', encoding='utf-8')
    return code, f'ok {r.usage.input_tokens}/{r.usage.output_tokens}'


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--limit', type=int)
    ap.add_argument('--set', choices=['human', 'adjudication', 'human_s2', 'adjudication_s2'], default='human')
    a = ap.parse_args()
    load_dotenv(); OUT.mkdir(exist_ok=True)
    s2 = '_s2' if a.set.endswith('_s2') else ''; tag = '2단계_' if s2 else ''  # 2단계(D32)
    if a.set.startswith('human'):
        rows = list(csv.DictReader((SC / f'human_sample_codes{s2}.csv').open(encoding='utf-8-sig')))
        combined = f'{tag}응답원문_한국어번역.md'
    else:
        lv = {r['code']: r['level'] for r in csv.DictReader((SC / 'blind_level.csv').open(encoding='utf-8-sig'))}
        codes = sorted({r['code'] for r in csv.DictReader((SC / f'disagreements{s2}.csv').open(encoding='utf-8-sig'))})
        rows = [{'code': c, 'level': lv[c]} for c in codes]
        combined = f'{tag}불일치판정_응답원문_한국어번역.md'
    codes = [r['code'] for r in rows][:a.limit]
    with ThreadPoolExecutor(6) as ex:
        for code, msg in ex.map(one, codes):
            print(code, msg, flush=True)
    parts = ['# 응답 원문 한국어 번역 (읽기 보조용)\n\n채점은 영어 원문이 기준이에요. 번역이 애매하면 원문을 봐 주세요. '
             f'번역: {MODEL["model_id"]}(실험·채점 모델과 다른 모델), 직역만 지시.\n']
    for r in rows:
        p = OUT / f"{r['code']}.md"
        body = p.read_text(encoding='utf-8') if p.exists() else '(번역 없음)\n'
        body = body.replace(f"# {r['code']}\n", '', 1).strip()
        parts.append(f"\n---\n\n# {r['code']} ({r['level']})\n\n{body}\n")
    (OUT / combined).write_text(''.join(parts), encoding='utf-8')


if __name__ == '__main__':
    main()
