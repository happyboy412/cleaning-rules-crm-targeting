"""33. RQ4 결과가 채점 기준(채점자 A, 채점자 B, 불일치 판정 1차본, 최종본)에 따라 달라지는지 점검 (D31).

  python code/33_rq4_adjudication_sensitivity.py
각 채점표로 code/20(Jaccard·확대 판정)과 code/30(과잉 정제·포착률)을 같은 설정으로 돌린다. 원래 출력은 output/rq4/에 그대로 둔다.
출력: output/rq4/by_sheet/{A,B,first,final}/…, output/rq4/adjudication_sensitivity.md
"""
import csv, importlib.util, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SC = ROOT / 'etc' / 'ai_experiment' / 'scoring'
OUT = ROOT / 'output' / 'rq4' / 'by_sheet'


def load(name):
    s = importlib.util.spec_from_file_location(name[:2], ROOT / 'code' / name)
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


def main():
    m20, m30 = load('20_rq4_consistency.py'), load('30_rq4_capture_link.py')
    meta = {}
    key = {r['code']: r['run_id'] for r in csv.DictReader((SC / 'blind_key.csv').open(encoding='utf-8-sig'))}
    for p in (ROOT / 'etc' / 'ai_experiment' / 'api_runs').glob('*.json'):
        if not p.name.endswith('.error.json'):
            r = json.loads(p.read_text(encoding='utf-8')); meta[r['run_id']] = r
    L = ['# RQ4 채점 기준별 민감도 (D31)', '', '| 채점표 | 수준 | Jaccard 평균 | 과잉 정제 비율 | 구현 가능 비율 | 포착률 차이 중앙값(과거 매출, %p) | ±1%p 밖 |',
         '|---|---|---|---|---|---|---|']
    esc = []
    for tag, f in [('A', 'score_sheet_A.csv'), ('B', 'score_sheet_B.csv'), ('first', 'locked/score_sheet_first_adjudication.csv'), ('final', 'score_sheet.csv')]:
        d = OUT / tag; d.mkdir(parents=True, exist_ok=True)
        rows = []
        for s in csv.DictReader((SC / f).open(encoding='utf-8-sig')):
            r = meta[key[s['code']]]
            rows.append({'run_id': r['run_id'], 'model_key': r['model_key'], 'level': r['level'], 'rep': r['rep'],
                         **{k: v for k, v in s.items() if k != 'code'}})
        with (d / 'rule_items.csv').open('w', newline='', encoding='utf-8') as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
        _, e = m20.main(d / 'rule_items.csv', d)
        _, s = m30.main(d / 'rule_items.csv', d)
        esc.append(f'- {tag}: ' + ('20회 확대 조건 해당' if e else '10회로 종료'))
        for r in s.itertuples():
            L.append(f'| {tag} | {r.level} | {r.jaccard_mean:.3f} | {r.over_cleaning_rate:.2f} [{r.over_cleaning_lo:.2f}, {r.over_cleaning_hi:.2f}] | '
                     f'{r.implementable_share_mean:.2f} | {r.delta_past_sales_median_pp:.2f} | {r.beyond_1pp_past_sales:.2f} |')
    (ROOT / 'output' / 'rq4' / 'adjudication_sensitivity.md').write_text('\n'.join(L + ['', '확대 판정(code/20 사전 규칙):'] + esc) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
