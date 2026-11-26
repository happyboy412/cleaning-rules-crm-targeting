"""탐색적 추가 분석: '취소 후 재주문'이 구매 의지 신호인가 (2026-11-26 교수님 미팅 숙제 3)

사전 고정된 주 분석(05~08)은 바꾸지 않는다. 결과는 탐색적 분석으로만 보고한다(수정 기록 D12).
실행: python code/12_cancel_reorder.py   (먼저 07 실행)
입력: output/raw.parquet, output/eval/eval_y.parquet, output/eval/targets.parquet
결과: output/cancel_reorder.md, output/cancel_reorder_customers.csv

정의 (학습기간 2009-12-01 ~ 2010-11-30, 0단계 뒤, 비상품 코드 제외)
- 취소: C 송장 행
- 재주문: 같은 고객이 같은 상품(StockCode)을 그 취소 시각 뒤 학습기간 안에 다시 구매(C가 아닌 행)
  같은 날 재주문(수량 정정에 가까움), 1~30일 안, 31일 이후로 나눠 셈
- 고객 집단(U 안): ① 취소 후 재주문 있음, ② 취소는 있으나 재주문 없음, ③ 취소 없음 (④ 취소만 있는 68명은 ②에 포함)
- 다음 해 매출 = 평가 실적 Y (2010-12-01 ~ 2011-11-30, 주 분석과 같은 정의)
- 규모 보정: 학습기간 총구매액 10분위 안에서 집단 간 Y를 비교해 분위 크기로 가중 평균
"""
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rules_config as rc  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
con = duckdb.connect()
con.execute(f"CREATE VIEW raw AS SELECT * FROM read_parquet('{(OUT / 'raw.parquet').as_posix()}')")
first_sheet = con.execute("SELECT sheet FROM raw GROUP BY sheet ORDER BY MIN(invoice_date) LIMIT 1").fetchone()[0]
con.execute(f"""CREATE TABLE t AS SELECT *, starts_with(invoice, 'C') AS c FROM raw
  WHERE NOT (sheet = '{first_sheet}' AND invoice_date >= '2010-12-01') AND {rc.COMMON_FILTER}
    AND invoice_date >= '{rc.TRAIN_START}' AND invoice_date < '{rc.TRAIN_END}'
    AND NOT {rc.non_product_sql('stock_code')}""")

# 취소 행마다 그 뒤 첫 재주문까지의 날짜 차이
ev = con.execute("""
SELECT x.line_id, x.customer_id, x.stock_code, x.invoice_date, -x.quantity * x.price AS cancel_amt,
       MIN(DATE_DIFF('day', CAST(x.invoice_date AS DATE), CAST(p.invoice_date AS DATE))) AS gap_days
FROM t x LEFT JOIN t p
  ON p.customer_id = x.customer_id AND p.stock_code = x.stock_code AND NOT p.c AND p.invoice_date > x.invoice_date
WHERE x.c
GROUP BY ALL""").df()
gd = ev["gap_days"].astype(float)
ev["reorder"] = np.select([gd.isna().values, (gd == 0).values, (gd <= 30).values],
                          ["없음", "같은 날", "1~30일"], "31일 이후")

y = pd.read_parquet(OUT / "eval" / "eval_y.parquet").set_index("customer_id")
U = y.index
gross = con.execute("SELECT customer_id, SUM(CASE WHEN NOT c THEN quantity * price ELSE 0 END) g FROM t GROUP BY 1") \
    .df().set_index("customer_id")["g"].reindex(U).fillna(0).round(6)  # 병렬 합산 오차 제거(점검 2026-11-26)
cust = pd.DataFrame(index=U)
cust["n_cancel"] = ev.groupby("customer_id").size().reindex(U).fillna(0).astype(int)
cust["n_reorder_any"] = ev[ev["reorder"] != "없음"].groupby("customer_id").size().reindex(U).fillna(0).astype(int)
cust["n_reorder_later"] = ev[ev["reorder"].isin(["1~30일", "31일 이후"])].groupby("customer_id").size().reindex(U).fillna(0).astype(int)
cust["group"] = np.select([cust["n_reorder_any"] > 0, cust["n_cancel"] > 0], ["① 취소 후 재주문", "② 취소만(재주문 없음)"],
                          "③ 취소 없음")
cust["gross_train"] = gross
cust["Y"] = y["Y"]
cust["bought_next_year"] = y["eval_purchase_days"] > 0
k = rc.K_TARGET
top_y = set(pd.DataFrame({"y": y["Y"]}).sort_values("y", ascending=False).index[:k])
cust["top10_next_year"] = cust.index.isin(top_y)
tg = pd.read_parquet(OUT / "eval" / "targets.parquet").query("population == 'U'")
base = tg[tg["scenario"].str.contains(f"S1-{rc.BASELINE['S1']}_S2-{rc.BASELINE['S2']}_S3-{rc.BASELINE['S3']}_S4-{rc.BASELINE['S4']}")]
for m, g in base.groupby("method"):
    cust[f"in_target_{m}"] = cust.index.isin(set(g["customer_id"]))
cust["dec"] = pd.qcut(cust["gross_train"].rank(method="first"), 10, labels=False) + 1
# DuckDB 병렬 합산 순서에 따른 1e-11 수준 차이를 없애려고 저장할 때 소수 6자리로 반올림(점검 2026-11-26)
cust.round(6).to_csv(OUT / "cancel_reorder_customers.csv")

# ---------------- 표 ----------------
ev_tab = ev.groupby("reorder").agg(취소행=("line_id", "size"), 고객=("customer_id", "nunique"),
                                   취소금액=("cancel_amt", "sum")).reindex(["같은 날", "1~30일", "31일 이후", "없음"])
ev_tab["취소행 비율"] = ev_tab["취소행"] / ev_tab["취소행"].sum()

grp = cust.groupby("group").agg(
    고객=("Y", "size"), 학습기간_총구매액_중앙=("gross_train", "median"), 다음해_매출_중앙=("Y", "median"),
    다음해_매출_평균=("Y", "mean"), 다음해_구매함=("bought_next_year", "mean"), 다음해_상위10퍼=("top10_next_year", "mean"),
    **{f"명단_{m}": (f"in_target_{m}", "mean") for m in ["past_sales", "purchase_days", "rfm", "bgnbd", "bgnbd_spend"]})


def adj_ratio(a, b, col="Y"):
    """총구매액 10분위 안에서 집단 a 평균 ÷ 집단 b 평균, 분위별 a 고객 수로 가중."""
    rows = []
    for d, g in cust.groupby("dec"):
        ga, gb = g[g["group"] == a], g[g["group"] == b]
        if len(ga) and len(gb) and gb[col].mean() > 0:
            rows.append((len(ga), ga[col].mean() / gb[col].mean(), ga[col].mean() - gb[col].mean()))
    w = np.array([r[0] for r in rows])
    return np.average([r[1] for r in rows], weights=w), np.average([r[2] for r in rows], weights=w), len(rows)


adj = []
for a, b in [("① 취소 후 재주문", "③ 취소 없음"), ("① 취소 후 재주문", "② 취소만(재주문 없음)"), ("② 취소만(재주문 없음)", "③ 취소 없음")]:
    r, d, n = adj_ratio(a, b)
    r2, d2, _ = adj_ratio(a, b, "bought_next_year")
    adj.append({"비교": f"{a} vs {b}", "비교한 분위 수": n, "다음해 매출 비(분위 보정)": r, "다음해 매출 차이(분위 보정)": d,
                "다음해 구매 비율 차이(%p, 분위 보정)": d2 * 100})
adj = pd.DataFrame(adj)
dec_tab = cust[cust["dec"] >= 8].groupby(["dec", "group"])["Y"].agg(["size", "median", "mean"]).reset_index()

# 재주문 고객 = 학습기간 취소 고객 중 비율, U 중 비율
n_cancel_c = int((cust["n_cancel"] > 0).sum())
n_re = int((cust["group"] == "① 취소 후 재주문").sum())
n_re_later = int((cust["n_reorder_later"] > 0).sum())


def md(df, idx=True):
    d = df.reset_index() if idx else df
    out = ["| " + " | ".join(map(str, d.columns)) + " |", "|" + "---|" * len(d.columns)]
    for r in d.itertuples(index=False):
        out.append("| " + " | ".join(f"{v:,.3f}" if isinstance(v, (float, np.floating)) else
                                     (f"{v:,}" if isinstance(v, (int, np.integer)) and not isinstance(v, bool) else str(v))
                                     for v in r) + " |")
    return out


lines = ["# 탐색적 분석: 취소 후 재주문 (학습기간, 비상품 제외, 모집단 U)", "",
         "사전 고정된 주 분석과 별개인 탐색적 분석이다(수정 기록 D12).", "",
         f"- U {len(U):,}명 중 학습기간에 취소가 있는 고객 {n_cancel_c:,}명 ({n_cancel_c / len(U) * 100:.1f}%)",
         f"- 그중 취소한 상품을 그 뒤 다시 산 고객 {n_re:,}명 (취소 고객의 {n_re / n_cancel_c * 100:.1f}%, U의 {n_re / len(U) * 100:.1f}%)",
         f"  - 같은 날 재주문을 빼고 다음 날 이후 다시 산 고객만 세면 {n_re_later:,}명",
         f"- 학습기간 취소 행 {len(ev):,}행", "", "## 취소 행별 재주문까지 걸린 기간", ""] + md(ev_tab)
lines += ["", "## 고객 집단별 다음 해 실적과 명단 포함률 (기준 시나리오, k = 434)", "",
          "비율 열은 0~1. 명단_* = 기준 시나리오에서 그 방법의 상위 10% 명단에 든 비율. 다음해_상위10퍼 = 평가기간 Y 상위 434명에 든 비율", ""] + md(grp)
lines += ["", "## 학습기간 총구매액 10분위 안에서 비교 (규모 보정)", "",
          "재주문 고객은 원래 큰 고객이 많아서, 같은 크기의 고객끼리 비교해야 '재주문 자체'의 신호를 볼 수 있다.", ""] + md(adj, idx=False)
lines += ["", "## 상위 3개 분위(8~10분위)의 집단별 다음 해 매출", ""] + md(dec_tab, idx=False)
(OUT / "cancel_reorder.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
