"""외부 심사 3차 추가 분석 1·3·5·6·8: 고유 교체 집계, 핵심 고객 경로, 선정 비율 구간, 사전 탐지 비교 기준, 매출 집중
(결과 산출 뒤 추가한 탐색적·기술 분석, D46, 원고 미반영). 정의: etc/review3_analyses_definitions.md (커밋 9671194, 적용 전 고정).
실행: python code/47_review3_structure.py   (먼저 42·44·45 실행)
결과: output/reviewer_checks/review3/{unique_*.csv, comparators.csv, key_paths.csv, k_range.csv, concentration.csv, report_47.md}
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_extra as ax  # noqa: E402
import review3_common as r3  # noqa: E402
from targeting import METHODS  # noqa: E402

r3.R3.mkdir(parents=True, exist_ok=True)
L = ["# 외부 심사 3차 추가 분석 1·3·5·6·8 (결과 산출 뒤 추가, 탐색적·기술)", "",
     "- 정의: etc/review3_analyses_definitions.md (적용 전 커밋 9671194). 큰 변화 = |포착률 변화| > 1%p.", ""]

# ---------------- 1. 고유 교체 집계 ----------------
U1, U1m = [], []
for name, d in r3.units():
    p, c, l = r3.read_unit(d)
    sets = {k: frozenset(g["customer_id"]) for k, g in l.groupby(["method", *r3.RULES])}
    nxt = c.set_index("customer_id")["next_revenue"].astype(float)
    p["listpair"] = [frozenset([sets[(r.method, *[str(getattr(r, f"{x}_a")) for x in r3.RULES])],
                                sets[(r.method, *[str(getattr(r, f"{x}_b")) for x in r3.RULES])]]) for r in p.itertuples()]
    p["ev"] = p.abs_delta_pp > 1
    mv = p[p.replacements > 0]
    ev = p[p.ev]
    peaks = set()
    for r in ev.itertuples():
        a, b = list(r.listpair) if len(r.listpair) == 2 else (r.listpair, r.listpair)
        peaks.add(nxt.loc[list(a ^ b)].idxmax())
    U1.append(dict(unit=name, pairs=len(p), moved_pairs=len(mv), distinct_list_pairs=mv.listpair.nunique(),
                   unique_transitions=mv.transition_id.nunique(), events_pairs=len(ev),
                   events_list_pairs=ev.listpair.nunique(), events_transitions=ev.transition_id.nunique(),
                   events_peak_customers=len(peaks), peak_ids=";".join(sorted(map(str, peaks)))))
    for (m, rule), g in p.groupby(["method", "changed_rule"]):
        gm, ge = g[g.replacements > 0], g[g.ev]
        if len(ge):
            U1m.append(dict(unit=name, method=m, rule=rule, pairs=len(g), moved=len(gm), transitions=gm.transition_id.nunique(),
                            events=len(ge), event_transitions=ge.transition_id.nunique()))
U1, U1m = pd.DataFrame(U1), pd.DataFrame(U1m)
U1.to_csv(r3.R3 / "unique_units.csv", index=False)
U1m.to_csv(r3.R3 / "unique_by_method_rule.csv", index=False)
L += ["## 1. 고유 교체 집계", ""] + r3.md(U1) + ["", "### 큰 변화가 있는 방법 × 규칙", ""] + r3.md(U1m) + [""]

# ---------------- 6. 사전 탐지 비교 기준 (예산 20%) ----------------
CMP = []
for name, d in r3.units():
    p, _, _ = r3.read_unit(d)
    for scope, sub in [("all", p), ("unique", ax.unique_pairs(p))]:
        sub = sub.reset_index(drop=True)
        ev = (sub.abs_delta_pp > 1).astype(int).values
        n_ev = ev.sum()
        row = dict(unit=name, scope=scope, pairs=len(sub), events=int(n_ev), random=0.20)
        if n_ev == 0:
            CMP.append(row)
            continue
        for s in ax.SCORES:
            row[s] = float((ax.credit(sub[s], 20) * ev).sum() / n_ev)
        # 방법별 상위 20%씩
        w = np.zeros(len(sub))
        for m, g in sub.groupby("method"):
            w[g.index] = ax.credit(g["max_train_pp"], 20)
        row["max_train_per_method"] = float((w * ev).sum() / n_ev)
        # 사후 상한 참고: 큰 변화가 가장 많은 방법 하나의 쌍 전부(그 방법 쌍 수가 예산보다 크면 예산만큼 비례)
        slots = len(sub) * 0.20
        best = sub.assign(ev=ev).groupby("method").agg(n=("ev", "size"), e=("ev", "sum"))
        best["got"] = best.e * np.minimum(1, slots / best.n)
        row["one_method_posthoc"] = float(best.got.max() / n_ev)
        row["one_method_name"] = best.got.idxmax()
        CMP.append(row)
CMP = pd.DataFrame(CMP)
CMP.to_csv(r3.R3 / "comparators.csv", index=False)
L += ["## 6. 사전 탐지 비교 기준 (예산 20%, recall)", "",
      "one_method_posthoc = 큰 변화가 가장 많은 방법 하나의 쌍을 예산만큼 본 경우(결과를 본 사후 참고값).", ""] + r3.md(CMP) + [""]

# ---------------- 3·5·8: 순위가 필요한 분석 (주 기간, Olist) ----------------
CASES = {"main": [("17450", "bgnbd", "cancellation", "delete", "match"), ("12415", "bgnbd", "non_product", "include", "exclude"),
                  ("12415", "rfm", "non_product", "include", "exclude"), ("17450", "bgnbd", "non_product", "include", "exclude")],
         "Olist": [("95535", "bgnbd_spend", "cancellation", "all", "delivered")]}
BASE = {"main": ("match", "exclude", "none", "keep"), "Olist": ("delivered", "exclude", "none", "keep")}
KP, KR, CON = [], [], []
for D in (r3.load_main(), r3.load_olist()):
    nm = D["name"]
    SC, FITS = r3.all_scores(D)
    U, Y, H, N, k = D["U"], D["Y"], D["H"], len(D["U"]), D["k"]
    train = D["feats"][BASE[nm]]["M"].clip(lower=0)
    ypct, tpct = Y.rank(pct=True), train.rank(pct=True)
    for cid, m, rule, va, vb in CASES[nm]:
        c = int(cid)
        i = r3.RULES.index(rule)
        ka = tuple(va if j == i else v for j, v in enumerate(BASE[nm]))
        kb = tuple(vb if j == i else v for j, v in enumerate(BASE[nm]))
        ra, rb = r3.order(SC[ka], H, m, U), r3.order(SC[kb], H, m, U)
        row = dict(unit=nm, customer=cid, method=m, rule=rule, a=va, b=vb, k=k)
        for tag, key, rk in (("a", ka, ra), ("b", kb, rb)):
            f = D["feats"][key].loc[c]
            row.update({f"F_{tag}": int(f.F), f"x_{tag}": f.x, f"tx_{tag}": round(f.tx, 2), f"T_{tag}": round(f["T"], 2),
                        f"recency_{tag}": f.recency_days, f"M_{tag}": round(f.M, 2), f"score_{tag}": SC[key].loc[c, m],
                        f"rank_{tag}": int(rk.loc[c]), f"selected_{tag}": bool(rk.loc[c] <= k)})
        if m in ("bgnbd", "bgnbd_spend"):
            pa = FITS[ka]["params"]
            row["params_a"] = ";".join(f"{v:.4g}" for v in pa)
            row["params_b"] = ";".join(f"{v:.4g}" for v in FITS[kb]["params"])
            # (i) 모수 A 고정, 특징 전부 B
            r_i = r3.order(r3.scores_fixed(D["feats"][kb], H, pa, D["t_weeks"]), H, m, U)
            # (ii) 이 고객 특징만 B, 나머지·모수 A
            fmix = D["feats"][ka].copy()
            fmix.loc[c] = D["feats"][kb].loc[c]
            r_ii = r3.order(r3.scores_fixed(fmix, H, pa, D["t_weeks"]), H, m, U)
            row.update(rank_b_params_fixed=int(r_i.loc[c]), rank_own_change_only=int(r_ii.loc[c]))
        row.update(train_pct=round(100 * tpct.loc[c], 2), eval_pct=round(100 * ypct.loc[c], 2),
                   eval_share_pct=round(100 * Y.loc[c] / Y.sum(), 2))
        KP.append(row)
        lo, hi = sorted([int(ra.loc[c]), int(rb.loc[c])])
        kk = np.arange(1, int(0.3 * N) + 1)
        KR.append(dict(unit=nm, customer=cid, method=m, rule=rule, rank_a=int(ra.loc[c]), rank_b=int(rb.loc[c]),
                       k_from=lo, k_to=hi - 1, pct_from=round(100 * lo / N, 2), pct_to=round(100 * (hi - 1) / N, 2),
                       share_of_1to30pct=round(float(((kk >= lo) & (kk < hi)).mean()), 3), k_main=k))
    # 8. 매출 집중
    def top_share(s, q):
        s = s.sort_values(ascending=False)
        return float(s.iloc[:max(1, int(np.ceil(q * len(s))))].sum() / s.sum())

    ys = np.sort(Y.values)
    gini = float(1 - 2 * np.sum(np.cumsum(ys) / ys.sum()) / len(ys) + 1 / len(ys))
    CON.append(dict(unit=nm, N=N, eval_zero_share=float((Y == 0).mean()),
                    eval_top1=top_share(Y, .01), eval_top5=top_share(Y, .05), eval_top10=top_share(Y, .10),
                    train_top1=top_share(train, .01), train_top5=top_share(train, .05), train_top10=top_share(train, .10),
                    gini_eval=gini, spearman_train_eval=float(pd.concat([train, Y], axis=1).corr(method="spearman").iloc[0, 1])))
KP, KR, CON = pd.DataFrame(KP), pd.DataFrame(KR), pd.DataFrame(CON)
KP.to_csv(r3.R3 / "key_paths.csv", index=False)
KR.to_csv(r3.R3 / "k_range.csv", index=False)
CON.to_csv(r3.R3 / "concentration.csv", index=False)
L += ["## 3. 핵심 고객 경로 (나머지 규칙은 기준 설정)", "",
      "rank_b_params_fixed = BG/NBD 모수를 A 값으로 고정하고 특징만 B, rank_own_change_only = 이 고객 특징만 B(나머지·모수 A).", ""]
L += r3.md(KP.T.reset_index().rename(columns={"index": "item"}), 3) + [""]
L += ["## 5. 선정 상태가 갈리는 k 범위", ""] + r3.md(KR) + [""]
L += ["## 8. 매출 집중", ""] + r3.md(CON, 3) + [""]
(r3.R3 / "report_47.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L))
