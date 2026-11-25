"""분석 대상 고객 집합 U, 고객 수 N, 타깃 인원 k 계산 (프로포절 4.1 0단계 고정 전처리 기준)

실행: python code/04_population_nk.py
입력: output/raw.parquet (01_profile_online_retail.py가 만든 캐시)
결과: output/population_nk.md

0단계 고정 전처리 (모든 시나리오 공통)
 ① 첫 시트의 2010-12-01 이후 행 제거 (두 번째 시트와 겹치는 구간, 01 코드 P1에서 같은 행임을 확인)
 ② Customer ID 결측 행 제외
 ③ C로 시작하지 않는 음수 수량 행, A로 시작하는 회계 조정 송장 제외
 ④ Price <= 0 행 제외
U = 0단계 뒤 학습기간(2009-12-01 ~ 2010-11-30)에 거래 기록(취소 포함)이 있는 Customer ID
k = ceil(0.1 N)
"""
import math
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
con = duckdb.connect()
con.execute(f"CREATE VIEW raw AS SELECT * FROM read_parquet('{(OUT / 'raw.parquet').as_posix()}')")
first_sheet = con.execute("SELECT sheet FROM raw GROUP BY sheet ORDER BY MIN(invoice_date) LIMIT 1").fetchone()[0]
TRAIN_START, TRAIN_END = "2009-12-01", "2010-12-01"
EVAL_END = "2011-12-01"  # 평가: 2010-12-01 ~ 2011-11-30

steps = []
con.execute(f"CREATE TABLE s0 AS SELECT * FROM raw WHERE NOT (sheet = '{first_sheet}' AND invoice_date >= '2010-12-01')")
steps.append(("① 시트 겹침 제거 후", con.execute("SELECT COUNT(*) FROM s0").fetchone()[0]))
con.execute("CREATE TABLE s1 AS SELECT * FROM s0 WHERE customer_id IS NOT NULL")
steps.append(("② ID 결측 제외 후", con.execute("SELECT COUNT(*) FROM s1").fetchone()[0]))
con.execute("""CREATE TABLE s2 AS SELECT * FROM s1
               WHERE NOT ((NOT starts_with(invoice, 'C') AND quantity < 0) OR starts_with(invoice, 'A'))""")
steps.append(("③ 조정 기록 제외 후", con.execute("SELECT COUNT(*) FROM s2").fetchone()[0]))
con.execute("CREATE TABLE s3 AS SELECT * FROM s2 WHERE price > 0")
steps.append(("④ Price ≤ 0 제외 후", con.execute("SELECT COUNT(*) FROM s3").fetchone()[0]))
le0_amt = con.execute("SELECT SUM(ABS(quantity * price)), COUNT(*) FROM s2 WHERE price <= 0").fetchone()

train = f"invoice_date >= '{TRAIN_START}' AND invoice_date < '{TRAIN_END}'"
N = con.execute(f"SELECT COUNT(DISTINCT customer_id) FROM s3 WHERE {train}").fetchone()[0]
n_buy = con.execute(f"""SELECT COUNT(DISTINCT customer_id) FROM s3
                        WHERE {train} AND NOT starts_with(invoice, 'C')""").fetchone()[0]
k = math.ceil(0.1 * N)
train_rows = con.execute(f"SELECT COUNT(*) FROM s3 WHERE {train}").fetchone()[0]

# 수량 상한(600) 대상: 학습기간, 구매·취소 모두 |수량| 기준
cap = con.execute(f"""SELECT
    SUM(CASE WHEN NOT starts_with(invoice,'C') THEN 1 ELSE 0 END),
    SUM(CASE WHEN starts_with(invoice,'C') THEN 1 ELSE 0 END),
    COUNT(DISTINCT customer_id),
    SUM(CASE WHEN NOT starts_with(invoice,'C') THEN (quantity - 600) * price ELSE 0 END)
  FROM s3 WHERE {train} AND ABS(quantity) > 600""").fetchone()
gross = con.execute(f"SELECT SUM(quantity*price) FROM s3 WHERE {train} AND NOT starts_with(invoice,'C')").fetchone()[0]
pos_q = con.execute(f"""SELECT quantile_cont(quantity, [0.99, 0.999]), AVG(CASE WHEN quantity <= 600 THEN 1.0 ELSE 0 END)
                        FROM s3 WHERE {train} AND NOT starts_with(invoice,'C')""").fetchone()

lines = ["# 분석 대상 고객 U, N, k (0단계 고정 전처리 기준)", "",
         "| 단계 | 남은 행 (전체 기간) |", "|---|---|"]
lines += [f"| {a} | {b:,} |" for a, b in steps]
lines += ["", f"- Price ≤ 0으로 제외된 행: {le0_amt[1]:,}행, |수량×가격| 합 {le0_amt[0] or 0:,.2f}",
          f"- 학습기간 행 (0단계 뒤): {train_rows:,}",
          f"- **N = {N:,}명** (학습기간 거래 기록이 있는 고객, 취소만 있는 고객 포함)",
          f"  - 이 중 구매 기록이 있는 고객: {n_buy:,}명 (나머지 {N - n_buy:,}명은 취소만 있어 모든 방법에서 최하위)",
          f"- **k = ⌈0.1N⌉ = {k:,}명**", "",
          "## 수량 상한(600) 대상, 학습기간",
          f"- 구매 줄 {cap[0]:,}행, 취소 줄 {cap[1]:,}행, 고객 {cap[2]:,}명",
          f"- 상한으로 줄어드는 구매 금액: {cap[3]:,.2f} (학습기간 총상품매출 {gross:,.2f}의 {cap[3] / gross * 100:.2f}%)",
          f"- 구매 줄 수량 분포: p99 = {pos_q[0][0]:.0f}, p99.9 = {pos_q[0][1]:.0f}, 600 이하 비율 = {pos_q[1] * 100:.2f}%"]
# LLM 실험(4.6)에 줄 자료: 0단계 전 학습기간 원자료(시트 1, 2010-12-01 전). 프롬프트의 행 수 [N]과 관찰 가능한 결함
llm = con.execute(f"""SELECT COUNT(*),
    SUM(CASE WHEN customer_id IS NULL THEN 1 ELSE 0 END),
    SUM(CASE WHEN description IS NULL THEN 1 ELSE 0 END),
    SUM(CASE WHEN invoice_date IS NULL OR quantity IS NULL OR price IS NULL THEN 1 ELSE 0 END),
    SUM(CASE WHEN starts_with(invoice,'A') THEN 1 ELSE 0 END),
    SUM(CASE WHEN price <= 0 THEN 1 ELSE 0 END),
    SUM(CASE WHEN starts_with(invoice,'C') THEN 1 ELSE 0 END)
  FROM raw WHERE sheet = '{first_sheet}' AND invoice_date < '{TRAIN_END}'""").fetchone()
lines += ["", "## LLM 실험에 줄 자료 (0단계 전 학습기간 원자료)",
          f"- 행 수 [N] = {llm[0]:,} (프롬프트에는 'roughly 500,000 rows')",
          f"- ID 결측 {llm[1]:,}, 상품 설명 결측 {llm[2]:,}, 날짜·수량·단가 결측 {llm[3]:,}, A 송장 {llm[4]:,}, Price ≤ 0 {llm[5]:,}, C 송장 {llm[6]:,}",
          "- 시트 겹침은 학습기간 밖(2010-12-01~09)이라 이 자료에서는 관찰할 수 없음"]
# 상한(600)이 걸린 구매 뒤에 같은 고객·상품의 부분 취소가 있는 쌍 (상한 → 취소 순서에서 차감량이 달라질 수 있는 경우의 상한)
pc = con.execute(f"""SELECT COUNT(*), COUNT(DISTINCT p.customer_id) FROM s3 p JOIN s3 c
    ON c.customer_id = p.customer_id AND c.stock_code = p.stock_code
   AND starts_with(c.invoice, 'C') AND c.invoice_date >= p.invoice_date AND c.invoice_date < '{TRAIN_END}'
  WHERE p.invoice_date >= '{TRAIN_START}' AND p.invoice_date < '{TRAIN_END}'
    AND NOT starts_with(p.invoice, 'C') AND p.quantity > 600 AND -c.quantity < p.quantity""").fetchone()
lines += ["", "## 수량 상한과 부분 취소", f"- 상한이 걸린 구매 뒤 부분 취소 후보 쌍: {pc[0]:,}쌍, 고객 {pc[1]:,}명 (매칭 전 후보 기준이라 실제 영향 건수의 상한)"]
(OUT / "population_nk.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
