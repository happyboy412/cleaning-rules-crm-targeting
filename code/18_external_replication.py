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


def evaluate(name, scen, U, Y, ref, t_weeks, baseline, levels):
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
            vals = sorted(set(k_[i] for k_ in g.index))
            for a, b in itertools.combinations(vals, 2):
                d = [g[k2] - g[k1] for k1 in g.index if k1[i] == a
                     for k2 in [tuple(b if j == i else v for j, v in enumerate(k1))]]
                eff.append({"dataset": name, "method": m, "rule": f"{s} {a}→{b}", "pairs": len(d),
                            "mean_diff": float(np.mean(d)), "min_diff": float(np.min(d)), "max_diff": float(np.max(d))})
    desc = {"N": len(U), "k": k, "Y_total": float(Y.sum()), "Y_positive_share": float((Y > 0).mean()),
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
    met, eff, desc = evaluate("CDNOW", scen, U, Y, "1997-09-30", 39.0, ("none", "keep"), ("S3", "S4"))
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
                              ("delivered", "exclude", "none", "keep"), ("S1", "S2", "S3", "S4"))
    # 참고: customer_id(주문마다 새 값)를 고객으로 쓰면 학습·평가 둘 다 있는 고객 수
    naive = len(set(otr["customer_id"]) & set(oev["customer_id"]))
    st = otr["order_status"].value_counts()
    desc.update({"orders_train": len(otr), "train_status": st.to_dict(), "dup_orders": len(dup_orders),
                 "qty_cap": cap, "lines_over_cap": int((line_q > cap).sum()),
                 "train_customers_with_eval_purchase": int((Y.reindex(U).fillna(0) > 0).sum()),
                 "naive_customer_id_overlap": naive, "eval_weeks": round(t_weeks, 2)})
    return met, eff, desc


def fmt_md(name, met, eff, desc):
    L = [f"## {name}", "", "자료 요약: " + ", ".join(f"{k} = {v}" for k, v in desc.items()), ""]
    b = met[met["baseline"]].set_index("method")
    L += ["| 방법 | 기준 포착률(%) | 시나리오 범위(%) | 범위 폭(%p) | 최소 Jaccard | 최대 교체(명) | 기준 적중률(%) |", "|---|---|---|---|---|---|---|"]
    for m in METHODS:
        x = met[met["method"] == m]
        L.append(f"| {LABEL[m]} | {b.loc[m, 'capture']*100:.2f} | {x['capture'].min()*100:.2f} ~ {x['capture'].max()*100:.2f} | "
                 f"{(x['capture'].max()-x['capture'].min())*100:.2f} | {x['jaccard_vs_baseline'].min():.3f} | "
                 f"{x['swapped_vs_baseline'].max()} / {desc['k']} | {b.loc[m, 'precision_at_10']*100:.2f} |")
    gap = (b["capture"].max() - b["capture"].min()) * 100
    rng = met.groupby("method")["capture"].agg(lambda v: v.max() - v.min()).max() * 100
    L += ["", f"- 기준 시나리오 방법 간 차이 {gap:.2f}%p, 정제 범위 최대 {rng:.2f}%p (비율 {rng/gap*100:.0f}%)", "",
          "규칙 효과(한 규칙만 다른 쌍의 포착률 차이 평균, %p):", "",
          "| 규칙 | " + " | ".join(LABEL[m] for m in METHODS) + " |", "|---|" + "---|" * len(METHODS)]
    for r in eff["rule"].unique():
        L.append(f"| {r} | " + " | ".join(f"{eff[(eff['rule']==r)&(eff['method']==m)]['mean_diff'].iloc[0]*100:+.2f}" for m in METHODS) + " |")
    return L + [""]


lines = ["# 독립 데이터 재현 분석 (D16, 탐색적, 명세: etc/external_replication_spec.md)", ""]
for name, fn in [("CDNOW", run_cdnow), ("Olist", run_olist)]:
    met, eff, desc = fn()
    met.to_csv(OUT / f"{name.lower()}_metrics.csv", index=False)
    eff.to_csv(OUT / f"{name.lower()}_rule_effects.csv", index=False)
    lines += fmt_md(name, met, eff, desc)
    print("\n".join(fmt_md(name, met, eff, desc)), flush=True)
(OUT / "external_replication.md").write_text("\n".join(lines), encoding="utf-8")
