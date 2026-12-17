"""CDNOW 명단 쌍 분해·무작위 교체 비교 (교수님 12/17 요청, 결과 산출 뒤 추가한 탐색적·기술 분석, D47)
기준: etc/cdnow_audit_definitions.md (적용 전 커밋 469eed3).
적용 가능한 규칙 S3(수량 상한)·S4(중복)만 → 시나리오 4개 × 방법 5개, 한 규칙만 다른 쌍 20개.
쌍 지표는 code/external/targeting_audit.py의 compare()·audits()를 그대로 불러 쓰고 모듈 변수 RULES만 ("cap", "duplicates")로 바꿈.
무작위 교체는 code/48과 같은 절차(2,000회, 시드 [20261217, 조합 번호, 2]).
실행: python code/51_audit_cdnow.py   (먼저 17로 CDNOW 자료를 받음)
결과: output/reviewer_checks/audit_cdnow/ (input/은 git 제외), output/reviewer_checks/cross_dataset_table.csv
"""
import importlib.util
import math
import shutil
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit_extra as ax  # noqa: E402
import review3_common as r3  # noqa: E402
import targeting  # noqa: E402
from targeting import METHODS, scores, select, tie_hash  # noqa: E402

ROOT = HERE.parent
OUT = ROOT / "output"
RC = OUT / "reviewer_checks"
AD = RC / "audit_cdnow"
B, SEED = 2000, 20261217
R2 = ("cap", "duplicates")

# ---- 자료·명단 (18·22와 같음)
spec = importlib.util.spec_from_file_location("x22", HERE / "22_external_bootstrap.py")
x22 = importlib.util.module_from_spec(spec)
argv0 = sys.argv[:]
sys.argv = sys.argv[:1] + ["0"]
spec.loader.exec_module(x22)
sys.argv = argv0
x22.NS["run_cdnow"]()
c, U, feats = x22.setup("CDNOW")
assert tuple(c["levels"]) == ("S3", "S4") and tuple(c["baseline"]) == ("none", "keep")
k = math.ceil(0.1 * len(U))
H = pd.Series([tie_hash(x) for x in U], index=U)
Y = c["Y"].reindex(U).fillna(0.0)
n_neg_y = int((Y < 0).sum())
Y = Y.clip(lower=0)
targeting.REF = pd.Timestamp(c["ref"])
cache, sel, SC = {}, {}, {}
for key, f in feats.items():
    sc, fit = scores(f, H, cache, t_weeks=c["t_weeks"])
    assert fit["converged"]
    SC[key] = sc
    for m in METHODS:
        sel[(key, m)] = select(sc, H, m, U, k)
m18 = pd.read_csv(OUT / "external" / "cdnow_metrics.csv")
dmax = max(abs(c["Y"].loc[sel[((r["S3"], r["S4"]), r["method"])]].sum() / c["Y"].sum() - r["capture"]) for _, r in m18.iterrows())
assert dmax < 1e-9, dmax
base = feats[c["baseline"]]
train = base["M"].reindex(U).fillna(0.0).clip(lower=0)

if AD.exists():
    shutil.rmtree(AD)
(AD / "input").mkdir(parents=True)
(AD / "run").mkdir()
pd.DataFrame({"customer_id": U.astype(str), "train_revenue": train.map("{:.2f}".format).values,
              "next_revenue": Y.map("{:.2f}".format).values}).to_csv(AD / "input" / "customers.csv", index=False)
pd.DataFrame([{"method": m, "cap": key[0], "duplicates": key[1], "customer_id": str(x)}
              for (key, m), A in sel.items() for x in A]).to_csv(AD / "input" / "lists.csv", index=False)

# ---- 외부 코드 그대로 (RULES만 2개로)
spec = importlib.util.spec_from_file_location("ta", HERE / "external" / "targeting_audit.py")
ta = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ta)
ta.RULES = R2
cu = pd.read_csv(AD / "input" / "customers.csv", dtype=str)
trn = {u: ta.money(h) for u, h in zip(cu.customer_id, cu.train_revenue)}
fut = {u: ta.money(y) for u, y in zip(cu.customer_id, cu.next_revenue)}
li = pd.read_csv(AD / "input" / "lists.csv", dtype=str)
groups = {m: {(a, b): set(g.customer_id) for (a, b), g in gm.groupby(["cap", "duplicates"])} for m, gm in li.groupby("method")}
data = list(ta.compare(trn, fut, groups))
cnt = Counter(r["transition_id"] for r in data)
for r in data:
    r["transition_count"] = cnt[r["transition_id"]]
ta.write(AD / "run" / "pairs.csv", data)
ta.write(AD / "run" / "budgets.csv", list(ta.audits(data)))
ub = list(ta.audits(data, unique=True))
if ub:
    ta.write(AD / "run" / "unique_budgets.csv", ub)
p = pd.read_csv(AD / "run" / "pairs.csv", encoding="utf-8-sig")
assert len(p) == 20
# 포착률 재확인
for r in p.itertuples():
    cap_b = 100 * Y.loc[sel[((r.cap_b, r.duplicates_b), r.method)]].sum() / Y.sum()
    assert abs(cap_b - r.capture_b_pct) < 1e-6

# ---- 분해 (audit_extra는 규칙 4개를 가정 → 빈 규칙 열을 채워 같은 함수 사용)
p4, l4 = p.copy(), li.copy()
for x in ("cancellation", "non_product"):
    p4[f"{x}_a"] = p4[f"{x}_b"] = "na"
    l4[x] = "na"
cu2 = cu.assign(next_revenue=cu.next_revenue.astype(float))
s, ev = ax.decomposition(p4, cu2, l4)
REC = pd.DataFrame([r for thr in (0.5, 1.0, 2.0) for r in ax.recalls(p, thr)])

# ---- 무작위 교체 (code/48 절차)
y = Y.values
T = y.sum()
pos = {cid: i for i, cid in enumerate(U)}
sets = {(m, a, b): set(int(v) for v in g.customer_id) for (m, a, b), g in li.groupby(["method", "cap", "duplicates"])}
rep = p[p.transition_id > 0].groupby("transition_id", sort=True).head(1)
rows = []
for t_i, r in enumerate(rep.itertuples()):
    ka, kb = (r.cap_a, r.duplicates_a), (r.cap_b, r.duplicates_b)
    A, Bs = sets[(r.method, *ka)], sets[(r.method, *kb)]
    E, Lv = Bs - A, A - Bs
    rk = r3.order(SC[ka], H, r.method, U)
    assert set(rk.index[rk <= k]) == A
    rl, re_ = rk.loc[list(Lv)], rk.loc[list(E)]
    inside = rk.index[(rk >= rl.min()) & (rk <= rl.max())].intersection(list(A))
    outside = rk.index[(rk >= re_.min()) & (rk <= re_.max()) & (rk > k)]
    yi = y[[pos[x] for x in inside]]
    yo = y[[pos[x] for x in outside]]
    n = len(E)
    rng = np.random.default_rng([SEED, t_i, 2])
    dl = np.empty(B)
    for b in range(B):
        dl[b] = 100 * (yo[rng.choice(len(yo), n, replace=False)].sum() - yi[rng.choice(len(yi), n, replace=False)].sum()) / T
    ym = np.array([y[pos[x]] for x in (E | Lv)])
    act = abs(r.delta_pp)
    rows.append(dict(unit="CDNOW", transition_id=r.transition_id, method=r.method, rule=r.changed_rule, replacements=n,
                     leaver_rank_band=f"{int(rl.min())}-{int(rl.max())}", entrant_rank_band=f"{int(re_.min())}-{int(re_.max())}",
                     pool_in=len(yi), pool_out=len(yo), actual_abs_delta=act, event=act > 1,
                     rand_median=float(np.median(np.abs(dl))), rand_q95=float(np.quantile(np.abs(dl), .95)),
                     p_upper=float((np.abs(dl) >= act - 1e-12).mean()), rand_p_gt1=float((np.abs(dl) > 1).mean()),
                     actual_H=float(ym.max() / ym.sum()) if ym.sum() > 0 else np.nan))
RR = pd.DataFrame(rows)
RR.to_csv(AD / "random_replacement.csv", index=False)
REC.to_csv(AD / "recall_thresholds.csv", index=False)
pd.DataFrame([s]).to_csv(AD / "decomposition.csv", index=False)
ev.to_csv(AD / "events_gt_1pp.csv", index=False)


# ---- 세 자료 비교 표 (영국·Olist는 기존 결과에서 읽음)
def row(unit, nrules, pp, rr, rec20):
    q = pp[pp.transition_id > 0]
    evp = pp[pp.abs_delta_pp > 1]
    peaks = ax.decomposition(*dec_in[unit])[0]["events_distinct_peak_customers"] if len(evp) else 0
    rre = rr[rr.event]
    rv = rec20[(rec20.scope == "all") & (rec20.budget_pct == 20) & (rec20.threshold_pp == 1.0)].iloc[0]
    return dict(unit=unit, rules_applied=nrules, pairs=len(pp), moved_pairs=len(q), unique_transitions=q.transition_id.nunique(),
                events_gt_1pp=len(evp), event_unique_transitions=evp[evp.transition_id > 0].transition_id.nunique(),
                peak_customers=peaks, events_above_random_q95=f"{int((rre.actual_abs_delta > rre.rand_q95).sum())}/{len(rre)}",
                moved_above_random_q95=f"{int((rr.actual_abs_delta > rr.rand_q95).sum())}/{len(rr)}",
                max_abs_delta_pp=round(float(pp.abs_delta_pp.max()), 2),
                recall_max_train_20pct=(round(float(rv.recall_max_train_pp), 2) if rv.events >= ax.MIN_EVENTS else "판정 불가"))


r3rr = pd.read_csv(r3.R3 / "random_replacement.csv")
dec_in = {}
units = []
for unit, d, nrules in [("영국 주 기간", RC / "audit", 4), ("Olist", RC / "audit_olist", 4)]:
    pp, cc, ll = r3.read_unit(d)
    dec_in[unit] = (pp, cc, ll)
    rec = pd.DataFrame(ax.recalls(pp, 1.0))
    units.append(row(unit, nrules, pp, r3rr[r3rr.unit == ("main" if unit.startswith("영국") else "Olist")], rec))
dec_in["CDNOW"] = (p4, cu2, l4)
units.append(row("CDNOW", 2, p, RR, REC))
X = pd.DataFrame(units)
X.to_csv(RC / "cross_dataset_table.csv", index=False)

L = ["# CDNOW 명단 쌍 분해·무작위 교체 비교 (결과 산출 뒤 추가, 탐색적·기술, D47)", "",
     f"- 기준: etc/cdnow_audit_definitions.md (커밋 469eed3). U = {len(U):,}, k = {k:,}, 18 포착률과 최대 차이 {dmax:.1e}. 평가 매출 음수 고객 {n_neg_y}명(0으로).",
     f"- 적용 규칙 S3 수량 상한·S4 중복만, 쌍 {len(p)}개, 명단이 바뀐 쌍 {int((p.replacements > 0).sum())}개, 고유 교체 조합 {p[p.transition_id > 0].transition_id.nunique()}개.",
     f"- |변화| > 0.5 / 1 / 2%p 쌍: {s['events_gt_0.5pp']} / {s['events_gt_1pp']} / {s['events_gt_2pp']}. 최대 |변화| {p.abs_delta_pp.max():.3f}%p.",
     f"- 무작위 교체: 바뀐 조합 {len(RR)}개 중 실제가 무작위 95% 분위를 넘는 조합 {int((RR.actual_abs_delta > RR.rand_q95).sum())}개.", "",
     "## 쌍 20개", ""]
L += r3.md(p[["method", "changed_rule", "cap_a", "duplicates_a", "cap_b", "duplicates_b", "replacements", "transition_id", "delta_pp", "max_share_of_g", "max_train_pp"]], 3)
L += ["", "## 무작위 교체 (바뀐 조합)", ""] + (r3.md(RR.drop(columns=["unit"]), 3) if len(RR) else ["(없음)"])
L += ["", "## 세 자료 비교 표 (output/reviewer_checks/cross_dataset_table.csv)", ""] + r3.md(X, 2)
(AD / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L))
