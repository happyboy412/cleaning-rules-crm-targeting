"""26. RQ4 비용 추정 (API 호출 없음, D22). 프롬프트 파일 글자 수로 토큰을 추정하고 가격표로 1단계(10회)·확대(20회) 비용을 계산.

가정(보수적): 토큰 ≈ 글자 ÷ 3.2. 1턴 출력(추론 포함) 8,000토큰, 그중 화면 답 3,000토큰.
2턴(인지 질문) 입력 = 프롬프트 + 화면 답 + 질문, 출력 500토큰(추론 포함). 프롬프트 캐시 할인은 넣지 않음(상한 추정).
가격(100만 토큰당 USD, 입력/출력): Claude Fable 5.2 $8/$40, Sonnet 5.5 $2/$10은 Anthropic 공식(2026-11 확인, D26 5종).
GPT·Gemini 최상위·Gemma는 모델 ID가 정해지지 않아 같은 등급의 2026-11 공개 가격을 가정값으로 둠 → 실행 당일 각 회사 가격표로 다시 확인.
실행: python code/26_rq4_cost_estimate.py   결과: etc/ai_experiment/cost_estimate.md
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AI = ROOT / 'etc' / 'ai_experiment'
CFG = json.loads((AI / 'rq4_config.json').read_text(encoding='utf-8'))
CH = 3.2
OUT1, VIS1, OUT2 = 8000, 3000, 500
PRICE = {'claude_top': (8.0, 40.0, 'Anthropic 공식(claude-fable-5-2, 2026-11 가격표)'),
         'claude_mid': (2.0, 10.0, 'Anthropic 공식(claude-sonnet-5-5)'),
         'gpt_top': (8.0, 40.0, 'OpenAI 공식 가격표(gpt-6.2-astra, 2026-12-04 확인)'),
         'gemini_top': (4.0, 20.0, 'gemini-4-carbon 12/01 인상 후 가격(2026-12-04 확인, 2차 출처)'),
         'gemma': (0.0, 0.0, '가정값: Gemini API 무료 등급 Gemma(유료 전환 시 약 $0.1~0.5)')}
q = len(CFG['recognition_question']) / CH
lv = {L: len((AI / f'{L}_prompt.txt').read_text(encoding='utf-8')) / CH for L in CFG['levels']}
# 2026-12-04: 글자÷3.2는 L2·L3(숫자 위주 CSV)를 약 절반으로 과소 추정함. check-limits의 실제 토큰 수(Claude 기준)로 바꿈.
MEASURED = {'L1': 301, 'L2': 53496, 'L3': 54647}
lv = {L: MEASURED.get(L, v) for L, v in lv.items()}
rows, tot = [], {10: 0.0, 20: 0.0}
for m in CFG['models']:
    pin, pout, src = PRICE[m['key']]
    inp = sum(p + (p + VIS1 + q) for p in lv.values())          # 수준 3개 × 1회
    out = len(lv) * (OUT1 + OUT2)
    c1 = (inp * pin + out * pout) / 1e6                         # 3수준 1회씩
    rows.append((m['key'], m['model_id'], inp, out, c1 * 10, c1 * 20, src))
    tot[10] += c1 * 10; tot[20] += c1 * 20
smoke = sum(((20 + 30 + q) * PRICE[m['key']][0] + (OUT1 + OUT2) * PRICE[m['key']][1]) / 1e6 for m in CFG['models'])
L = ['# RQ4 비용 추정 (API 호출 없음)', '',
     '프롬프트 토큰(실측, check-limits 2026-12-04): ' + ', '.join(f'{k} {v:,.0f}' for k, v in lv.items()) + '. 2턴은 앞 대화를 다시 보내므로 입력이 약 2배.', '',
     '| 모델 | model_id | 3수준 1회 입력 토큰 | 출력 토큰 | 10회(30호출) USD | 20회(60호출) USD | 가격 근거 |', '|---|---|---|---|---|---|---|']
for k, mid, i, o, c10, c20, s in rows:
    L.append(f'| {k} | {mid} | {i:,.0f} | {o:,.0f} | {c10:.2f} | {c20:.2f} | {s} |')
L += [f'| **합계** | | | | **{tot[10]:.2f}** | **{tot[20]:.2f}** | |', '',
      f'소량 검증(smoke, 모델당 1회·2턴): 약 ${smoke:.2f}. 출력 토큰을 상한 쪽으로 잡았으므로 실제는 대개 더 적음. 프롬프트 캐시를 쓰면 2턴 입력이 크게 줄어듦.',
      '권장 예산 상한: 1단계 + 확대 가능성 + 재실행 여유를 합쳐 약 $' + f'{tot[20] * 1.5:.0f}' + ' (각 콘솔에서 사용 한도 설정).']
import collections
prov = collections.defaultdict(lambda: [0.0, 0.0])
for (k, mid, i, o, c10, c20, s_), m in zip(rows, CFG['models']):
    prov[m['provider']][0] += c10; prov[m['provider']][1] += c20
L += ['', '회사별 합계(USD, 10회 / 20회): ' + ', '.join(f'{p} {a:.2f} / {b:.2f}' for p, (a, b) in prov.items()) + '. 회사당 $20 충전 계획과 비교.']
(AI / 'cost_estimate.md').write_text('\n'.join(L) + '\n', encoding='utf-8')
print('\n'.join(L))
