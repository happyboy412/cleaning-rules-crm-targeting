"""외부 심사 5차 대응 점검 (결과 산출 뒤 추가한 기술 분석, D52)
정의: etc/review5_definitions.md (적용 전 커밋 c4afac6).
R5-0 잔차 상한 s(1-H)/H, R5-1 무작위 교체에도 같은 최대 기여 제거·유일성, R5-3 동등성·Holm 전체 표, R5-4 표 7 분수 가중 재현.
실행: python code/55_review5_checks.py   (먼저 code/52 실행 결과가 있어야 함)
결과: output/reviewer_checks/review5/
"""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import beta

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_extra as ax  # noqa: E402
import review3_common as r3  # noqa: E402

B = 2000
SEED = 20261218  # code/52와 같은 시드(같은 추출을 재현)
R4 = r3.RC / "review4"
R5 = r3.RC / "review5"
R5.mkdir(parents=True, exist_ok=True)
L = ["# 외부 심사 5차 대응 점검 (결과 산출 뒤 추가, 기술 분석)", "",
     "- 정의: etc/review5_definitions.md (적용 전 커밋 c4afac6). D = 100·Σd·Y/T(%p), R = D − 100·d_j·Y_j/T, 큰 변화 |D| > 1.", ""]
V = pd.read_csv(R4 / "random_replacement_variants.csv")

# ---------------- R5-0 상한 ----------------
V["s_pct"] = V.max_customer_share_of_total_pct
V["bound"] = V.s_pct * (1 - V.H) / V.H
b0 = []
for nm, g in V.groupby("unit", sort=False):
    ev = g[g.event]
    b0.append(dict(unit=nm, large=len(ev), large_s_max=ev.s_pct.max(), large_H_min=ev.H.min(), large_bound_max=ev.bound.max(),
                   large_bound_lt1=f"{int((ev.bound < 1).sum())}/{len(ev)}", large_absR_max=ev.delta_rem.abs().max(),
                   all_n=len(g), all_bound_ge1=int((g.bound >= 1).sum()), all_absR_gt1=int((g.delta_rem.abs() > 1).sum()),
                   all_absR_max=g.delta_rem.abs().max()))
B0 = pd.DataFrame(b0)
B0.to_csv(R5 / "residual_bound.csv", index=False)
L += ["## R5-0 잔차 상한 |R| ≤ s(1−H)/H (비음수 Y)", "",
      "s = 최대 교체 고객 Y/T(%), H = 그 고객 Y / 교체 고객 Y 합. 상한 < 1이면 '잔차 ≤ 1'은 s·H만으로 따라 나온다.", ""]
L += r3.md(B0, 3) + [""]


# ---------------- R5-1 무작위 교체에 같은 진단 ----------------
def draw_detail(rng, yi, yo, n):
    """code/52 draw()와 같은 난수 호출 순서. 반환: (이탈 표본 Y 행렬, 진입 표본 Y 행렬)."""
    a_ = np.array([yi[rng.choice(len(yi), n, replace=False)] for _ in range(B)])
    e_ = np.array([yo[rng.choice(len(yo), n, replace=False)] for _ in range(B)])
    return a_, e_


DATA = (r3.load_main(), r3.load_olist())
rows, uniq = [], []
for D in DATA:
    nm = D["name"]
    d = r3.RC / ("audit" if nm == "main" else "audit_olist")
    p, c, lst = r3.read_unit(d)
    SC, _ = r3.all_scores(D)
    U, H, k = D["U"], D["H"], D["k"]
    w = math.ceil(0.05 * len(U))
    y = c.set_index("customer_id")["next_revenue"].astype(float)
    y.index = y.index.astype(int)
    y = y.reindex(U).values
    T = y.sum()
    pos = {cid: i for i, cid in enumerate(U)}
    sets = {kk: set(g["customer_id"].astype(int)) for kk, g in lst.groupby(["method", *r3.RULES])}
    rep = p[p.transition_id > 0].groupby("transition_id", sort=True).head(1)
    cache = {}

    def rank(key, m):
        if (key, m) not in cache:
            cache[(key, m)] = r3.order(SC[key], H, m, U)
        return cache[(key, m)]

    for t_i, r in enumerate(rep.itertuples()):
        act = abs(r.delta_pp)
        if act <= 1:
            continue
        ka = tuple(str(getattr(r, f"{x}_a")) for x in r3.RULES)
        kb = tuple(str(getattr(r, f"{x}_b")) for x in r3.RULES)
        A, Bs = sets[(r.method, *ka)], sets[(r.method, *kb)]
        E, Lv = Bs - A, A - Bs
        n = len(E)
        # 실제 교체: 부호 있는 D, R, 유일성
        ids = list(E | Lv)
        dd = np.array([1.0 if x in E else -1.0 for x in ids])
        yy = np.array([y[pos[x]] for x in ids])
        Dact = 100 * (dd * yy).sum() / T
        j = int(np.argmax(yy))
        Ract = Dact - 100 * dd[j] * yy[j] / T
        n_single = int((np.abs(Dact - 100 * dd * yy / T) <= 1).sum())
        uniq.append(dict(unit=nm, transition_id=r.transition_id, method=r.method, rule=r.changed_rule, replacements=n,
                         D_signed=Dact, R_signed=Ract, max_customer=ids[j], side="entrant" if dd[j] > 0 else "leaver",
                         n_customers_whose_removal_gives_le1=n_single, n_swapped=len(ids)))
        row = dict(unit=nm, transition_id=r.transition_id, method=r.method, rule=r.changed_rule, replacements=n,
                   actual_absD=act, actual_absR=abs(Ract))
        for tag, key, base, out_set, in_set in (("orig", ka, A, Lv, E), ("rev", kb, Bs, E, Lv)):
            rk = rank(key, r.method)
            rl, re_ = rk.loc[list(out_set)], rk.loc[list(in_set)]
            inside = rk.index[(rk >= rl.min()) & (rk <= rl.max())].intersection(list(base))
            outside = rk.index[(rk >= re_.min()) & (rk <= re_.max()) & (rk > k)]
            fin = rk.index[(rk > k - w) & (rk <= k)]
            fout = rk.index[(rk > k) & (rk <= k + w)]
            for bt, ii, oo in ((tag, inside, outside), (f"fix_{tag}", fin, fout)):
                yi = y[[pos[x] for x in ii]]
                yo = y[[pos[x] for x in oo]]
                rng = np.random.default_rng([SEED, t_i, 0 if nm == "main" else 1, ["orig", "rev", "fix_orig", "fix_rev"].index(bt)])
                a_, e_ = draw_detail(rng, yi, yo, n)
                Dst = 100 * (e_.sum(1) - a_.sum(1)) / T
                # code/52 q95 재현 확인
                q95 = float(np.quantile(np.abs(Dst), .95))
                ref = V[(V.unit == nm) & (V.transition_id == r.transition_id)][f"{bt}_q95"].iloc[0]
                assert abs(q95 - ref) < 1e-9, (nm, r.transition_id, bt, q95, ref)
                allv = np.hstack([-a_, e_])  # 부호 붙인 고객별 기여(이탈 −, 진입 +)
                jj = np.argmax(np.abs(allv), axis=1)
                Rst = Dst - 100 * allv[np.arange(B), jj] / T
                big = np.abs(Dst) > 1
                nb = int(big.sum())
                row[f"{bt}_n_gt1"] = nb
                if nb >= 20:
                    rb = np.abs(Rst[big])
                    row[f"{bt}_p_R_le1"] = float((rb <= 1).mean())
                    row[f"{bt}_R_med"] = float(np.median(rb))
                    row[f"{bt}_R_q25"], row[f"{bt}_R_q75"] = float(np.quantile(rb, .25)), float(np.quantile(rb, .75))
                    row[f"{bt}_actual_R_pct"] = float((rb <= abs(Ract) + 1e-12).mean())
                else:
                    for s_ in ("p_R_le1", "R_med", "R_q25", "R_q75", "actual_R_pct"):
                        row[f"{bt}_{s_}"] = np.nan
        rows.append(row)
    print(nm, "R5-1 완료", flush=True)

R1 = pd.DataFrame(rows)
R1.to_csv(R5 / "random_residual.csv", index=False)
UQ = pd.DataFrame(uniq)
UQ.to_csv(R5 / "residual_uniqueness.csv", index=False)
BT = ["orig", "rev", "fix_orig", "fix_rev"]
s1 = []
for nm, g in R1.groupby("unit", sort=False):
    for bt in BT:
        ok = g[f"{bt}_p_R_le1"].notna()
        s1.append(dict(unit=nm, benchmark=bt, large=len(g), with_ge20_big_draws=int(ok.sum()),
                       big_draws_range=f"{int(g[f'{bt}_n_gt1'].min())}-{int(g[f'{bt}_n_gt1'].max())}",
                       p_R_le1_range=f"{g.loc[ok, f'{bt}_p_R_le1'].min():.2f}-{g.loc[ok, f'{bt}_p_R_le1'].max():.2f}" if ok.any() else "N/A",
                       p_R_le1_median=g.loc[ok, f"{bt}_p_R_le1"].median() if ok.any() else np.nan,
                       R_median_range=f"{g.loc[ok, f'{bt}_R_med'].min():.2f}-{g.loc[ok, f'{bt}_R_med'].max():.2f}" if ok.any() else "N/A",
                       actual_absR_max=g.actual_absR.max(),
                       actual_R_pct_range=f"{g.loc[ok, f'{bt}_actual_R_pct'].min():.2f}-{g.loc[ok, f'{bt}_actual_R_pct'].max():.2f}" if ok.any() else "N/A"))
S1 = pd.DataFrame(s1)
S1.to_csv(R5 / "random_residual_summary.csv", index=False)
L += ["## R5-1 무작위 교체에도 최대 기여 제거", "",
      "기준별로 |D*| > 1인 추출만 모아(유효 수 ≥ 20인 교체만) Pr(|R*| ≤ 1), |R*| 중앙값, 실제 |R|의 조건부 분위(= Pr(|R*| ≤ |R_실제|)). "
      "실제 |R|이 무작위보다 작을수록 분위가 0에 가깝다. q95는 code/52와 일치 확인(assert).", ""]
L += r3.md(S1, 3) + [""]
L += ["### 교체별", ""]
cols = ["unit", "transition_id", "method", "rule", "replacements", "actual_absD", "actual_absR"] + \
       [f"{bt}_{s_}" for bt in BT for s_ in ("n_gt1", "p_R_le1", "actual_R_pct")]
L += r3.md(R1[cols], 2) + [""]
L += ["### 유일성: 실제 큰 교체에서 고객 한 명씩 기여를 뺐을 때 |R| ≤ 1이 되는 고객 수", ""]
L += r3.md(UQ, 3) + [""]

# ---------------- R5-3 동등성·Holm 전체 표 ----------------
boot = pd.read_parquet(r3.OUT / "bootstrap_more" / "boot_capture_B2000.parquet")
SW = ["S1", "S2", "S3", "S4"]
COMPS = [("S2", "include", "exclude"), ("S3", "none", "cap"), ("S4", "keep", "drop"),
         ("S1", "delete", "match"), ("S1", "signed", "match"), ("S1", "delete", "signed")]
wide = boot.pivot_table(index=["rep", "method"], columns=SW, values="capture")
eff = []
for sw, lo, hi in COMPS:
    j = SW.index(sw)
    cl = [c_ for c_ in wide.columns if c_[j] == lo]
    ch = [tuple(hi if i == j else x for i, x in enumerate(c_)) for c_ in cl]
    eff.append(pd.DataFrame({"method": wide.index.get_level_values(1), "rule": f"{sw} {lo}→{hi}",
                             "eff": 100 * (wide[ch].values - wide[cl].values).mean(axis=1)}))
eff = pd.concat(eff)


def holm(pv):
    pv = np.asarray(pv, float)
    o = np.argsort(pv, kind="stable")
    adj, run = np.empty_like(pv), 0.0
    for rr, i in enumerate(o):
        run = max(run, min(1.0, (len(pv) - rr) * pv[i]))
        adj[i] = run
    return adj


EPS = 1e-9
hr = []
for (m, rule), g in eff.groupby(["method", "rule"], sort=False):
    e = g["eff"].values
    nrep = len(e)
    z = bool(np.all(np.abs(e) < EPS))
    rec = dict(method=m, rule=rule, reps=nrep, always_zero=z,
               structural_by_design=z and rule == "S1 delete→signed" and m in ("bgnbd", "purchase_days"),
               boot_mean=e.mean(), boot_median=np.median(e),
               ci90_lo=np.quantile(e, .05), ci90_hi=np.quantile(e, .95), ci95_lo=np.quantile(e, .025), ci95_hi=np.quantile(e, .975))
    le0, ge0 = int((e <= EPS).sum()), int((e >= -EPS).sum())
    rec.update(n_le0=le0, n_ge0=ge0, p0=1.0 if z else min(1.0, 2 * min(le0, ge0) / nrep))
    for dl in (0.5, 1, 2):
        lo_, hi_ = int((e <= -dl + EPS).sum()), int((e >= dl - EPS).sum())
        rec[f"n_le_m{dl}"], rec[f"n_ge_p{dl}"] = lo_, hi_
        rec[f"p_tost_{dl}"] = max(lo_, hi_) / nrep
        # 항상 0인 효과는 꼬리가 구조적으로 비므로 상한 0으로 둔다
        rec[f"cp_upper_{dl}"] = 0.0 if z else (float(beta.ppf(0.975, max(lo_, hi_) + 1, nrep - max(lo_, hi_))) if max(lo_, hi_) < nrep else 1.0)
    hr.append(rec)
HB = pd.DataFrame(hr)
HB["observed_zero"] = HB.always_zero & ~HB.structural_by_design
fam = {"30": np.ones(len(HB), bool), "28": ~HB.structural_by_design.values, "24": ~HB.always_zero.values}
summ3 = []
for fn, msk in fam.items():
    nf = int(msk.sum())
    HB[f"p0_holm{fn}"] = np.nan
    HB.loc[msk, f"p0_holm{fn}"] = holm(HB.loc[msk, "p0"])
    HB[f"excl0_holm{fn}"] = HB[f"p0_holm{fn}"] < 0.05
    for dl in (0.5, 1, 2):
        col = f"p_tost_{dl}"
        HB[f"{col}_holm{fn}"] = np.nan
        HB.loc[msk, f"{col}_holm{fn}"] = holm(HB.loc[msk, col])
        HB[f"eq_{dl}_holm{fn}"] = (HB[f"{col}_holm{fn}"] < 0.05) | (~msk & HB.always_zero)
        # Clopper–Pearson 상한으로 같은 Holm 판정(보수적 민감도)
        cpe = np.ones(len(HB), bool)  # 묶음 밖(항상 0)은 동등으로 표기
        cpe[msk] = holm(HB.loc[msk, f"cp_upper_{dl}"].values) < 0.05
        HB[f"eq_{dl}_holm{fn}_cp"] = cpe
        summ3.append(dict(family=fn, family_size=nf, margin=dl,
                          eq_raw=int((HB[col] < 0.05).sum()), eq_ci90=int(((HB.ci90_lo > -dl) & (HB.ci90_hi < dl)).sum()),
                          eq_ci95=int(((HB.ci95_lo > -dl) & (HB.ci95_hi < dl)).sum()),
                          eq_holm=int(HB[f"eq_{dl}_holm{fn}"].sum()), eq_holm_cp_upper=int(HB[f"eq_{dl}_holm{fn}_cp"].astype(bool).sum()),
                          excl0_raw=int((HB.p0 < 0.05).sum()), excl0_holm=int(HB[f"excl0_holm{fn}"].sum())))
HB.to_csv(R5 / "equivalence_full.csv", index=False)
S3 = pd.DataFrame(summ3)
S3.to_csv(R5 / "equivalence_summary.csv", index=False)
# 여유 건수: Holm 30 묶음, ±δ에서 통과한 효과가 실패하려면 꼬리 건수가 몇 개 늘어야 하나(단순 근사: 자기 순위의 문턱 기준)
mar = []
for dl in (0.5, 1, 2):
    col = f"p_tost_{dl}"
    sub = HB.sort_values(col, kind="stable").reset_index(drop=True)
    for rr, r in sub.iterrows():
        thr = 0.05 / (30 - rr)
        tail = max(r[f"n_le_m{dl}"], r[f"n_ge_p{dl}"])
        lim = math.ceil(thr * r.reps) - 1  # 이 건수까지는 통과
        mar.append(dict(margin=dl, method=r.method, rule=r.rule, holm_rank=rr + 1, threshold=thr, tail=int(tail), max_tail_to_pass=lim,
                        slack=lim - int(tail)))
MAR = pd.DataFrame(mar)
MAR.to_csv(R5 / "holm_slack.csv", index=False)
L += ["## R5-3 동등성·Holm 전체 표", "",
      f"- 부트스트랩 유효 반복 {HB.reps.iloc[0]}회. 항상 0 = 설계상 {int(HB.structural_by_design.sum())} + 관찰된 0 {int(HB.observed_zero.sum())}. "
      "p₀ = min{1, 2·min(꼬리)/n}. eq_ci90 = 90% 구간이 ±δ 안(원시 TOST와 같은 판정이어야 함). eq_holm_cp_upper = 꼬리 확률 대신 95% Clopper–Pearson 상한으로 Holm.", ""]
L += r3.md(S3, 1) + [""]
show = ["method", "rule", "always_zero", "boot_mean", "ci90_lo", "ci90_hi", "ci95_lo", "ci95_hi", "n_le_m0.5", "n_ge_p0.5", "p_tost_0.5",
        "p_tost_0.5_holm30", "n_le_m1", "n_ge_p1", "p_tost_1", "p_tost_1_holm30", "n_le_m2", "n_ge_p2", "p_tost_2", "p_tost_2_holm30", "p0", "p0_holm30"]
L += ["### 효과별 (Holm 30개 묶음)", ""] + r3.md(HB[show], 3) + [""]
tight = MAR[(MAR.slack >= 0) & (MAR.slack <= 3)]
L += ["### Holm 30 통과 여유가 3건 이하인 효과", ""] + (r3.md(tight, 4) if len(tight) else ["- 없음"]) + [""]
print("R5-3 완료", flush=True)

# ---------------- R5-4 표 7 재현 ----------------
t7 = []
for nm, d in (("main", r3.RC / "audit"), ("Olist", r3.RC / "audit_olist")):
    p, _, _ = r3.read_unit(d)
    for scope, sub in (("all", p), ("unique", ax.unique_pairs(p))):
        sub = sub.reset_index(drop=True)
        ev = (sub.abs_delta_pp > 1).astype(int).values
        slots = len(sub) * 0.2
        for m, g in sub.groupby("method"):
            cr = ax.credit(g["max_train_pp"], 20)
            t7.append(dict(unit=nm, scope=scope, row="per_method_20pct", method=m, pairs=len(g), slots=len(g) * 0.2,
                           events=int(ev[g.index].sum()), hits=float((cr * ev[g.index]).sum()), total_events=int(ev.sum())))
            # 'All pairs of one method': 전체 예산(20%)을 그 방법의 쌍에 배분. 쌍 수 > 예산이면 균등 분수
            frac = min(1.0, slots / len(g))
            t7.append(dict(unit=nm, scope=scope, row="one_method_budget20", method=m, pairs=len(g), slots=slots,
                           events=int(ev[g.index].sum()), hits=frac * int(ev[g.index].sum()), total_events=int(ev.sum())))
T7 = pd.DataFrame(t7)
T7["recall_contrib"] = T7.hits / T7.total_events
T7.to_csv(R5 / "table7_fractions.csv", index=False)
agg = T7[T7.row == "per_method_20pct"].groupby(["unit", "scope"]).agg(hits=("hits", "sum"), events=("total_events", "first"))
agg["recall"] = agg.hits / agg.events
best = T7[T7.row == "one_method_budget20"].sort_values("recall_contrib", ascending=False).groupby(["unit", "scope"]).head(1)
L += ["## R5-4 표 7 재현", "", "### 방법별 20% (행 'Largest training revenue (20% within each method)')", ""] + r3.md(agg.reset_index(), 3) + [""]
L += ["### 'All pairs of one method': 20% 예산을 한 방법에 몰아줄 때(쌍 수 > 예산이면 균등 분수) 가장 높은 방법", ""]
L += r3.md(best[["unit", "scope", "method", "pairs", "slots", "events", "hits", "recall_contrib"]], 3) + [""]
L += ["### 방법별 상세", ""] + r3.md(T7, 2) + [""]

(R5 / "report_55.md").write_text("\n".join(L), encoding="utf-8")
print("완료:", R5 / "report_55.md")
