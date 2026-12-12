"""원고 4.9·부록 C의 표 11~13·C1 값과 데이터셋 인지 답 집계 (API 호출 없음)
  python code/34_rq4_manuscript_values.py  → output/rq4/manuscript_tables.json, output/rq4/recognition.md
인지 답은 둘째 턴 답에 'Online Retail'(대소문자 무시)이 있으면 '이름을 맞힘'으로 기계 집계한다.
"""
import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
O = ROOT / 'output' / 'rq4'
L = ['L1', 'L2', 'L3']
M = ['past_sales', 'purchase_days', 'rfm', 'bgnbd', 'bgnbd_spend']
DEF = ['missing_id', 'nonpos_price', 'adjust_invoice', 'cancel', 'non_product', 'large_qty', 'duplicate']


def n(v, k=2):
    s = f'{v:.{k}f}'
    return ('−' + s[1:] if float(s) else s[1:]) if s.startswith('-') else s


def wilson(x, m, z=1.959964):
    p = x / m; d = 1 + z * z / m
    c = (p + z * z / (2 * m)) / d
    h = z * ((p * (1 - p) / m + z * z / (4 * m * m)) ** .5) / d
    return max(0, c - h), min(1, c + h)


def main():
    c = pd.read_csv(O / 'consistency_by_cell.csv'); r = pd.read_csv(O / 'capture_by_run.csv')
    d = [f'delta_{m}' for m in M]
    r[d] *= 100
    r['out'] = (r[d].abs() > 1).any(axis=1)
    rng = lambda s, k=2: f'{n(s.mean(), k)} [{n(s.min(), k)}~{n(s.max(), k)}]'
    t11 = [[rng(c[c.level == l]['p_' + x]) for x in DEF] for l in L]
    t12 = []
    for l in L:
        a, b = c[c.level == l], r[r.level == l]
        lo, hi = wilson(b.over_cleaning_run.sum(), len(b))
        t12.append([rng(a.jaccard_mean), rng(a.fleiss_kappa), n(b.implementable_share.mean()),
                    f'{n(b.over_cleaning_run.mean())} [{n(lo)}, {n(hi)}]', n(b.rows_removed_share.median())])
    t13 = []
    for l in L:
        for k in (None, 1, 0):
            b = r[(r.level == l) & (True if k is None else r.over_cleaning_run == k)]
            t13.append([f'{n(b[x].median())} [{n(b[x].min())}, {n(b[x].max())}]' for x in d] + [f'{n(b.out.mean())} (n={len(b)})'])
    tc = []
    for ks in (['claude_top', 'gpt_top', 'gemini_top'], ['claude_mid'], ['gemma'], ['claude_top'], ['claude_mid']):
        for l in L:
            a, b = c[(c.level == l) & c.model_key.isin(ks)], r[(r.level == l) & r.model_key.isin(ks)]
            lo, hi = wilson(b.over_cleaning_run.sum(), len(b))
            tc.append([f'{n(b.over_cleaning_run.mean())} [{n(lo)}, {n(hi)}]', n(a.jaccard_mean.mean()), n(b.implementable_share.mean()),
                       n(b.delta_past_sales.median()), n(b.delta_bgnbd.median())])
    (O / 'manuscript_tables.json').write_text(json.dumps(dict(t11=t11, t12=t12, t13=t13, tc=tc), ensure_ascii=False, indent=1), encoding='utf-8')
    rec = []
    for f in sorted((ROOT / 'etc/ai_experiment/api_runs').glob('L?_*_r??.json')):
        j = json.loads(f.read_text(encoding='utf-8'))
        rec.append((j['level'], j['model_key'], 'online retail' in (j.get('recognition') or '').lower(), (j.get('recognition') or '')[:90]))
    q = pd.DataFrame(rec, columns=['level', 'model', 'hit', 'txt'])
    g = q.groupby(['level', 'model']).hit.agg(['sum', 'size']).reset_index()
    out = ['# 데이터셋 인지 질문 답 (둘째 턴, "Online Retail" 언급 여부)', '', '| 수준 | 모델 | 이름을 맞힘 / 실행 |', '|---|---|---|']
    out += [f"| {a.level} | {a.model} | {a['sum']} / {a['size']} |" for _, a in g.iterrows()]
    out += ['', f'합계 {q.hit.sum()} / {len(q)}; 수준별 ' + ', '.join(f'{l} {q[q.level == l].hit.sum()}/{(q.level == l).sum()}' for l in L)]
    (O / 'recognition.md').write_text('\n'.join(out) + '\n', encoding='utf-8')
    print('\n'.join(out)); print(q[~q.hit].txt.head(12).to_string())
    print(json.dumps(dict(t11=t11, t12=t12, t13=t13, tc=tc), ensure_ascii=False))


if __name__ == '__main__':
    main()
