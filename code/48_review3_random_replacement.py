"""외부 심사 3차 추가 분석 2: 비슷한 조건 무작위 교체 비교 (결과 산출 뒤 추가한 탐색적·기술 분석, D46, 원고 미반영)
정의: etc/review3_analyses_definitions.md 2절 (커밋 9671194, 적용 전 고정).
고유 교체 조합마다 기준 명단 A의 순위에서, 실제 나간 고객의 A 안 순위 범위와 실제 들어온 고객의 A 밖 순위 범위 안에서 같은 수를
무작위로 교체(2,000회) → |포착률 변화|, 한 고객 비중 H, 평가 매출 양수 교체 고객 수, 1%p 초과 확률을 실제와 비교.
실행: python code/48_review3_random_replacement.py   (먼저 42·45 실행)
결과: output/reviewer_checks/review3/random_replacement.csv, report_48.md
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import review3_common as r3  # noqa: E402

B = 2000
SEED = 20261217
rows = []
for D in (r3.load_main(), r3.load_olist()):
    nm = D["name"]
    d = r3.RC / ("audit" if nm == "main" else "audit_olist")
    p, c, l = r3.read_unit(d)
    SC, _ = r3.all_scores(D)
    U, H, k = D["U"], D["H"], D["k"]
    y = c.set_index("customer_id")["next_revenue"].astype(float)
    y.index = y.index.astype(int)
    y = y.reindex(U).values
    T = y.sum()
    pos = {cid: i for i, cid in enumerate(U)}
    sets = {kk: set(g["customer_id"].astype(int)) for kk, g in l.groupby(["method", *r3.RULES])}
    rep = p[p.transition_id > 0].groupby("transition_id", sort=True).head(1)
    ORD = {}
    for t_i, r in enumerate(rep.itertuples()):
        ka = tuple(str(getattr(r, f"{x}_a")) for x in r3.RULES)
        kb = tuple(str(getattr(r, f"{x}_b")) for x in r3.RULES)
        A, Bset = sets[(r.method, *ka)], sets[(r.method, *kb)]
        E, Lv = Bset - A, A - Bset
        key = (ka, r.method)
        if key not in ORD:
            fk = ka if nm == "Olist" else ka
            ORD[key] = r3.order(SC[fk], H, r.method, U)
        rk = ORD[key]
        assert set(rk.index[rk <= k]) == A, "A 명단이 순위 상위 k와 다름"
        rl, re_ = rk.loc[list(Lv)], rk.loc[list(E)]
        inside = rk.index[(rk >= rl.min()) & (rk <= rl.max())].intersection(list(A))
        outside = rk.index[(rk >= re_.min()) & (rk <= re_.max()) & (rk > k)]
        ii = np.array([pos[x] for x in inside]); oo = np.array([pos[x] for x in outside])
        n = len(E)
        rng = np.random.default_rng([SEED, t_i, 0 if nm == "main" else 1])
        yi, yo = y[ii], y[oo]
        dl = np.empty(B); hh = np.empty(B); npos = np.empty(B)
        for b in range(B):
            a_ = yi[rng.choice(len(ii), n, replace=False)]
            e_ = yo[rng.choice(len(oo), n, replace=False)]
            dl[b] = 100 * (e_.sum() - a_.sum()) / T
            g = a_.sum() + e_.sum()
            hh[b] = max(a_.max(), e_.max()) / g if g > 0 else np.nan
            npos[b] = (a_ > 0).sum() + (e_ > 0).sum()
        ym = np.array([y[pos[x]] for x in (E | Lv)])
        act = abs(r.delta_pp)
        rows.append(dict(unit=nm, transition_id=r.transition_id, method=r.method, rule=r.changed_rule, replacements=n,
                         leaver_rank_band=f"{int(rl.min())}-{int(rl.max())}", entrant_rank_band=f"{int(re_.min())}-{int(re_.max())}",
                         pool_in=len(ii), pool_out=len(oo), actual_abs_delta=act, event=act > 1,
                         rand_median=float(np.median(np.abs(dl))), rand_q95=float(np.quantile(np.abs(dl), .95)),
                         p_upper=float((np.abs(dl) >= act - 1e-12).mean()), rand_p_gt1=float((np.abs(dl) > 1).mean()),
                         actual_H=float(ym.max() / ym.sum()) if ym.sum() > 0 else np.nan, rand_H_median=float(np.nanmedian(hh)),
                         actual_pos=int((ym > 0).sum()), rand_pos_median=float(np.median(npos))))
    print(nm, "완료", flush=True)
R = pd.DataFrame(rows)
r3.R3.mkdir(parents=True, exist_ok=True)
R.to_csv(r3.R3 / "random_replacement.csv", index=False)
L = ["# 비슷한 조건 무작위 교체 비교 (결과 산출 뒤 추가, 탐색적·기술)", "",
     f"- 정의: etc/review3_analyses_definitions.md 2절 (커밋 9671194). 조합마다 {B}회. p_upper = 무작위 |변화| ≥ 실제 |변화| 비율(검정 아님, 보정 없음).", ""]
for nm, g in R.groupby("unit", sort=False):
    ev = g[g.event]
    L += [f"## {nm}", "",
          f"- 고유 교체 조합 {len(g)}개 중 실제 |변화|가 무작위 95% 분위를 넘는 조합 {int((g.actual_abs_delta > g.rand_q95).sum())}개 "
          f"({(g.actual_abs_delta > g.rand_q95).mean():.0%}), 큰 변화 조합 {len(ev)}개 중 {int((ev.actual_abs_delta > ev.rand_q95).sum())}개", ""]
    cols = ["transition_id", "method", "rule", "replacements", "leaver_rank_band", "entrant_rank_band", "actual_abs_delta", "rand_median",
            "rand_q95", "p_upper", "rand_p_gt1", "actual_H", "rand_H_median", "actual_pos", "rand_pos_median"]
    L += r3.md(ev[cols], 3) + [""]
(r3.R3 / "report_48.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L))
