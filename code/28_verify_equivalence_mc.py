"""28. 규칙 효과·동등성(TOST) 독립 재계산과 부트스트랩 200회의 몬테카를로 안정성 (2026-12-01, 수정 기록 D23)

08이 저장한 복제별 포착률(output/bootstrap/boot_capture.parquet)과 metrics.csv에서 24·08과 다른 코드로
규칙 효과 30개, 90%·95% 백분위 구간, ±1%p TOST 판정을 다시 계산해 output/equivalence.csv와 대조한다.
추가: 200개 복제를 다시 복원추출(2,000회)해 TOST 판정이 바뀌는 비율(mc_flip_prob)과,
설계상 항상 0인 효과(structural_zero: 구매일 기반 방법의 중복·상한 효과 등)를 표시한다.
실행: python code/28_verify_equivalence_mc.py output/verification/verify_equivalence_mc.csv
"""
import numpy as np, pandas as pd, sys
from pathlib import Path
P = str(Path(__file__).resolve().parent.parent / "output") + "/"
b = pd.read_parquet(P + "bootstrap/boot_capture.parquet")
m = pd.read_csv(P + "metrics.csv"); m = m[m.population == "U"]
RULES = [("S2", "include", "exclude"), ("S3", "none", "cap"), ("S4", "keep", "drop"),
         ("S1", "delete", "match"), ("S1", "signed", "match"), ("S1", "delete", "signed")]
def effects(d, by):
    out = []
    for f, lo, hi in RULES:
        oth = [c for c in ["S1", "S2", "S3", "S4"] if c != f]
        a = d[d[f] == lo].set_index(by + oth)["capture"]; c = d[d[f] == hi].set_index(by + oth)["capture"]
        diff = (c - a).groupby(level=by).mean()
        out.append(diff.rename(f"{f} {lo}→{hi}"))
    return pd.concat(out, axis=1)
pt = effects(m, ["method"]).stack().rename("est")
rep = effects(b, ["method", "rep"]).stack()
rep.index.names = ["method", "rep", "rule"]
R = rep.unstack("rep")  # rows (method, rule), cols rep
eq = pd.read_csv(P + "equivalence.csv"); eq = eq[eq.dataset == "OnlineRetailII"].set_index(["method", "rule"])
rows = []
rng = np.random.default_rng(1)
for (meth, rule), v in R.iterrows():
    v = v.values
    lo90, hi90 = np.percentile(v, [5, 95]); lo95, hi95 = np.percentile(v, [2.5, 97.5])
    tost = (lo90 > -0.01) and (hi90 < 0.01)
    flips = 0
    for _ in range(2000):
        s = rng.choice(v, len(v), replace=True); l, h = np.percentile(s, [5, 95])
        flips += ((l > -0.01) and (h < 0.01)) != tost
    e = eq.loc[(meth, rule)]
    rows.append(dict(method=meth, rule=rule, est=pt[(meth, rule)] * 100, lo90=lo90 * 100, hi90=hi90 * 100, lo95=lo95 * 100, hi95=hi95 * 100,
                     tost1=tost, saved_tost1=bool(e["tost_1pp"]), d_lo95=abs(lo95 - e["lo95"]), d_est=abs(pt[(meth, rule)] - e["estimate"]),
                     structural_zero=bool(np.all(v == 0)), mc_flip_prob=flips / 2000))
o = pd.DataFrame(rows)
pd.set_option("display.width", 250)
print(o.round(3).to_string())
print("max |lo95 diff|", o.d_lo95.max(), " max |est diff|", o.d_est.max(), " tost agree", (o.tost1 == o.saved_tost1).all())
print("TOST equiv:", o.tost1.sum(), "/", len(o), "; structural zeros:", o.structural_zero.sum(), "; non-structural equiv:", (o.tost1 & ~o.structural_zero).sum(), "/", (~o.structural_zero).sum())
print("excl 0 (95%):", ((o.lo95 > 0) | (o.hi95 < 0)).sum())
o.to_csv(sys.argv[1], index=False)
