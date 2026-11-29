"""RQ4 반복 일관성 지표와 20회 확대 판정 (prereg-v3, D18).

입력: etc/ai_experiment/scoring/rule_items.csv (채점 결과, 모델명을 가린 채 채점한 뒤 run_id로 되돌림)
  열: run_id, model_key, level, rep, defect, treatment
  - defect: 결함 목록(PROTOCOL.md)의 항목 이름. 해당 실행에서 그 결함에 대한 제안이 없으면 treatment = none
  - treatment: 사전에 정한 처리 범주(예: drop, keep_flag, net_signed, match_cancel, cap, none 등). 실행마다 결함 목록의
    모든 항목에 한 줄씩(제안 없음 포함) 있어야 한다.
출력: output/rq4/consistency_by_cell.csv, output/rq4/escalation_decision.md

지표(셀 = 모델 × 정보 수준):
  1) 결함별 제안 비율 p_d = treatment != none 인 실행 비율
  2) 규칙 세트 Jaccard: 실행별 {(defect, treatment) : treatment != none} 집합의 모든 쌍 Jaccard 평균 J
     (두 집합이 모두 비면 1). 실행을 복원추출한 부트스트랩 2,000회 95% 구간(시드 고정)
  3) Fleiss' kappa: 결함 = 대상, 실행 = 평가자, treatment = 범주
확대 규칙(사전 고정): 1단계(셀당 10회) 결과에서 아래 중 하나라도 해당하면 모든 셀을 20회로 늘린다(2단계, plan_stage2.csv).
  (a) 어떤 셀이든 J의 95% 구간 폭 > 0.30
  (b) L2·L3 셀에서 주요 결함 4개(취소, 비상품, 대량 수량, 중복) 중 하나라도 p_d가 0.4~0.6 (과반 제안 여부가 불안정)
판정은 한 번만 하고, 2단계 뒤에는 20회 전체로 같은 지표를 다시 보고한다(추가 확대 없음).
"""
import itertools, sys
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / 'etc' / 'ai_experiment' / 'scoring' / 'rule_items.csv'
OUT = ROOT / 'output' / 'rq4'
MAIN_DEFECTS = ['cancel', 'non_product', 'large_qty', 'duplicate']
SEED, B = 20261129, 2000
WIDTH_MAX, P_LO, P_HI = 0.30, 0.4, 0.6


def jaccard(a, b):
    if not a and not b:
        return 1.0
    return len(a & b) / len(a | b)


def mean_pair_j(sets):
    pairs = list(itertools.combinations(range(len(sets)), 2))
    return float(np.mean([jaccard(sets[i], sets[j]) for i, j in pairs])) if pairs else np.nan


def fleiss_kappa(tab):
    """tab: 대상 × 범주 개수 표(각 행 합 = 평가자 수 n)."""
    tab = np.asarray(tab, float)
    N, n = tab.shape[0], tab.sum(1)[0]
    if n < 2:
        return np.nan
    p_j = tab.sum(0) / (N * n)
    P_i = ((tab ** 2).sum(1) - n) / (n * (n - 1))
    Pbar, Pe = P_i.mean(), (p_j ** 2).sum()
    return float((Pbar - Pe) / (1 - Pe)) if Pe < 1 else 1.0


def cell_stats(g, rng):
    runs = sorted(g.run_id.unique())
    sets = [frozenset(map(tuple, g[(g.run_id == r) & (g.treatment != 'none')][['defect', 'treatment']].values)) for r in runs]
    J = mean_pair_j(sets)
    boots = [mean_pair_j([sets[i] for i in rng.integers(0, len(sets), len(sets))]) for _ in range(B)]
    lo, hi = np.nanpercentile(boots, [2.5, 97.5])
    tab = pd.crosstab(g.defect, g.treatment).values
    rates = g.assign(p=g.treatment != 'none').groupby('defect').p.mean()
    row = dict(n_runs=len(runs), jaccard_mean=J, jaccard_lo=lo, jaccard_hi=hi, jaccard_ci_width=hi - lo,
               fleiss_kappa=fleiss_kappa(tab))
    row.update({f'p_{d}': rates.get(d, np.nan) for d in sorted(g.defect.unique())})
    return row


def main(src=SRC, out=OUT):
    d = pd.read_csv(src)
    need = {'run_id', 'model_key', 'level', 'rep', 'defect', 'treatment'}
    if not need <= set(d.columns):
        sys.exit(f'열 부족: {need - set(d.columns)}')
    cnt = d.groupby('run_id').defect.nunique()
    if cnt.nunique() != 1:
        sys.exit('실행마다 결함 항목 수가 다름(제안 없음도 한 줄씩 있어야 함)')
    rng = np.random.default_rng(SEED)
    rows = [dict(model_key=m, level=lv, **cell_stats(g, rng)) for (m, lv), g in d.groupby(['model_key', 'level'])]
    res = pd.DataFrame(rows)
    out.mkdir(parents=True, exist_ok=True)
    res.to_csv(out / 'consistency_by_cell.csv', index=False)
    a = res[res.jaccard_ci_width > WIDTH_MAX]
    pc = [f'p_{x}' for x in MAIN_DEFECTS if f'p_{x}' in res]
    l23 = res[res.level.isin(['L2', 'L3'])]
    b = l23[(l23[pc] >= P_LO).values.__and__((l23[pc] <= P_HI).values).any(axis=1)] if pc else l23.iloc[0:0]
    esc = len(a) > 0 or len(b) > 0
    md = ['# RQ4 20회 확대 판정', '', f'- 셀 수 {len(res)}, 셀당 실행 {sorted(int(x) for x in res.n_runs.unique())}',
          f'- (a) Jaccard 95% 구간 폭 > {WIDTH_MAX}: {len(a)}개 셀 ' + ', '.join(f'{r.model_key}-{r.level}' for r in a.itertuples()),
          f'- (b) L2·L3 주요 결함 제안 비율 {P_LO}~{P_HI}: {len(b)}개 셀 ' + ', '.join(f'{r.model_key}-{r.level}' for r in b.itertuples()),
          f'- **판정: {"20회로 확대 (plan_stage2.csv 실행)" if esc else "10회로 종료"}**']
    (out / 'escalation_decision.md').write_text('\n'.join(md) + '\n', encoding='utf-8')
    print('\n'.join(md))
    return res, esc


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--selftest':
        import tempfile
        rng = np.random.default_rng(1); rows = []
        defects = MAIN_DEFECTS + ['missing_id', 'nonpos_price']
        for m in ['a', 'b']:
            for lv in ['L1', 'L2', 'L3']:
                for r in range(1, 11):
                    for dname in defects:
                        t = 'drop' if (m == 'a' or rng.random() < 0.5) else 'none'
                        rows.append(dict(run_id=f'{lv}_{m}_r{r:02d}', model_key=m, level=lv, rep=r, defect=dname, treatment=t))
        td = Path(tempfile.mkdtemp()); pd.DataFrame(rows).to_csv(td / 'x.csv', index=False)
        res, esc = main(td / 'x.csv', td)
        assert (res[res.model_key == 'a'].jaccard_mean == 1).all() and (res[res.model_key == 'a'].fleiss_kappa == 1).all()
        assert esc  # 모델 b는 무작위라 확대 판정이 나와야 함
        print('selftest ok')
    else:
        main()
