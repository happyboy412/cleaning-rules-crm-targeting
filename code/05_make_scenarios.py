"""24개 정제 시나리오의 학습기간 데이터 생성과 검증 (프로포절 4.1~4.2)

실행: python code/05_make_scenarios.py
입력: output/raw.parquet (01 코드가 만든 원본 캐시, 원본 행 번호 line_id 포함)
결과:
  output/scenarios/<시나리오ID>.parquet   시나리오별 정제된 학습기간 행 (원본은 건드리지 않음)
  output/scenarios/customer_days.parquet  시나리오 × 고객 × 날짜 (구매일 여부, 그날 순금액)
  output/scenarios/cancel_match_log.parquet  취소 (c) 매칭 기록 (시나리오별, 취소 행마다 단계·차감 수량)
  output/scenarios_manifest.csv            시나리오별 행 수·고객 수·금액·파일 해시
  output/scenarios_check.md                검증 결과 (행 수, 고객 수, S2·S3·S4 버그 점검, 매칭 보존식)

규칙 값과 적용 순서는 모두 code/rules_config.py에서 가져온다.
적용 순서(고정): 0단계 → 중복(S4) → 비상품(S2) → 수량 상한(S3) → 취소 처리(S1)
미래 정보 차단: 학습기간(2009-12-01 ~ 2010-11-30) 행만 쓴다. 평가기간 취소는 학습 자료에 반영하지 않는다.

취소 처리 수준
 (a) delete : C 송장 행만 지우고 원구매는 그대로
 (b) signed : C 행을 음수 금액으로 남김(고객별 부호 합산용). C 행은 구매일로 세지 않음
 (c) match  : 아래 절차로 원구매 수량에서 차감, 남은 수량이 0인 구매 행은 제외. C 행은 남기지 않음
     취소 행을 시각(같으면 line_id) 순으로 하나씩 처리
     1단계: 같은 고객·StockCode·단가, 취소 시각 이전(같은 시각 포함) 구매 중 남은 수량이 취소 수량과 같은
            가장 가까운(최근) 구매 1건에서 전량 차감
     2단계: 1단계 실패 시 같은 고객·StockCode의 이전 구매에서 최근 순으로 남은 수량을 차감(금액은 원구매 단가)
     3단계: 원구매가 없거나 원구매를 넘는 수량은 차감하지 않고 미매칭으로 표시
구매일: 정제 후 남은 C가 아닌 행 중 수량이 양수인 행이 하나라도 있는 (고객, 날짜)
"""
import hashlib
import itertools
import sys
from pathlib import Path

import duckdb
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rules_config as rc  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
SC_DIR = OUT / "scenarios"
SC_DIR.mkdir(parents=True, exist_ok=True)

DUP_COLS = ["invoice", "stock_code", "description", "quantity", "invoice_date", "price", "customer_id", "country"]
KEEP_COLS = ["line_id", "invoice", "stock_code", "description", "quantity", "orig_quantity", "invoice_date",
             "price", "customer_id", "country"]

con = duckdb.connect()
con.execute(f"CREATE VIEW raw AS SELECT * FROM read_parquet('{(OUT / 'raw.parquet').as_posix()}')")
first_sheet = con.execute("SELECT sheet FROM raw GROUP BY sheet ORDER BY MIN(invoice_date) LIMIT 1").fetchone()[0]

# 0단계 + 학습기간
con.execute(f"""CREATE TABLE train0 AS SELECT * FROM raw
    WHERE NOT (sheet = '{first_sheet}' AND invoice_date >= '2010-12-01')
      AND {rc.COMMON_FILTER}
      AND invoice_date >= '{rc.TRAIN_START}' AND invoice_date < '{rc.TRAIN_END}'""")
U = set(con.execute("SELECT DISTINCT customer_id FROM train0").df()["customer_id"])
N_train0 = con.execute("SELECT COUNT(*) FROM train0").fetchone()[0]


def stage_s4(level: str) -> str:
    if level == "keep":
        return "SELECT * FROM train0"
    part = ", ".join(DUP_COLS)
    return f"""SELECT * EXCLUDE (rn) FROM (
        SELECT *, ROW_NUMBER() OVER (PARTITION BY {part} ORDER BY line_id) AS rn FROM train0) WHERE rn = 1"""


def pre_s1(s2: str, s3: str, s4: str) -> pd.DataFrame:
    """S4 → S2 → S3까지 적용한 행 (취소 행 포함)."""
    q = f"SELECT * FROM ({stage_s4(s4)})"
    if s2 == "exclude":
        q += f" WHERE NOT {rc.non_product_sql('stock_code')}"
    qty = rc.s3_cap_sql("quantity", cap=(s3 == "cap"), value=rc.QTY_CAP)
    q = f"""SELECT line_id, invoice, stock_code, description, CAST({qty} AS BIGINT) AS quantity,
                   quantity AS orig_quantity, invoice_date, price, customer_id, country
            FROM ({q}) ORDER BY line_id"""
    df = con.execute(q).df()
    df["is_cancel"] = df["invoice"].str.startswith("C")
    return df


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


def apply_s1(df: pd.DataFrame, s1: str):
    if s1 == "delete":
        out = df[~df["is_cancel"]].copy()
        log = None
    elif s1 == "signed":
        out = df.copy()
        log = None
    else:
        buy, log = match_cancels(df)
        buy["quantity"] = buy["remaining"]
        out = buy[buy["quantity"] > 0].drop(columns=["remaining", "price_r"])
    out["amount"] = out["quantity"] * out["price"]
    out["purchase_date"] = out["invoice_date"].dt.normalize()
    return out.sort_values("line_id").reset_index(drop=True), log


def scenario_id(n, s1, s2, s3, s4):
    return f"s{n:02d}_S1-{s1}_S2-{s2}_S3-{s3}_S4-{s4}"


rows, cdays_all, logs_all, datesets, frames = [], [], [], {}, {}
combos = list(itertools.product(rc.SWITCHES["S1"], rc.SWITCHES["S2"], rc.SWITCHES["S3"], rc.SWITCHES["S4"]))
pre_cache = {}
for n, (s1, s2, s3, s4) in enumerate(combos, start=1):
    sid = scenario_id(n, s1, s2, s3, s4)
    key = (s2, s3, s4)
    if key not in pre_cache:
        pre_cache[key] = pre_s1(s2, s3, s4)
    df = pre_cache[key]
    out, log = apply_s1(df, s1)
    out = out[["line_id", "customer_id", "invoice", "stock_code", "description", "invoice_date", "purchase_date",
               "quantity", "orig_quantity", "price", "amount", "is_cancel", "country"]]
    path = SC_DIR / f"{sid}.parquet"
    out.to_parquet(path, index=False)
    digest = hashlib.sha256(pd.util.hash_pandas_object(out, index=False).values.tobytes()).hexdigest()[:16]

    buyrows = out[~out["is_cancel"] & (out["quantity"] > 0)]
    cd = out.groupby(["customer_id", "purchase_date"]).agg(net_amount=("amount", "sum")).reset_index()
    pdays = buyrows[["customer_id", "purchase_date"]].drop_duplicates()
    pdays["is_purchase_day"] = True
    cd = cd.merge(pdays, how="left", on=["customer_id", "purchase_date"])
    cd["is_purchase_day"] = cd["is_purchase_day"].fillna(False).astype(bool)
    cd.insert(0, "scenario", sid)
    cdays_all.append(cd)
    datesets[(s1, s2, s3, s4)] = set(map(tuple, pdays[["customer_id", "purchase_date"]].itertuples(index=False)))
    frames[(s1, s2, s3, s4)] = out
    if log is not None:
        log.insert(0, "scenario", sid)
        logs_all.append(log)

    cust_buy = buyrows["customer_id"].nunique()
    net_by_c = out.groupby("customer_id")["amount"].sum()
    rows.append({
        "scenario": sid, "S1": s1, "S2": s2, "S3": s3, "S4": s4,
        "baseline": (s1, s2, s3, s4) == tuple(rc.BASELINE[k] for k in ["S1", "S2", "S3", "S4"]),
        "rows_before_S1": len(df), "rows": len(out), "purchase_rows": int((~out["is_cancel"]).sum()),
        "cancel_rows": int(out["is_cancel"].sum()),
        "customers_any_row": out["customer_id"].nunique(), "customers_with_purchase_day": cust_buy,
        "U_without_purchase_day": len(U) - cust_buy, "purchase_days": len(pdays),
        "gross_sales": round(float(buyrows["amount"].sum()), 2),
        "net_sales": round(float(out["amount"].sum()), 2),
        "customers_net_negative": int((net_by_c < 0).sum()),
        "max_abs_qty": int(out["quantity"].abs().max()),
        "sha16": digest,
    })
    print(f"{sid}: {len(out):,} rows, {cust_buy:,} customers with purchase day")

man = pd.DataFrame(rows)
man.to_csv(OUT / "scenarios_manifest.csv", index=False, encoding="utf-8")
pd.concat(cdays_all).to_parquet(SC_DIR / "customer_days.parquet", index=False)
mlog = pd.concat(logs_all)
mlog.to_parquet(SC_DIR / "cancel_match_log.parquet", index=False)

# ---------------- 검증 ----------------
checks = []


def check(name, ok, detail=""):
    checks.append((name, "PASS" if ok else "FAIL", detail))


L = rc.SWITCHES
check("U 고객 수 = rules_config.N_CUSTOMERS", len(U) == rc.N_CUSTOMERS, f"|U| = {len(U):,}")
check("모든 시나리오의 고객 ⊆ U", all(set(f["customer_id"]).issubset(U) for f in frames.values()))
check("시나리오 24개 생성, 내용 해시 24개 모두 다름",
      len(man) == 24 and man["sha16"].nunique() == 24, f"고유 해시 {man['sha16'].nunique()}개")

# S4: 제거 행 수가 다른 스위치와 무관하게 같은 0단계 중복 수인지
dup_n = N_train0 - len(con.execute(stage_s4("drop")).df())
s4_diff = {(s2, s3): len(pre_cache[(s2, s3, "keep")]) - len(pre_cache[(s2, s3, "drop")]) for s2 in L["S2"] for s3 in L["S3"]}
check("S4 제거 행 수 (S2 유지 기준)이 0단계 중복 수와 같음",
      s4_diff[("include", "none")] == dup_n and s4_diff[("include", "cap")] == dup_n,
      f"0단계 학습기간 중복 추가분 {dup_n:,}행; S2 제외일 때 {s4_diff[('exclude', 'none')]:,}행")
drop_df = pre_cache[("include", "none", "drop")]
check("S4 drop 뒤 8열 완전 중복 0건", int(drop_df.duplicated(DUP_COLS).sum()) == 0)

# S2
npmask = lambda d: d["stock_code"].isin(rc.NON_PRODUCT_CODES) | d["stock_code"].str.startswith(tuple(rc.NON_PRODUCT_PREFIXES))
check("S2 exclude 시나리오에 비상품 행 0건",
      all(int(npmask(f).sum()) == 0 for k, f in frames.items() if k[1] == "exclude"))
np_rows = int(npmask(pre_cache[("include", "none", "keep")]).sum())
np_by = pre_cache[("include", "none", "keep")][npmask(pre_cache[("include", "none", "keep")])]
check("S2 제거 행 수 = 비상품 행 수 (S4 유지)",
      len(pre_cache[("include", "none", "keep")]) - len(pre_cache[("exclude", "none", "keep")]) == np_rows,
      f"비상품 {np_rows:,}행 (구매 {int((~np_by['is_cancel']).sum()):,}, 취소 {int(np_by['is_cancel'].sum()):,}), "
      f"코드: {', '.join(f'{c} {n}' for c, n in np_by['stock_code'].value_counts().items())}")

# S3
check("S3 cap 시나리오의 max|수량| ≤ 600", all(man.loc[man.S3 == "cap", "max_abs_qty"] <= rc.QTY_CAP))
ref = pre_cache[("include", "cap", "keep")]
capped = ref[ref["orig_quantity"].abs() > rc.QTY_CAP]
check("S3 상한 대상 = 구매 358행·취소 42행 (04 코드 결과와 같음)",
      int((~capped["is_cancel"]).sum()) == 358 and int(capped["is_cancel"].sum()) == 42,
      f"구매 {int((~capped['is_cancel']).sum())}, 취소 {int(capped['is_cancel'].sum())}, 고객 {capped['customer_id'].nunique()}")
check("S3 cap은 행 수를 바꾸지 않음 (S1 전)",
      all(len(pre_cache[(s2, "cap", s4)]) == len(pre_cache[(s2, "none", s4)]) for s2 in L["S2"] for s4 in L["S4"]))


def diff_customers(a, b):
    da, db = datesets[a], datesets[b]
    return len({c for c, _ in da ^ db})


# 사전 예측표(2절) 점검: 구매 날짜 집합
pred_rows = []
for s1 in L["S1"]:
    for s2 in L["S2"]:
        for s3 in L["S3"]:
            pred_rows.append(("S4 keep→drop", s1, f"S2-{s2}, S3-{s3}",
                              diff_customers((s1, s2, s3, "keep"), (s1, s2, s3, "drop"))))
        for s4 in L["S4"]:
            pred_rows.append(("S3 none→cap", s1, f"S2-{s2}, S4-{s4}",
                              diff_customers((s1, s2, "none", s4), (s1, s2, "cap", s4))))
    for s3 in L["S3"]:
        for s4 in L["S4"]:
            pred_rows.append(("S2 include→exclude", s1, f"S3-{s3}, S4-{s4}",
                              diff_customers((s1, "include", s3, s4), (s1, "exclude", s3, s4))))
pred = pd.DataFrame(pred_rows, columns=["비교", "S1", "고정한 나머지", "날짜 집합이 바뀐 고객 수"])
ab = pred[pred["S1"].isin(["delete", "signed"])]
check("예측: S1 (a)·(b)에서 S4는 구매 날짜 집합을 바꾸지 않음",
      int(ab.loc[ab["비교"] == "S4 keep→drop", "날짜 집합이 바뀐 고객 수"].sum()) == 0)
check("예측: S1 (a)·(b)에서 S3는 구매 날짜 집합을 바꾸지 않음",
      int(ab.loc[ab["비교"] == "S3 none→cap", "날짜 집합이 바뀐 고객 수"].sum()) == 0)
check("S1 (a)와 (b)의 구매 날짜 집합이 같음 (취소 행은 구매일로 세지 않음)",
      all(datesets[("delete", s2, s3, s4)] == datesets[("signed", s2, s3, s4)]
          for s2 in L["S2"] for s3 in L["S3"] for s4 in L["S4"]))

# S2가 지운 날짜 = 그날 행이 모두 비상품인 날짜 (S1 (a) 기준)
base_a = pre_cache[("include", "none", "keep")]
ba = base_a[~base_a["is_cancel"] & (base_a["quantity"] > 0)].copy()
ba["d"] = ba["invoice_date"].dt.normalize()
ba["np"] = npmask(ba)
only_np = set(map(tuple, ba.groupby(["customer_id", "d"])["np"].all().loc[lambda s: s].reset_index()[["customer_id", "d"]].itertuples(index=False)))
lost = datesets[("delete", "include", "none", "keep")] - datesets[("delete", "exclude", "none", "keep")]
check("S2가 없앤 구매일 = 그날 구매 행이 모두 비상품인 날 (S1 (a))", lost == only_np, f"{len(lost):,}일")

# S1 (b) 금액 보존
for s2, s3, s4 in [("include", "none", "keep"), ("exclude", "none", "keep")]:
    b = frames[("signed", s2, s3, s4)]
    a = frames[("delete", s2, s3, s4)]
    check(f"S1 (b) 순매출 = (a) 총매출 + 취소 금액 [S2-{s2}]",
          abs(b["amount"].sum() - (a["amount"].sum() + b.loc[b["is_cancel"], "amount"].sum())) < 1e-6)

# S1 (c) 수량 보존식
cons_ok, cons_detail = True, []
for (s1, s2, s3, s4), f in frames.items():
    if s1 != "match":
        continue
    sid = man.loc[(man.S1 == s1) & (man.S2 == s2) & (man.S3 == s3) & (man.S4 == s4), "scenario"].iloc[0]
    pre = pre_cache[(s2, s3, s4)]
    lg = mlog[mlog["scenario"] == sid]
    buy_q = int(pre.loc[~pre["is_cancel"], "quantity"].sum())
    ok1 = buy_q - int(f["quantity"].sum()) == int(lg["matched_qty"].sum())
    ok2 = int(lg["matched_qty"].sum() + lg["unmatched_qty"].sum()) == int(-pre.loc[pre["is_cancel"], "quantity"].sum())
    cons_ok &= ok1 and ok2
check("S1 (c) 보존식: 구매 수량 감소분 = 매칭 수량, 매칭 + 미매칭 = 취소 수량 (12개 시나리오)", cons_ok)
check("S1 (c) 남은 구매 수량은 모두 양수, 원래 수량 이하",
      all((f["quantity"] > 0).all() and (f["quantity"].abs() <= f["orig_quantity"].abs()).all()
          for k, f in frames.items() if k[0] == "match"))

# 상한이 걸린 구매에 부분 취소가 차감된 건수 (S3 cap × S1 (c))
cap_partial = []
for s2 in L["S2"]:
    for s4 in L["S4"]:
        sid = man.loc[(man.S1 == "match") & (man.S2 == s2) & (man.S3 == "cap") & (man.S4 == s4), "scenario"].iloc[0]
        lg = mlog[mlog["scenario"] == sid]
        touched = set(int(x) for s in lg["touched_buy_line_ids"] for x in s.split(",") if x)
        pre = pre_cache[(s2, "cap", s4)]
        capped_ids = set(pre.loc[~pre["is_cancel"] & (pre["orig_quantity"] > rc.QTY_CAP), "line_id"])
        hit = touched & capped_ids
        cust = pre.loc[pre["line_id"].isin(hit), "customer_id"].nunique()
        cap_partial.append((f"S2-{s2}, S4-{s4}", len(hit), cust))

# 매칭 단계 요약 (기준 시나리오)
bid = man.loc[man.baseline, "scenario"].iloc[0]
bl = mlog[mlog["scenario"] == bid]
stage_tab = bl.groupby("stage").agg(취소행=("stage", "size"), 취소수량=("cancel_qty", "sum"),
                                    취소금액=("cancel_amount", "sum"), 차감수량=("matched_qty", "sum"),
                                    차감금액=("matched_amount", "sum"), 미매칭수량=("unmatched_qty", "sum"),
                                    미매칭금액=("unmatched_amount", "sum")).reset_index()

# 결정성: 같은 입력으로 기준 시나리오를 한 번 더 만들어 해시 비교
re_out, _ = apply_s1(pre_s1(rc.BASELINE["S2"], rc.BASELINE["S3"], rc.BASELINE["S4"]), rc.BASELINE["S1"])
re_out = re_out[frames[tuple(rc.BASELINE[k] for k in ["S1", "S2", "S3", "S4"])].columns]
re_hash = hashlib.sha256(pd.util.hash_pandas_object(re_out, index=False).values.tobytes()).hexdigest()[:16]
check("재실행 결정성: 기준 시나리오를 다시 만들면 같은 해시", re_hash == man.loc[man.baseline, "sha16"].iloc[0])


def md_table(df, fmt=None):
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in df.itertuples(index=False):
        cells = []
        for v in r:
            if isinstance(v, float):
                cells.append(f"{v:,.2f}")
            elif isinstance(v, (int,)) and not isinstance(v, bool):
                cells.append(f"{v:,}")
            else:
                cells.append(str(v))
        out.append("| " + " | ".join(cells) + " |")
    return out


lines = ["# 24개 정제 시나리오 생성 결과와 검증 (학습기간)", "",
         f"- 입력: 0단계 뒤 학습기간 {N_train0:,}행, U = {len(U):,}명",
         f"- 적용 순서: {' → '.join(rc.APPLY_ORDER)}",
         f"- 기준 시나리오: {bid}",
         f"- 검증: {sum(c[1] == 'PASS' for c in checks)}/{len(checks)} PASS", "",
         "## 검증 항목", "", "| 항목 | 결과 | 내용 |", "|---|---|---|"]
lines += [f"| {a} | {b} | {c} |" for a, b, c in checks]
lines += ["", "## 시나리오별 규모", ""]
lines += md_table(man[["scenario", "rows", "purchase_rows", "cancel_rows", "customers_with_purchase_day",
                       "U_without_purchase_day", "purchase_days", "gross_sales", "net_sales",
                       "customers_net_negative"]])
lines += ["", "## 사전 예측표 점검: 규칙 하나만 바꿨을 때 구매 날짜 집합이 바뀐 고객 수", "",
          "예측(2절): S4·S3는 (a)·(b)에서 0명이어야 하고, (c)에서는 전량 취소로 바뀌는 드문 경우만 0이 아닐 수 있다. "
          "S2는 그날 구매가 모두 비상품인 고객만 바뀐다.", ""]
lines += md_table(pred)
lines += ["", "## 취소 (c) 매칭 단계 (기준 시나리오)", ""]
lines += md_table(stage_tab)
lines += ["", "## 수량 상한이 걸린 구매에 부분 취소가 차감된 경우 (S3 cap × S1 (c))", "",
          "| 나머지 스위치 | 해당 구매 행 | 고객 |", "|---|---|---|"]
lines += [f"| {a} | {b} | {c} |" for a, b, c in cap_partial]
lines += ["", "경계 취소(학습기간 주문이 평가기간에 취소된 경우)는 학습 자료에 반영하지 않았다. "
          "그 건수·금액은 평가 실적 Y를 계산하는 다음 단계 코드에서 따로 보고한다."]
(OUT / "scenarios_check.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines[:12 + len(checks)]))
