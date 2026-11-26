"""18. 독립 데이터 재현 분석: CDNOW, Olist (수정 기록 D16, 명세 etc/external_replication_spec.md)

Online Retail II와 같은 선정 방법·동점 처리·지표(targeting.py, bgnbd.py)를 두 독립 자료에 적용한다.
실행: python code/18_external_replication.py   (먼저 17로 자료를 받음)
입력: input_data/external/cdnow/CDNOW_master.txt, input_data/external/olist/*.csv
결과: output/external/<자료>_metrics.csv, <자료>_rule_effects.csv, output/external/external_replication.md
"""
import itertools
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import targeting  # noqa: E402
from targeting import METHODS, features, scores, select, tie_hash  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
IN = ROOT / "input_data" / "external"
OUT = ROOT / "output" / "external"
OUT.mkdir(parents=True, exist_ok=True)
LABEL = {"past_sales": "과거 매출", "purchase_days": "과거 구매일 수", "rfm": "RFM", "bgnbd": "BG/NBD",
         "bgnbd_spend": "BG/NBD × 과거 지출"}


def customer_days(rows):
    """rows: customer_id, purchase_date, amount (모두 구매 행) → 05와 같은 형식의 고객 × 날짜."""
    cd = rows.groupby(["customer_id", "purchase_date"]).agg(net_amount=("amount", "sum")).reset_index()
    cd["is_purchase_day"] = True
    return cd


def evaluate(name, scen, U, Y, ref, t_weeks, baseline, levels, order):
    """scen: {(수준들): customer_days}. 반환: 지표 DataFrame, 규칙 효과 DataFrame, 기술 요약 dict."""
    k = math.ceil(0.1 * len(U))
    H = pd.Series([tie_hash(c) for c in U], index=U)
    targeting.REF = pd.Timestamp(ref)
    Y = Y.reindex(U).fillna(0.0)
    o = pd.DataFrame({"y": Y, "h": H}).sort_values(["y", "h"], ascending=[False, True])
    truth = set(o.index[:k])
    cache, sel, fits = {}, {}, {}
    for key, cd in scen.items():
        sc, f = scores(features(cd, U), H, cache, t_weeks=t_weeks)
        fits[key] = f
        for m in METHODS:
            sel[(key, m)] = select(sc, H, m, U, k)
    rows = []
    for (key, m), A in sel.items():
        As, B = set(A), set(sel[(baseline, m)])
        r = {"dataset": name, "scenario": "_".join(f"{s}-{v}" for s, v in zip(levels, key)), "method": m, "N": len(U), "k": k}
        r.update(dict(zip(levels, key)))
        r.update({"capture": Y.loc[A].sum() / Y.sum(), "jaccard_vs_baseline": len(As & B) / len(As | B),
                  "swapped_vs_baseline": len(B - As), "precision_at_10": len(As & truth) / k,
                  "baseline": key == baseline, "bgnbd_converged": fits[key]["converged"]})
        rows.append(r)
    met = pd.DataFrame(rows)
    eff = []
    for m in METHODS:
        g = met[met["method"] == m].set_index(list(levels))["capture"]
        for i, s in enumerate(levels):
            for a, b in itertools.combinations(order[s], 2):   # 명세에 적은 수준 순서(앞 → 뒤)
                d = [g[k2] - g[k1] for k1 in g.index if k1[i] == a
                     for k2 in [tuple(b if j == i else v for j, v in enumerate(k1))]]
                eff.append({"dataset": name, "method": m, "rule": f"{s} {a}→{b}", "pairs": len(d),
                            "mean_diff": float(np.mean(d)), "min_diff": float(np.min(d)), "max_diff": float(np.max(d))})
    # 평가기간 구매 고객 중 명단에 든 비율(재현율). Olist처럼 구매 고객 < k이면 적중률 대신 이것을 봄
    buyers = set(Y.index[Y > 0])
    met["eval_buyers_in_list"] = [len(set(sel[(tuple(r[l] for l in levels), r["method"])]) & buyers) for _, r in met.iterrows()]
    met["recall_eval_buyers"] = met["eval_buyers_in_list"] / max(len(buyers), 1)
    met["precision_defined"] = len(buyers) >= k
    # 평가 표본 변동: 기준 시나리오 명단을 고정하고 고객을 복원추출 200회 → 포착률 95% 구간 폭(선정 재적합 없음)
    rng_ = np.random.default_rng(20261125)
    yv = Y.values
    boot = {m: [] for m in METHODS}
    inlist = {m: np.isin(U.values, sel[(baseline, m)]) for m in METHODS}
    for _ in range(200):
        idx = rng_.integers(0, len(U), len(U))
        tot = yv[idx].sum()
        for m in METHODS:
            boot[m].append(yv[idx][inlist[m][idx]].sum() / tot)
    ci = {m: float(np.percentile(boot[m], 97.5) - np.percentile(boot[m], 2.5)) for m in METHODS}
    met["boot_ci_width_eval_only"] = met["method"].map(ci)
    desc = {"N": len(U), "k": k, "eval_buyers": len(buyers), "Y_total": float(Y.sum()), "Y_positive_share": float((Y > 0).mean()),
            "top10pct_Y_share": float(Y.loc[list(truth)].sum() / Y.sum())}
    return met, pd.DataFrame(eff), desc


# ---------------- CDNOW ----------------
def run_cdnow():
    raw = pd.read_csv(IN / "cdnow" / "CDNOW_master.txt", sep=r"\s+", skiprows=1, header=None,
                      names=["customer_id", "date", "qty", "amount"], dtype={"date": str})
    raw["date"] = pd.to_datetime(raw["date"], format="%Y%m%d")
    raw["row_id"] = np.arange(len(raw))
    n_raw = len(raw)
    d0 = raw[raw["amount"] > 0]                                   # 0단계: 금액 0 이하 제외
    tr = d0[d0["date"] < "1997-10-01"]
    ev = d0[(d0["date"] >= "1997-10-01") & (d0["date"] < "1998-07-01")]
    U = pd.Index(sorted(raw.loc[raw["date"] < "1997-10-01", "customer_id"].unique()))
    cap = int(np.ceil(tr["qty"].quantile(0.999)))
    scen = {}
    for s3, s4 in itertools.product(["none", "cap"], ["keep", "drop"]):
        d = tr if s4 == "keep" else tr.drop_duplicates(["customer_id", "date", "qty", "amount"])
        d = d.copy()
        if s3 == "cap":
            q = d["qty"].clip(upper=cap)
            d["amount"] = d["amount"] * q / d["qty"]
        d["purchase_date"] = d["date"]
        scen[(s3, s4)] = customer_days(d)
    Y = ev.groupby("customer_id")["amount"].sum()
    met, eff, desc = evaluate("CDNOW", scen, U, Y, "1997-09-30", 39.0, ("none", "keep"), ("S3", "S4"),
                              {"S3": ["none", "cap"], "S4": ["keep", "drop"]})
    desc.update({"rows_raw": n_raw, "rows_amount_le0": int((raw["amount"] <= 0).sum()),
                 "train_dup_rows": int(tr.duplicated(["customer_id", "date", "qty", "amount"]).sum()),
                 "qty_cap": cap, "train_rows_over_cap": int((tr["qty"] > cap).sum()),
                 "S1_cancel_records": 0, "S2_nonproduct_records": 0})
    return met, eff, desc


# ---------------- Olist ----------------
def run_olist():
    o = pd.read_csv(IN / "olist" / "olist_orders_dataset.csv", parse_dates=["order_purchase_timestamp"])
    cu = pd.read_csv(IN / "olist" / "olist_customers_dataset.csv")
    it = pd.read_csv(IN / "olist" / "olist_order_items_dataset.csv")
    o = o.merge(cu[["customer_id", "customer_unique_id"]], on="customer_id", how="left")
    ids = {u: i + 1 for i, u in enumerate(sorted(o["customer_unique_id"].unique()))}   # 해시용 정수 ID
    o["cid"] = o["customer_unique_id"].map(ids)
    o["day"] = o["order_purchase_timestamp"].dt.normalize()
    TS, TE, EE = "2017-01-01", "2018-01-01", "2018-09-01"
    otr = o[(o["order_purchase_timestamp"] >= TS) & (o["order_purchase_timestamp"] < TE)]
    oev = o[(o["order_purchase_timestamp"] >= TE) & (o["order_purchase_timestamp"] < EE)]
    U = pd.Index(sorted(otr["cid"].unique()))
    # 주문별 품목 구성 서명(S4 중복 주문 판정)
    sig = it.groupby("order_id").apply(lambda d: tuple(sorted(zip(d["product_id"], d["price"].round(2)))),
                                       include_groups=False).rename("sig")
    otr = otr.join(sig, on="order_id")
    otr = otr.sort_values(["order_purchase_timestamp", "order_id"])
    dup_orders = set(otr.loc[otr["sig"].notna() & otr.duplicated(["cid", "day", "sig"]), "order_id"])
    items = it.merge(otr[["order_id", "cid", "day", "order_status"]], on="order_id")
    items = items.sort_values(["order_id", "order_item_id"])
    items["line_n"] = items.groupby(["order_id", "product_id", "seller_id"]).cumcount() + 1   # 묶음 안 순번
    line_q = items.groupby(["order_id", "product_id", "seller_id"]).size()
    cap = int(np.ceil(line_q.quantile(0.999)))
    S1 = {"all": None, "drop_cancel": {"canceled", "unavailable"}, "delivered": "delivered"}
    scen = {}
    for s1, s2, s3, s4 in itertools.product(["all", "drop_cancel", "delivered"], ["include", "exclude"],
                                            ["none", "cap"], ["keep", "drop"]):
        d = items if s4 == "keep" else items[~items["order_id"].isin(dup_orders)]
        d = d.assign(amount=d["price"] + (d["freight_value"] if s2 == "include" else 0.0))
        if s3 == "cap":
            d = d[d["line_n"] <= cap]
        if s1 == "drop_cancel":
            d = d[~d["order_status"].isin(S1[s1])]
        elif s1 == "delivered":
            d = d[d["order_status"] == "delivered"]
        scen[(s1, s2, s3, s4)] = customer_days(d.rename(columns={"cid": "customer_id"}).assign(purchase_date=d["day"]))
    ev_items = it.merge(oev[oev["order_status"] == "delivered"][["order_id", "cid"]], on="order_id")
    Y = ev_items.groupby("cid")["price"].sum()
    t_weeks = (pd.Timestamp(EE) - pd.Timestamp(TE)).days / 7
    met, eff, desc = evaluate("Olist", scen, U, Y, "2017-12-31", t_weeks,
                              ("delivered", "exclude", "none", "keep"), ("S1", "S2", "S3", "S4"),
                              {"S1": ["all", "drop_cancel", "delivered"], "S2": ["include", "exclude"],
                               "S3": ["none", "cap"], "S4": ["keep", "drop"]})
    # 참고: customer_id(주문마다 새 값)를 고객으로 쓰면 학습·평가 둘 다 있는 고객 수
    naive = len(set(otr["customer_id"]) & set(oev["customer_id"]))
    st = otr["order_status"].value_counts()
    desc.update({"orders_train": len(otr), "train_status": st.to_dict(), "dup_orders": len(dup_orders),
                 "qty_cap": cap, "lines_over_cap": int((line_q > cap).sum()),
                 "train_customers_with_eval_purchase": int((Y.reindex(U).fillna(0) > 0).sum()),
                 "naive_customer_id_overlap": naive, "eval_weeks": round(t_weeks, 2)})
    return met, eff, desc


# ---------------- Complete Journey ----------------
def run_cj():
    t = pd.read_parquet(IN / "completejourney" / "transactions.parquet")
    p = pd.read_parquet(IN / "completejourney" / "products.parquet")[["product_id", "department", "product_category"]]
    t = t.merge(p, on="product_id", how="left")
    t["day"] = t["transaction_timestamp"].dt.normalize()
    t["nonproduct"] = (t["department"].eq("COUPON") | t["product_category"].eq("COUPON/MISC ITEMS")
                       | t["department"].isna())
    tr_all = t[t["day"] < "2017-07-01"]
    U = pd.Index(sorted(tr_all["household_id"].unique()))
    d0 = t[(t["quantity"] > 0) & (t["sales_value"] > 0)]
    tr = d0[d0["day"] < "2017-07-01"]
    ev = d0[(d0["day"] >= "2017-07-01") & (d0["day"] < "2018-01-01") & ~d0["nonproduct"]]
    cap = int(np.ceil(tr["quantity"].quantile(0.999)))
    scen = {}
    for s2, s3 in itertools.product(["include", "exclude"], ["none", "cap"]):
        d = tr if s2 == "include" else tr[~tr["nonproduct"]]
        d = d.assign(amount=d["sales_value"] * (d["quantity"].clip(upper=cap) / d["quantity"] if s3 == "cap" else 1.0))
        scen[(s2, s3)] = customer_days(d.rename(columns={"household_id": "customer_id"}).assign(purchase_date=d["day"]))
    Y = ev.groupby("household_id")["sales_value"].sum()
    met, eff, desc = evaluate("CompleteJourney", scen, U, Y, "2017-06-30", 26.0, ("exclude", "none"), ("S2", "S3"),
                              {"S2": ["include", "exclude"], "S3": ["none", "cap"]})
    desc.update({"rows_raw": len(t), "rows_step0_removed": int(len(t) - len(d0)),
                 "train_nonproduct_rows": int(tr["nonproduct"].sum()),
                 "train_nonproduct_sales_share": round(float(tr.loc[tr["nonproduct"], "sales_value"].sum() / tr["sales_value"].sum()), 4),
                 "qty_cap": cap, "train_rows_over_cap": int((tr["quantity"] > cap).sum()),
                 "full_dup_rows": int(t.duplicated().sum()), "S1_cancel_records": 0})
    return met, eff, desc


def fmt_md(name, met, eff, desc):
    L = [f"## {name}", "", "자료 요약: " + ", ".join(f"{k} = {v}" for k, v in desc.items()), ""]
    b = met[met["baseline"]].set_index("method")
    prec_ok = bool(met["precision_defined"].iloc[0])
    L += ["| 방법 | 기준 포착률(%) | 시나리오 범위(%) | 범위 폭(%p) | 범위 폭(금액) | 평가 표본 95% 구간 폭(%p) | 최소 Jaccard | 최대 교체(명) | "
          + ("기준 적중률(%)" if prec_ok else "평가 구매 고객 중 명단 비율(%)") + " |", "|---|---|---|---|---|---|---|---|---|"]
    for m in METHODS:
        x = met[met["method"] == m]
        L.append(f"| {LABEL[m]} | {b.loc[m, 'capture']*100:.2f} | {x['capture'].min()*100:.2f} ~ {x['capture'].max()*100:.2f} | "
                 f"{(x['capture'].max()-x['capture'].min())*100:.2f} | {(x['capture'].max()-x['capture'].min())*desc['Y_total']:,.0f} | "
                 f"{b.loc[m, 'boot_ci_width_eval_only']*100:.2f} | {x['jaccard_vs_baseline'].min():.3f} | "
                 f"{x['swapped_vs_baseline'].max()} / {desc['k']} | "
                 f"{(b.loc[m, 'precision_at_10'] if prec_ok else b.loc[m, 'recall_eval_buyers'])*100:.2f} |")
    gap = (b["capture"].max() - b["capture"].min()) * 100
    rng = met.groupby("method")["capture"].agg(lambda v: v.max() - v.min()).max() * 100
    L += ["", f"- 기준 시나리오 방법 간 차이 {gap:.2f}%p, 정제 범위 최대 {rng:.2f}%p (비율 {rng/gap*100:.0f}%)",
          "- 평가 표본 구간 폭: 기준 시나리오 명단을 고정하고 고객을 200회 복원추출한 포착률의 2.5~97.5 백분위 폭(선정 재적합 없음)"]
    if not prec_ok:
        L.append(f"- 평가기간 구매 고객({desc['eval_buyers']:,}명)이 k({desc['k']:,})보다 적어 적중률(precision@10%)은 정의되지 않음 → 평가 구매 고객 중 명단에 든 비율로 대신함")
    L += ["",
          "규칙 효과(한 규칙만 다른 쌍의 포착률 차이 평균, %p):", "",
          "| 규칙 | " + " | ".join(LABEL[m] for m in METHODS) + " |", "|---|" + "---|" * len(METHODS)]
    for r in eff["rule"].unique():
        L.append(f"| {r} | " + " | ".join(f"{eff[(eff['rule']==r)&(eff['method']==m)]['mean_diff'].iloc[0]*100:+.2f}" for m in METHODS) + " |")
    return L + [""]


lines = ["# 독립 데이터 재현 분석 (D16, 탐색적, 명세: etc/external_replication_spec.md)", ""]
for name, fn in [("CDNOW", run_cdnow), ("Olist", run_olist), ("CompleteJourney", run_cj)]:
    met, eff, desc = fn()
    met.to_csv(OUT / f"{name.lower()}_metrics.csv", index=False)
    eff.to_csv(OUT / f"{name.lower()}_rule_effects.csv", index=False)
    lines += fmt_md(name, met, eff, desc)
    print("\n".join(fmt_md(name, met, eff, desc)), flush=True)
(OUT / "external_replication.md").write_text("\n".join(lines), encoding="utf-8")
