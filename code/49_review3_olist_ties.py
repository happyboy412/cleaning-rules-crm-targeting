"""외부 심사 3차 추가 분석 4: Olist 동점 해시 seed 민감도와 영향 고객 자료 무결성 (결과 산출 뒤 추가한 탐색적 분석, D46, 원고 미반영)
정의: etc/review3_analyses_definitions.md 4절 (커밋 9671194, 적용 전 고정).
seed 20261125(본 분석) + 20261201~20261220: 같은 seed를 모든 시나리오에 적용해 120개 명단을 다시 선정 → 외부 코드(code/external) 실행.
실행: python code/49_review3_olist_ties.py   (먼저 17로 Olist 자료, 45 실행)
결과: output/reviewer_checks/review3/olist_seeds.csv, olist_integrity.csv, report_49.md (seed별 입력은 임시 폴더, 저장 안 함)
"""
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_extra as ax  # noqa: E402
import review3_common as r3  # noqa: E402
from targeting import METHODS, select  # noqa: E402

EXT = Path(__file__).resolve().parent / "external" / "targeting_audit.py"
D = r3.load_olist()
U, Y, k = D["U"], D["Y"], D["k"]
BASE = ("delivered", "exclude", "none", "keep")
train = D["feats"][BASE]["M"].clip(lower=0).fillna(0)
cust = pd.DataFrame({"customer_id": U.astype(str), "train_revenue": train.reindex(U).map("{:.2f}".format).values,
                     "next_revenue": Y.map("{:.2f}".format).values})
rows = []
for seed in [20261125] + list(range(20261201, 20261221)):
    H = r3.hash_with_seed(U, seed)
    SC, _ = r3.all_scores(D, H)
    lst = [{"method": m, **dict(zip(r3.RULES, key)), "customer_id": str(x)}
           for key, sc in SC.items() for m in METHODS for x in select(sc, H, m, U, k)]
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        cust.to_csv(td / "c.csv", index=False)
        pd.DataFrame(lst).to_csv(td / "l.csv", index=False)
        subprocess.run([sys.executable, "-I", str(EXT), "--customers", str(td / "c.csv"), "--lists", str(td / "l.csv"),
                        "--out", str(td / "run")], check=True, capture_output=True)
        p = pd.read_csv(td / "run" / "pairs.csv", encoding="utf-8-sig")
        s, ev = ax.decomposition(p, cust, pd.DataFrame(lst))
    rec = {(r["scope"], r["budget_pct"]): r for r in ax.recalls(p)}
    rows.append(dict(seed=seed, events=s["events_gt_1pp"], event_transitions=int(ev.transition_id.nunique()),
                     peak_customers=s["events_distinct_peak_customers"], top_peak=s["top2_peak_customers"],
                     events_methods=";".join(sorted(set(ev.method + ":" + ev.changed_rule))),
                     recall20_all_max_train=rec[("all", 20)]["recall_max_train_pp"], recall20_all_replacements=rec[("all", 20)]["recall_replacements"],
                     recall20_unique_max_train=rec[("unique", 20)]["recall_max_train_pp"],
                     in_list_95535=int((pd.DataFrame(lst).customer_id == "95535").sum())))
    print(seed, rows[-1]["events"], rows[-1]["top_peak"], flush=True)
S = pd.DataFrame(rows)
r3.R3.mkdir(parents=True, exist_ok=True)
S.to_csv(r3.R3 / "olist_seeds.csv", index=False)

# 동점 블록(본 seed): 95535의 점수와 같은 점수를 가진 고객 수, 선정 경계 점수의 동점 블록
SC0, _ = r3.all_scores(D)
tie = []
for key in [("all", "exclude", "none", "keep"), BASE]:
    sc = SC0[key]["bgnbd_spend"]
    rk = r3.order(SC0[key], D["H"], "bgnbd_spend", U)
    cut = sc.loc[rk.index[k - 1]]
    tie.append(dict(scenario="/".join(key), score_95535=sc.loc[95535], same_score_as_95535=int((sc == sc.loc[95535]).sum()),
                    boundary_score=cut, boundary_tie_block=int((sc == cut).sum()), rank_95535=int(rk.loc[95535])))
TIE = pd.DataFrame(tie)

# 자료 무결성: 95535의 주문
IN = D["raw"].NS["IN"] / "olist"
o = pd.read_csv(IN / "olist_orders_dataset.csv", parse_dates=["order_purchase_timestamp"])
cu = pd.read_csv(IN / "olist_customers_dataset.csv")
it = pd.read_csv(IN / "olist_order_items_dataset.csv")
o = o.merge(cu[["customer_id", "customer_unique_id"]], on="customer_id", how="left")
uid = sorted(o["customer_unique_id"].unique())[95535 - 1]
oo = o[o.customer_unique_id == uid].sort_values("order_purchase_timestamp")
ii = it[it.order_id.isin(oo.order_id)]
per = ii.groupby("order_id").agg(items=("order_item_id", "size"), products=("product_id", "nunique"), sellers=("seller_id", "nunique"),
                                 price=("price", "sum")).reset_index()
INT = oo[["order_id", "order_purchase_timestamp", "order_status"]].merge(per, on="order_id", how="left")
INT["period"] = np.where(INT.order_purchase_timestamp < "2018-01-01", "train", np.where(INT.order_purchase_timestamp < "2018-09-01", "eval", "after"))
INT = INT.assign(order_id=[f"order{i + 1}" for i in range(len(INT))])
INT.to_csv(r3.R3 / "olist_integrity.csv", index=False)
L = ["# Olist 동점 seed 민감도와 영향 고객 자료 무결성 (결과 산출 뒤 추가, 탐색적)", "",
     "- 정의: etc/review3_analyses_definitions.md 4절 (커밋 9671194). seed 20261125 = 본 분석.", "",
     f"- seed 21개 중 큰 변화 쌍이 있는 seed {int((S.events > 0).sum())}개, 모든 큰 변화의 peak가 95535 하나인 seed {int((S.top_peak == '95535').sum())}개, "
     f"큰 변화 쌍 수 범위 {S.events.min()}~{S.events.max()}, 최대 학습 매출 recall(전체, 20%) 범위 {S.recall20_all_max_train.min():.2f}~{S.recall20_all_max_train.max():.2f}", ""]
L += r3.md(S) + ["", "## 동점 블록 (본 seed, BG/NBD×지출)", ""] + r3.md(TIE, 4) + ["", "## 95535의 주문 (customer_unique_id 하나, 주문 ID는 순번으로 대체)", "",
     f"- 이 customer_unique_id에 묶인 customer_id 수: {oo.customer_id.nunique()}개, 주문 {len(oo)}건", ""] + r3.md(INT) + [""]
(r3.R3 / "report_49.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L))
