"""
03. S3 교체안(극단 수량) 기준 후보 비교
대상: Customer ID 있음, 학습 기간, 취소 아닌 양수 수량 행 (시트 겹침 제거 후)
후보 A: 전체 행 수량 상위 0.1% 초과
후보 B: 상품별 기준 - 같은 StockCode의 중앙 수량 x 10 초과 이면서 수량 >= 100
후보 C: 수량 10,000 이상 (절대 기준)
결과: output/s3_extreme_qty_candidates.md
"""
from pathlib import Path
import duckdb
ROOT = Path(__file__).resolve().parent.parent
con = duckdb.connect()
con.execute(f"CREATE VIEW raw AS SELECT * FROM read_parquet('{(ROOT/'output'/'raw.parquet').as_posix()}')")
key = "invoice, stock_code, description, quantity, invoice_date, price, customer_id, country"
con.execute(f"""
CREATE TABLE numbered AS SELECT *, ROW_NUMBER() OVER (PARTITION BY sheet, {key} ORDER BY line_id) k FROM raw""")
sheets = [r[0] for r in con.execute("SELECT DISTINCT sheet FROM raw ORDER BY 1").fetchall()]
con.execute(f"""
CREATE TABLE t AS SELECT r.* FROM raw r WHERE line_id NOT IN (
  SELECT a.line_id FROM numbered a JOIN numbered b ON a.sheet='{sheets[0]}' AND b.sheet='{sheets[1]}' AND a.k=b.k
  AND a.invoice=b.invoice AND a.stock_code=b.stock_code AND a.quantity=b.quantity AND a.invoice_date=b.invoice_date
  AND a.price=b.price AND a.customer_id IS NOT DISTINCT FROM b.customer_id)""")
con.execute("""
CREATE TABLE base AS
SELECT t.*, quantity*price AS amount,
       MEDIAN(quantity) OVER (PARTITION BY stock_code) AS med_q
FROM t WHERE customer_id IS NOT NULL AND invoice_date < TIMESTAMP '2010-12-01'
  AND NOT starts_with(invoice,'C') AND quantity > 0 AND regexp_matches(stock_code,'^[0-9]')""")
p999 = con.execute("SELECT quantile_cont(quantity,0.999) FROM base").fetchone()[0]
# 취소된 극단 주문인지: 같은 고객·코드·수량의 취소가 이후에 있는지
con.execute("""
CREATE TABLE cancels AS SELECT customer_id, stock_code, -quantity AS q, invoice_date AS cd
FROM t WHERE starts_with(invoice,'C') AND customer_id IS NOT NULL""")
rules = {f"A: 상위 0.1% 초과 (> {p999:.0f})": f"quantity > {p999}",
         "B: 상품 중앙값 x10 초과 & >= 100": "quantity > 10*med_q AND quantity >= 100",
         "C: 10,000 이상": "quantity >= 10000"}
tot = con.execute("SELECT SUM(amount), COUNT(*) FROM base").fetchone()
lines = ["# S3 교체안: 극단 수량 기준 후보", "",
         f"대상 행: {tot[1]:,} (ID 있음, 학습 기간, 취소 아닌 양수 상품 행), 순금액 {tot[0]:,.0f}", "",
         "| 후보 | 해당 행 | 해당 고객 | 금액 비중 | 이후 같은 수량으로 취소된 행 |", "|---|---|---|---|---|"]
for name, cond in rules.items():
    r = con.execute(f"""
      SELECT COUNT(*), COUNT(DISTINCT customer_id), SUM(amount),
             SUM(CASE WHEN EXISTS (SELECT 1 FROM cancels c WHERE c.customer_id=b.customer_id AND c.stock_code=b.stock_code
                                    AND c.q=b.quantity AND c.cd>=b.invoice_date) THEN 1 ELSE 0 END)
      FROM base b WHERE {cond}""").fetchone()
    lines.append(f"| {name} | {r[0]:,} | {r[1]:,} | {100*(r[2] or 0)/tot[0]:.2f}% | {r[3]:,} |")
(ROOT/"output"/"s3_extreme_qty_candidates.md").write_text("\n".join(lines)+"\n", encoding="utf-8")
print("\n".join(lines))
