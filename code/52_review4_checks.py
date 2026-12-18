"""외부 심사 4차 대응 추가 점검 (결과 산출 뒤 추가한 탐색적·기술 분석, D48)
정의: etc/review4_analyses_definitions.md (적용 전 커밋 9645f6b).
R4-1 무작위 교체 기준의 방향·고정 폭 순위대, R4-2 선택 조건, R4-3 최대 고객 기여 제거, R4-4 순위 이동 경로,
R4-5 Holm 보정 묶음, R4-6 표 10 검산, R4-8 RQ4 대량 주문 삭제 세부. (R4-7 사실 확인은 report에 수치만)
실행: python code/52_review4_checks.py   (먼저 41·42·45·47·48·50 실행)
결과: output/reviewer_checks/review4/
"""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_extra as ax  # noqa: E402
import bgnbd  # noqa: E402
import review3_common as r3  # noqa: E402
from targeting import quintile  # noqa: E402

B = 2000
SEED = 20261218
R4 = r3.RC / "review4"
R4.mkdir(parents=True, exist_ok=True)
L = ["# 외부 심사 4차 대응 추가 점검 (결과 산출 뒤 추가, 탐색적·기술)", "",
     "- 정의: etc/review4_analyses_definitions.md (적용 전 커밋 9645f6b). 큰 변화 = |ΔC| > 1%p. 무작위 2,000회.", ""]


def draw(rng, yi, yo, n, T):
    a_ = np.array([yi[rng.choice(len(yi), n, replace=False)].sum() for _ in range(B)])
    e_ = np.array([yo[rng.choice(len(yo), n, replace=False)].sum() for _ in range(B)])
    return np.abs(100 * (e_ - a_) / T)


# ---------------- R4-1·R4-2·R4-3 ----------------
# 주의: 특징 계산이 targeting.REF(전역)를 쓰므로 두 자료를 처음 한 번만 읽어 재사용
DATA = (r3.load_main(), r3.load_olist())
rows = []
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
        ka = tuple(str(getattr(r, f"{x}_a")) for x in r3.RULES)
        kb = tuple(str(getattr(r, f"{x}_b")) for x in r3.RULES)
        A, Bs = sets[(r.method, *ka)], sets[(r.method, *kb)]
        E, Lv = Bs - A, A - Bs
        n = len(E)
        act = abs(r.delta_pp)
        row = dict(unit=nm, transition_id=r.transition_id, method=r.method, rule=r.changed_rule, replacements=n,
                   actual_abs_delta=act, event=act > 1, w=w)
        for tag, key, base, out_set, in_set in (("orig", ka, A, Lv, E), ("rev", kb, Bs, E, Lv)):
            rk = rank(key, r.method)
            assert set(rk.index[rk <= k]) == base
            rl, re_ = rk.loc[list(out_set)], rk.loc[list(in_set)]
            inside = rk.index[(rk >= rl.min()) & (rk <= rl.max())].intersection(list(base))
            outside = rk.index[(rk >= re_.min()) & (rk <= re_.max()) & (rk > k)]
            fin = rk.index[(rk > k - w) & (rk <= k)]
            fout = rk.index[(rk > k) & (rk <= k + w)]
            for bt, ii, oo in ((tag, inside, outside), (f"fix_{tag}", fin, fout)):
                yi = y[[pos[x] for x in ii]]
                yo = y[[pos[x] for x in oo]]
                rng = np.random.default_rng([SEED, t_i, 0 if nm == "main" else 1, ["orig", "rev", "fix_orig", "fix_rev"].index(bt)])
                dl = draw(rng, yi, yo, n, T)
                row[f"{bt}_pool_in"], row[f"{bt}_pool_out"] = len(ii), len(oo)
                row[f"{bt}_fixed_side"] = (len(ii) == n) or (len(oo) == n)
                row[f"{bt}_q95"] = float(np.quantile(dl, .95))
                row[f"{bt}_p_upper"] = float((dl >= act - 1e-12).mean())
                row[f"{bt}_exceed"] = act > row[f"{bt}_q95"]
                if bt == "orig":
                    big = dl[dl > 1]
                    row["orig_n_gt1"] = int(len(big))
                    row["orig_cond_tail"] = float((big >= act - 1e-12).mean()) if len(big) >= 20 else np.nan
                    row["orig_band"] = f"{int(rl.min())}-{int(rl.max())} / {int(re_.min())}-{int(re_.max())}"
                if bt == "rev":
                    row["rev_band"] = f"{int(rl.min())}-{int(rl.max())} / {int(re_.min())}-{int(re_.max())}"
        row["exceed_all4"] = all(row[f"{b}_exceed"] for b in ("orig", "rev", "fix_orig", "fix_rev"))
        # R4-3 최대 고객 기여 제거
        ids = list(E | Lv)
        yy = np.array([y[pos[x]] for x in ids])
        j = int(np.argmax(yy))
        s = 1 if ids[j] in E else -1
        dsigned = 100 * (sum(y[pos[x]] for x in E) - sum(y[pos[x]] for x in Lv)) / T
        row["delta_signed"] = dsigned
        row["max_customer"] = ids[j]
        row["max_customer_side"] = "entrant" if s == 1 else "leaver"
        row["max_customer_share_of_total_pct"] = 100 * yy[j] / T
        row["H"] = yy[j] / yy.sum() if yy.sum() > 0 else np.nan
        row["delta_rem"] = dsigned - s * 100 * yy[j] / T
        rows.append(row)
    print(nm, "R4-1~3 완료", flush=True)

R = pd.DataFrame(rows)
R.to_csv(R4 / "random_replacement_variants.csv", index=False)
BT = ["orig", "rev", "fix_orig", "fix_rev"]
summ = []
for nm, g in R.groupby("unit", sort=False):
    ev = g[g.event]
    rest = g[~g.event]
    for bt in BT:
        summ.append(dict(unit=nm, benchmark=bt, large_exceed=f"{int(ev[f'{bt}_exceed'].sum())}/{len(ev)}",
                         all_exceed=f"{int(g[f'{bt}_exceed'].sum())}/{len(g)}",
                         rest_exceed=f"{int(rest[f'{bt}_exceed'].sum())}/{len(rest)}",
                         large_fixed_side=int(ev[f"{bt}_fixed_side"].sum()),
                         large_q95_range=f"{ev[f'{bt}_q95'].min():.2f}-{ev[f'{bt}_q95'].max():.2f}" if len(ev) else ""))
    summ.append(dict(unit=nm, benchmark="all four", large_exceed=f"{int(ev.exceed_all4.sum())}/{len(ev)}",
                     all_exceed=f"{int(g.exceed_all4.sum())}/{len(g)}", rest_exceed=f"{int(rest.exceed_all4.sum())}/{len(rest)}",
                     large_fixed_side="", large_q95_range=""))
S = pd.DataFrame(summ)
S.to_csv(R4 / "random_replacement_summary.csv", index=False)
L += ["## R4-1 무작위 교체 기준: 방향·순위대", "",
      "orig = code/48(대표 쌍 a 명단 기준, 실제 교체 고객 순위 범위), rev = 반대 방향(b 명단 기준), fix = 선정선 양쪽 고정 폭 "
      "w = ceil(0.05·|U|) 순위대. exceed = 실제 |ΔC| > 무작위 95% 분위. large_fixed_side = 큰 변화 중 한쪽 후보 수가 교체 인원과 같아 추출이 고정된 수.", ""]
L += r3.md(S) + [""]
cols = ["unit", "transition_id", "method", "rule", "replacements", "actual_abs_delta", "orig_band", "orig_pool_in", "orig_pool_out", "orig_q95",
        "rev_band", "rev_pool_in", "rev_pool_out", "rev_q95", "fix_orig_q95", "fix_rev_q95", "exceed_all4"]
L += ["### 큰 변화 교체별", ""] + r3.md(R[R.event][cols], 2) + [""]

L += ["## R4-2 선택 조건", "",
      "orig_n_gt1 = 원래 기준 무작위 2,000회 중 |ΔC| > 1%p 추출 수, orig_cond_tail = 그 안에서 실제 이상 비율(20개 미만이면 판정 불가). "
      "q95<1 = 무작위 95% 분위가 1%p 미만이라 1%p 초과로 고르면 자동으로 초과하는 교체.", ""]
C2 = R[R.event][["unit", "transition_id", "method", "rule", "actual_abs_delta", "orig_q95", "orig_n_gt1", "orig_cond_tail"]].copy()
C2["q95_lt1"] = C2.orig_q95 < 1
L += r3.md(C2, 3) + [""]
for nm, g in C2.groupby("unit", sort=False):
    a = g.dropna(subset=["orig_cond_tail"])
    L.append(f"- {nm}: 큰 변화 {len(g)}개 중 q95<1 {int(g.q95_lt1.sum())}개, 조건부 비교 가능 {len(a)}개, "
             f"그중 조건부 꼬리 < 0.05 {int((a.orig_cond_tail < .05).sum())}개")
L.append("")

L += ["## R4-3 최대 고객 기여 제거 (명단·분모 고정)", ""]
C3 = R[R.event][["unit", "transition_id", "method", "rule", "delta_signed", "max_customer", "max_customer_side",
                 "max_customer_share_of_total_pct", "H", "delta_rem"]]
L += r3.md(C3, 3) + [""]
for nm, g in C3.groupby("unit", sort=False):
    L.append(f"- {nm}: 큰 변화 {len(g)}개 중 최대 고객 기여를 빼면 |ΔC| ≤ 1%p {int((g.delta_rem.abs() <= 1).sum())}개, "
             f"남은 |ΔC| 최대 {g.delta_rem.abs().max():.2f}%p, 최대 고객 {sorted(set(g.max_customer))}")
allg = R.groupby("unit", sort=False).apply(lambda g: f"{int((g.delta_rem.abs() > 1).sum())}/{len(g)}", include_groups=False)
L += [f"- 전체 고유 교체에서 최대 고객을 빼고도 |ΔC| > 1%p인 수: {dict(allg)}", ""]
print("R4-1~3 요약 완료", flush=True)

# ---------------- R4-4 순위 이동 경로 ----------------
paths = []
for D in DATA:
    nm = D["name"]
    SC, FITS = r3.all_scores(D)
    U, H, k = D["U"], D["H"], D["k"]
    BASE = {"main": ("match", "exclude", "none", "keep"), "Olist": ("delivered", "exclude", "none", "keep")}[nm]
    CASES = {"main": [(17450, "bgnbd", "cancellation", "delete", "match"),
                      (12415, "bgnbd", "non_product", "include", "exclude"),
                      (12415, "rfm", "non_product", "include", "exclude")],
             "Olist": [(95535, "bgnbd_spend", "cancellation", "all", "delivered")]}[nm]
    for cid, m, rule, va, vb in CASES:  # code/47과 같은 기준 설정(다른 규칙은 기준값)
        i = r3.RULES.index(rule)
        ka = tuple(va if j == i else v for j, v in enumerate(BASE))
        kb = tuple(vb if j == i else v for j, v in enumerate(BASE))
        fa, fb = D["feats"][ka], D["feats"][kb]
        own = fa.copy()
        own.loc[cid] = fb.loc[cid]
        rec = dict(unit=nm, customer=cid, method=m, a="/".join(ka), b="/".join(kb), k=k)
        rec["r1_A"] = int(r3.order(SC[ka], H, m, U)[cid])
        rec["r4_B_refit"] = int(r3.order(SC[kb], H, m, U)[cid])
        if m.startswith("bgnbd"):
            pa = FITS[ka]["params"]
            rec["r2_own_fixed"] = int(r3.order(r3.scores_fixed(own, H, pa, D["t_weeks"]), H, m, U)[cid])
            rec["r3_all_fixed"] = int(r3.order(r3.scores_fixed(fb, H, pa, D["t_weeks"]), H, m, U)[cid])
        else:
            def rfm_fixed(feat):
                a0 = fa[fa["act"]]
                a1 = feat[feat["act"]]
                out = pd.Series(0, index=a1.index)
                for col, sign in (("recency_days", -1), ("F", 1), ("M", 1)):
                    ref = pd.DataFrame({"v": sign * a0[col].astype(float), "h": H.reindex(a0.index)}).sort_values(["v", "h"])
                    keys = list(zip(ref.v, ref.h))
                    nref = len(keys)
                    cuts = [keys[math.ceil(q * nref / 5)] for q in range(1, 5)]
                    v1 = list(zip(sign * a1[col].astype(float), H.reindex(a1.index)))
                    qv = np.array([1 + sum(x >= c_ for c_ in cuts) for x in v1])
                    if col == "M":
                        qv[a1["M"].values < 0] = 1
                    out += qv
                sc = pd.DataFrame(index=feat.index)
                sc["rfm"] = out.reindex(feat.index).astype(float)
                sc["active"] = feat["act"]
                return sc
            sa = rfm_fixed(fa)
            assert (sa["rfm"].dropna() == SC[ka]["rfm"].dropna()).mean() > 0.999, "A 경계 재현 실패"
            rec["r2_own_fixed"] = int(r3.order(rfm_fixed(own), H, m, U)[cid])
            rec["r3_all_fixed"] = int(r3.order(rfm_fixed(fb), H, m, U)[cid])
        for s_ in ("r1_A", "r2_own_fixed", "r3_all_fixed", "r4_B_refit"):
            rec[s_.split("_")[0] + "_sel"] = rec[s_] <= k
        paths.append(rec)
P = pd.DataFrame(paths)
P.to_csv(R4 / "rank_paths.csv", index=False)
L += ["## R4-4 순위 이동 경로", "",
      "r1 = A 그대로, r2 = 이 고객 특징만 B(나머지·모수·분위 경계 A), r3 = 모든 특징 B·모수/경계 A 고정, r4 = 모두 B로 재적합·재계산. 선정 = 순위 ≤ k.", ""]
L += r3.md(P[["unit", "customer", "method", "a", "b", "k", "r1_A", "r2_own_fixed", "r3_all_fixed", "r4_B_refit"]], 0) + [""]
print("R4-4 완료", flush=True)

# ---------------- R4-5 Holm 묶음 ----------------
boot = pd.read_parquet(r3.OUT / "bootstrap_more" / "boot_capture_B2000.parquet")
SWITCH_ORDER = ["S1", "S2", "S3", "S4"]
COMPS = [("S2", "include", "exclude"), ("S3", "none", "cap"), ("S4", "keep", "drop"),
         ("S1", "delete", "match"), ("S1", "signed", "match"), ("S1", "delete", "signed")]
wide = boot.pivot_table(index=["rep", "method"], columns=SWITCH_ORDER, values="capture")
effb = []
for sw, lo, hi in COMPS:
    j = SWITCH_ORDER.index(sw)
    cols_lo = [c for c in wide.columns if c[j] == lo]
    cols_hi = [tuple(hi if i == j else x for i, x in enumerate(c)) for c in cols_lo]
    dd = wide[cols_hi].values - wide[cols_lo].values
    effb.append(pd.DataFrame({"rep": wide.index.get_level_values(0), "method": wide.index.get_level_values(1),
                              "rule": f"{sw} {lo}→{hi}", "eff": dd.mean(axis=1)}))
effb = pd.concat(effb)
nrep = effb.rep.nunique()


def holm(pv):
    pv = np.asarray(pv, float)
    o = np.argsort(pv, kind="stable")
    adj = np.empty_like(pv)
    run = 0.0
    for rr, i in enumerate(o):
        run = max(run, min(1.0, (len(pv) - rr) * pv[i]))
        adj[i] = run
    return adj


hr = []
for (m, rule), g in effb.groupby(["method", "rule"]):
    e = g["eff"].values
    lo_, hi_ = int((e <= -0.01).sum()), int((e >= 0.01).sum())
    le0, ge0 = int((e <= 0).sum()), int((e >= 0).sum())
    alwayszero = bool(np.all(e == 0))
    structural = alwayszero and rule == "S1 delete→signed" and m in ("bgnbd", "purchase_days")
    hr.append(dict(method=m, rule=rule, reps=len(e), always_zero=alwayszero, structural_by_design=structural,
                   observed_zero=alwayszero and not structural, n_le_m1=lo_, n_ge_p1=hi_, n_le0=le0, n_ge0=ge0,
                   p_tost=max(lo_, hi_) / len(e), p_zero=1.0 if alwayszero else min(1.0, 2 * min(le0, ge0) / len(e))))
HB = pd.DataFrame(hr)
fam = {"30": np.ones(len(HB), bool), "28": ~HB.structural_by_design.values, "24": ~HB.always_zero.values}
for fn, msk in fam.items():
    for col in ("p_tost", "p_zero"):
        HB[f"{col}_holm{fn}"] = np.nan
        HB.loc[msk, f"{col}_holm{fn}"] = holm(HB.loc[msk, col])
    eq = HB[f"p_tost_holm{fn}"] < 0.05
    HB[f"eq_holm{fn}"] = eq | (~msk & HB.always_zero)
    HB[f"excl0_holm{fn}"] = HB[f"p_zero_holm{fn}"] < 0.05
HB.to_csv(R4 / "holm_families.csv", index=False)
L += ["## R4-5 Holm 보정 묶음", "",
      f"- 부트스트랩 유효 반복 {nrep}회. 항상 0인 효과 {int(HB.always_zero.sum())}개 = 설계상 0(날짜 기반 두 방법의 삭제→부호 합산) "
      f"{int(HB.structural_by_design.sum())}개 + 이 자료에서 관찰된 0 {int(HB.observed_zero.sum())}개.",
      f"- 원시: 동등(TOST p<0.05) {int((HB.p_tost < .05).sum())}/30, 0 차이(p<0.05) {int((HB.p_zero < .05).sum())}/30."]
for fn in fam:
    L.append(f"- Holm {fn}개 묶음: 동등 {int(HB[f'eq_holm{fn}'].sum())}/30, 0과 다름 {int(HB[f'excl0_holm{fn}'].sum())}/30")
bd = HB[(HB.p_tost > 0) & (HB.p_tost < .05)]
L += [f"- 동등 판정이 꼬리 건수 몇 개에 달린 효과(원시 p_tost 0 초과 0.05 미만): "
      + "; ".join(f"{r.method} {r.rule} (꼬리 {max(r.n_le_m1, r.n_ge_p1)}건, Holm30 {r.p_tost_holm30:.4f})" for r in bd.itertuples()), ""]
L += r3.md(HB[["method", "rule", "always_zero", "structural_by_design", "n_le_m1", "n_ge_p1", "n_le0", "n_ge0", "p_tost",
               "p_tost_holm30", "p_tost_holm28", "p_zero", "p_zero_holm30"]], 4) + [""]
# 수렴 실패 11회: code/36과 같은 난수로 복원해 영향 고객 추출 횟수 비교
import rules_config as rc  # noqa: E402
Um = DATA[0]["U"]
fail = sorted(set(range(2000)) - set(boot["rep"].unique()))
cnt = {}
for b_ in range(2000):
    idx_ = np.random.default_rng([rc.TIE_SEED, b_]).integers(0, len(Um), len(Um))
    ids_ = Um.values[idx_]
    cnt[b_] = {w_: int((ids_ == w_).sum()) for w_ in (17450, 12415)}
CF = pd.DataFrame(cnt).T.rename_axis("rep").reset_index()
CF["failed"] = CF.rep.isin(fail)
CF.to_csv(R4 / "bootstrap_failed_reps.csv", index=False)
L += [f"- BG/NBD 수렴 실패 반복 {len(fail)}개(번호 {fail}): 해당 반복은 모든 방법·효과에서 통째로 제외, 재시도 없음(code/36). "
      f"중복 추출 고객은 복사본마다 다른 동점 해시를 갖는 독립 복사본으로 처리.",
      f"- 실패 반복에서 17450 추출 횟수 평균 {CF[CF.failed][17450].mean():.2f}(전체 {CF[17450].mean():.2f}), "
      f"12415 평균 {CF[CF.failed][12415].mean():.2f}(전체 {CF[12415].mean():.2f}); "
      f"17450이 0회인 비율 실패 {(CF[CF.failed][17450] == 0).mean():.2f} vs 전체 {(CF[17450] == 0).mean():.2f}.", ""]
print("R4-5 완료", flush=True)

# ---------------- R4-6 표 10 검산 ----------------
t10 = []
for nm, d in (("main", r3.RC / "audit"), ("Olist", r3.RC / "audit_olist")):
    p, _, _ = r3.read_unit(d)
    for scope, sub in (("all", p), ("unique", ax.unique_pairs(p))):
        sub = sub.reset_index(drop=True)
        ev = (sub.abs_delta_pp > 1).astype(int).values
        slots = len(sub) * 0.2
        cr = ax.credit(sub["max_train_pp"], 20)
        rec = dict(unit=nm, scope=scope, pairs=len(sub), no_change_pairs=int((sub.replacements == 0).sum()), events=int(ev.sum()),
                   budget=slots, hits=float((cr * ev).sum()))
        rec["recall"] = rec["hits"] / ev.sum() if ev.sum() else np.nan
        rec["precision"] = rec["hits"] / slots
        cr2 = ax.credit(sub["replacements"], 20)
        rec["recall_replacements"] = float((cr2 * ev).sum() / ev.sum()) if ev.sum() else np.nan
        wm = np.zeros(len(sub))
        parts = []
        for m, g in sub.groupby("method"):
            wm[g.index] = ax.credit(g["max_train_pp"], 20)
            parts.append(f"{m}:{len(g) * 0.2:.1f}슬롯/{int(ev[g.index].sum())}건→{float((wm[g.index] * ev[g.index]).sum()):.2f}")
        rec["per_method_hits"] = float((wm * ev).sum())
        rec["per_method_recall"] = rec["per_method_hits"] / ev.sum() if ev.sum() else np.nan
        rec["per_method_detail"] = "; ".join(parts)
        t10.append(rec)
T10 = pd.DataFrame(t10)
T10.to_csv(R4 / "table10_check.csv", index=False)
L += ["## R4-6 표 10 검산 (예산 20%)", ""] + r3.md(T10, 3) + [""]

# ---------------- R4-7 사실 확인 ----------------
Dm = DATA[0]
y = Dm["Y"]
L += ["## R4-7 사실 확인", "",
      f"- 주 기간 평가 매출 합 ΣY = £{y.sum():,.4f} (원고 £6,579,794), 고객 {len(y)}명, 음수 고객 {int((y < 0).sum())}명.",
      f"- Olist 95535 학습기간 주문: {', '.join(f'{v:.2f}' for v in DATA[1]['feats'][('delivered', 'exclude', 'none', 'keep')].loc[[95535], 'M'])} (2건 합계, 화폐 단위는 Olist 원자료 BRL; 주문별 56.00·56.00은 report_49).",
      "- 이동창 무작위 비교: code/48·52는 주 기간·Olist만 계산(창은 미실시). 큰 변화가 있는 창: report_47 1절(w2010-06은 0개).", ""]

# ---------------- R4-8 RQ4 ----------------
import importlib.util  # noqa: E402
_sp = importlib.util.spec_from_file_location("x30", Path(__file__).resolve().parent / "30_rq4_capture_link.py")
x30 = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(x30)
ab = pd.read_csv(r3.R3 / "rq4_bulk_ablation.csv")
worst = ab.groupby("run_id").delta_orig_pp.min()
items = pd.read_csv(x30.SRC, dtype=str).fillna("")
cond = items[items.run_id.isin(worst.index) & (items.defect == "large_qty")].drop_duplicates("run_id").set_index("run_id")["param"]
CQ = pd.DataFrame({"param": cond, "worst_pp": worst}).reset_index(names="run_id")
CQ["loss_gt1"] = CQ.worst_pp < -1
CQ.to_csv(R4 / "rq4_bulk_conditions.csv", index=False)
cs = CQ.groupby("param").agg(runs=("run_id", "size"), loss_gt1=("loss_gt1", "sum"), worst_pp=("worst_pp", "min"),
                             models=("run_id", lambda x: ",".join(sorted({v.split("_")[1] for v in x})))).reset_index()
Lr = ab[ab.delta_orig_pp < -1]
den = Lr[Lr.base_has_17450]
L += ["## R4-8 RQ4 대량 주문 삭제 세부", "",
      f"- 대량 주문 삭제가 적용된 실행 {len(CQ)}회, 1%p 넘는 하락 실행 {int(CQ.loss_gt1.sum())}회의 서로 다른 삭제 조건 "
      f"{CQ[CQ.loss_gt1].param.nunique()}개: { {k_: int(v_) for k_, v_ in CQ[CQ.loss_gt1].param.value_counts().items()} }", ""]
L += r3.md(cs.sort_values("worst_pp"), 2) + [""]
L += [f"- 1%p 넘게 떨어진 실행×방법 {len(Lr)}개 중 기준 명단에 17450이 있던 것 {len(den)}개(방법: { {k_: int(v_) for k_, v_ in den.method.value_counts().items()} }), "
      f"그중 원래 명단에서 17450이 빠진 것 {int((~den.in_orig_17450).sum())}개 → 원고의 '18 of the 20' 분모 = 이 {len(den)}개.",
      f"- 같은 47개 중 되돌림으로 17450이 돌아온 경우 {int(((~Lr.in_orig_17450) & Lr.in_abl_17450).sum())}개(기준 명단에 없던 방법 포함).", ""]
(R4 / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L))
