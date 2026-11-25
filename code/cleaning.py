"""정제 공통 함수: 취소 원주문 매칭 (프로포절 4.2 수준 c). 05(학습기간 시나리오)와 07(평가 실적 Y)이 같이 씀."""
import pandas as pd


def match_cancels(df: pd.DataFrame):
    """취소 (c). 구매 행의 남은 수량과 취소 행별 매칭 기록을 돌려준다."""
    buy = df[~df["is_cancel"]].copy()
    can = df[df["is_cancel"]].sort_values(["invoice_date", "line_id"])
    buy["remaining"] = buy["quantity"].astype("int64")
    buy["price_r"] = buy["price"].round(6)
    # (고객, 코드)별 구매 목록: 시각·line_id 순
    buy = buy.sort_values(["invoice_date", "line_id"])
    groups = {k: list(v) for k, v in buy.groupby(["customer_id", "stock_code"], sort=False).groups.items()}
    rem = buy["remaining"].to_dict()
    bdate = buy["invoice_date"].to_dict()
    bprice = buy["price_r"].to_dict()
    bprice_raw = buy["price"].to_dict()
    log = []
    bline = buy["line_id"].to_dict()
    for c in can.to_dict("records"):
        need = -int(c["quantity"])
        cand = [i for i in groups.get((c["customer_id"], c["stock_code"]), []) if bdate[i] <= c["invoice_date"]]
        cand.reverse()  # 최근 순
        stage, matched_qty, matched_amt, touched = None, 0, 0.0, []
        p = round(float(c["price"]), 6)
        hit = next((i for i in cand if rem[i] == need and bprice[i] == p), None)
        if need > 0 and hit is not None:
            rem[hit] = 0
            stage, matched_qty, matched_amt, touched = "1_exact", need, need * bprice_raw[hit], [hit]
        else:
            left = need
            for i in cand:
                if left == 0:
                    break
                take = min(rem[i], left)
                if take > 0:
                    rem[i] -= take
                    left -= take
                    matched_qty += take
                    matched_amt += take * bprice_raw[i]
                    touched.append(i)
            stage = "2_deduct" if matched_qty > 0 else "3_unmatched"
        log.append({"cancel_line_id": int(c["line_id"]), "customer_id": int(c["customer_id"]),
                    "stock_code": c["stock_code"], "cancel_qty": need,
                    "cancel_amount": need * float(c["price"]), "stage": stage,
                    "matched_qty": matched_qty, "matched_amount": matched_amt,
                    "unmatched_qty": need - matched_qty,
                    "unmatched_amount": (need - matched_qty) * float(c["price"]),
                    "touched_buy_line_ids": ",".join(str(int(bline[i])) for i in touched)})
    buy["remaining"] = pd.Series(rem)
    return buy, pd.DataFrame(log)
