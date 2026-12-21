"""동등성 허용 범위 민감도 ±0.5·±1·±2%p (결과 산출 뒤 추가, D49).
정의: etc/review4b_margin_definitions.md (계산 전 커밋). code/52 R4-5와 같은 효과 계산.
실행: python code/53_margin_sensitivity.py   결과: output/reviewer_checks/review4/margin_sensitivity.csv, margin_report.md
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import review3_common as r3  # noqa: E402

R4 = r3.RC / "review4"
boot = pd.read_parquet(r3.OUT / "bootstrap_more" / "boot_capture_B2000.parquet")
SW = ["S1", "S2", "S3", "S4"]
COMPS = [("S2", "include", "exclude"), ("S3", "none", "cap"), ("S4", "keep", "drop"),
         ("S1", "delete", "match"), ("S1", "signed", "match"), ("S1", "delete", "signed")]
wide = boot.pivot_table(index=["rep", "method"], columns=SW, values="capture")
eff = []
for sw, lo, hi in COMPS:
    j = SW.index(sw)
    cl = [c for c in wide.columns if c[j] == lo]
    ch = [tuple(hi if i == j else x for i, x in enumerate(c)) for c in cl]
    eff.append(pd.DataFrame({"method": wide.index.get_level_values(1), "rule": f"{sw} {lo}→{hi}",
                             "eff": 100 * (wide[ch].values - wide[cl].values).mean(axis=1)}))
eff = pd.concat(eff)


def holm(pv):
    pv = np.asarray(pv, float)
    o = np.argsort(pv, kind="stable")
    adj, run = np.empty_like(pv), 0.0
    for r, i in enumerate(o):
        run = max(run, min(1.0, (len(pv) - r) * pv[i]))
        adj[i] = run
    return adj


rows = []
for (m, rule), g in eff.groupby(["method", "rule"]):
    e = g["eff"].values
    d = dict(method=m, rule=rule, reps=len(e), always_zero=bool(np.all(e == 0)), mean=e.mean(),
             ci90_lo=np.quantile(e, .05), ci90_hi=np.quantile(e, .95))
    for mg in (0.5, 1, 2):
        d[f"p_tost_{mg}"] = max(int((e <= -mg).sum()), int((e >= mg).sum())) / len(e)
    rows.append(d)
T = pd.DataFrame(rows)
L = ["# 동등성 허용 범위 민감도 (결과 산출 뒤 추가, D49)", "", f"- 유효 반복 {T.reps.iloc[0]}회, 효과 30개(항상 0 {int(T.always_zero.sum())}개).", ""]
for mg in (0.5, 1, 2):
    T[f"eq_{mg}"] = T[f"p_tost_{mg}"] < .05
    T[f"eq_holm_{mg}"] = holm(T[f"p_tost_{mg}"]) < .05
    L.append(f"- ±{mg}%p: 동등 원시 {int(T[f'eq_{mg}'].sum())}/30, Holm {int(T[f'eq_holm_{mg}'].sum())}/30 "
             f"(항상 0 제외 {int(T.loc[~T.always_zero, f'eq_holm_{mg}'].sum())}/24)")
assert int(T["eq_holm_1"].sum()) == 26, "±1%p에서 26/30 재현 실패"
for mg in (0.5, 2):
    ch = T[T[f"eq_holm_{mg}"] != T["eq_holm_1"]]
    L.append(f"- ±1 대비 ±{mg}에서 판정 바뀐 효과: " + ("; ".join(f"{r.method} {r.rule}" for r in ch.itertuples()) or "없음"))
T.to_csv(R4 / "margin_sensitivity.csv", index=False)
(R4 / "margin_report.md").write_text("\n".join(L + [""] + r3.md(T.drop(columns=["reps"]), 3)) + "\n", encoding="utf-8")
print("\n".join(L))
