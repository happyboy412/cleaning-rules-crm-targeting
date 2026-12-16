"""RQ4 2단계(반복 11~20회) 추가 비용 추정: 1단계 150회의 실제 토큰 사용량 기준 (API 호출 없음)
  python code/35_rq4_stage2_cost.py → etc/ai_experiment/stage2_cost.md
상한 = 정가(캐시 할인 없음). OpenAI·Google은 1단계에서 입력 대부분이 자동 캐시로 처리돼 실제 청구는 더 낮을 수 있으나, 할인은 보장되지 않아 상한만 쓴다.
Gemma는 OpenRouter가 응답에 적어 준 실제 청구액(usage.cost).
"""
import importlib.util
import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
AI = ROOT / 'etc' / 'ai_experiment'
PRICE = {'claude_top': (8, 40), 'claude_mid': (2, 10), 'gpt_top': (8, 40), 'gemini_top': (4, 20)}  # $/100만 토큰, code/26과 같은 표
COMPANY = {'claude_top': 'Anthropic', 'claude_mid': 'Anthropic', 'gpt_top': 'OpenAI', 'gemini_top': 'Google', 'gemma': 'OpenRouter'}
CELLS = [('claude_top', 'L2'), ('gemma', 'L1'), ('gemma', 'L2')]  # escalation_decision.md에서 기준에 걸린 3개


def tokens(t):
    if 'usage_metadata' in t and t['usage_metadata']:
        u = t['usage_metadata']; return u['prompt_token_count'], (u.get('candidates_token_count') or 0) + (u.get('thoughts_token_count') or 0), 0
    u = t['usage']
    if 'prompt_tokens' in u:
        return u['prompt_tokens'], u['completion_tokens'], u.get('cost') or 0
    return u['input_tokens'] + (u.get('cache_read_input_tokens') or 0) + (u.get('cache_creation_input_tokens') or 0), u['output_tokens'], 0


def main():
    rows = []
    for f in sorted((AI / 'api_runs').glob('L?_*_r??.json')):
        j = json.loads(f.read_text(encoding='utf-8')); k = j['model_key']; c = 0
        for t in ('turn1', 'turn2'):
            if not j.get(t):
                continue
            i, o, bill = tokens(j[t])
            c += bill if k == 'gemma' else (i * PRICE[k][0] + o * PRICE[k][1]) / 1e6
        rows.append((COMPANY[k], k, j['level'], c))
    d = pd.DataFrame(rows, columns=['company', 'model', 'level', 'usd'])
    assert len(d) == 150
    three = d[[(m, l) in CELLS for m, l in zip(d.model, d.level)]]
    a, b = d.groupby('company').usd.sum(), three.groupby('company').usd.sum()
    md = ['# RQ4 2단계 추가 비용 추정 (2026-12-13, 1단계 실제 사용량 × 정가)', '',
          '| 회사 | 전체 확대 150회 | 3개 조건만 30회 |', '|---|---|---|']
    md += [f'| {c} | ${a[c]:.2f} | ${b.get(c, 0):.2f} |' for c in a.index]
    md += [f'| 실험 합계 | ${a.sum():.2f} | ${b.sum():.2f} |', '', '모델 × 수준별 10회 비용:', '', d.pivot_table(index='model', columns='level', values='usd', aggfunc='sum').round(2).to_string(), '',
           f'실행 1회 최댓값: ' + ', '.join(f'{m} ${v:.2f}' for m, v in d.groupby('model').usd.max().items())]
    (AI / 'stage2_cost.md').write_text('\n'.join(md) + '\n', encoding='utf-8'); print('\n'.join(md))


if __name__ == '__main__':
    main()
