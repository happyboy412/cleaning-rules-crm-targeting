"""사전 고정(prereg-v1) 뒤 리뷰 대응 수치 (etc/deviation_log.md의 근거)

실행: python code/06_review_checks.py
입력: output/raw.parquet
결과: output/review_checks.md
- 600의 위치(학습기간 구매 행 수량 분포), 144로 바꿨을 때 건드리는 행·고객 수
- 상한에 걸리는 고객 수로 본 Jaccard 하한
- LLM L2 표본 크기별로 드문 결함이 1행 이상 들어갈 확률 (0단계 전 학습기간 원자료 기준)
- RFM F(구매일 수) 분포: 동점 규모
"""
import math
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
con = duckdb.connect()
con.execute(f"CREATE VIEW raw AS SELECT * FROM read_parquet('{(OUT / 'raw.parquet').as_posix()}')")
first = con.execute("SELECT sheet FROM raw GROUP BY sheet ORDER BY MIN(invoice_date) LIMIT 1").fetchone()[0]
con.execute(f"CREATE TABLE tr_raw AS SELECT * FROM raw WHERE sheet = '{first}' AND invoice_date < '2010-12-01'")
con.execute("""CREATE TABLE tr AS SELECT * FROM tr_raw WHERE customer_id IS NOT NULL AND price > 0
               AND NOT starts_with(invoice, 'A') AND NOT (NOT starts_with(invoice, 'C') AND quantity < 0)""")
L = ["# 리뷰 대응 수치 (사전 고정 뒤)", ""]

# 1) 600과 144의 위치
buy = "NOT starts_with(invoice, 'C')"
n_buy, gt600, gt144 = con.execute(f"""SELECT COUNT(*), SUM(CASE WHEN quantity > 600 THEN 1 ELSE 0 END),
    SUM(CASE WHEN quantity > 144 THEN 1 ELSE 0 END) FROM tr WHERE {buy}""").fetchone()
p999, p99 = con.execute(f"SELECT quantile_disc(quantity, 0.999), quantile_disc(quantity, 0.99) FROM tr WHERE {buy}").fetchone()
cust = {c: con.execute(f"SELECT COUNT(DISTINCT customer_id) FROM tr WHERE ABS(quantity) > {c}").fetchone()[0] for c in (600, 144)}
L += ["## 수량 상한 기준값의 위치 (0단계 뒤 학습기간 구매 행)",
      f"- 구매 행 {n_buy:,}행 중 600 초과 {gt600:,}행 = 상위 {gt600 / n_buy * 100:.3f}% (600 이하 {100 - gt600 / n_buy * 100:.3f}%). 분위수 p99.9 = {p999}",
      f"- 144 초과 {gt144:,}행 = 상위 {gt144 / n_buy * 100:.2f}%. 분위수 p99 = {p99}",
      f"- 상한에 걸리는 고객(구매·취소 행 기준): 600 → {cust[600]:,}명, 144 → {cust[144]:,}명", ""]

# 2) Jaccard 하한 (명단 크기 k가 같고, 상한으로 점수가 바뀌는 고객이 m명이면 교체는 최대 m명)
k = 434
m = cust[600]
L += ["## 수량 상한의 명단 변화 하한 (금액 기반 방법)",
      f"- k = {k}, 점수가 바뀔 수 있는 고객 m = {m} → Jaccard ≥ (k − m)/(k + m) = {(k - m) / (k + m):.3f}",
      f"- 144 기준: m = {cust[144]} → Jaccard ≥ {max(0, k - cust[144]) / (k + min(k, cust[144])):.3f}",
      "- 과거 매출·BG/NBD×지출에 적용. RFM은 분위 경계가 움직여 다른 고객의 M 점수도 바뀔 수 있으므로 근사", ""]

# 3) L2 표본에 드문 결함이 1행 이상 들어갈 확률 (원자료 기준, 단순 무작위 추출 근사)
N = con.execute("SELECT COUNT(*) FROM tr_raw").fetchone()[0]
defects = {
    "수량 600 초과 (구매)": "NOT starts_with(invoice,'C') AND quantity > 600",
    "회계 조정 A 송장": "starts_with(invoice,'A')",
    "Price ≤ 0": "price <= 0",
    "C가 아닌 음수 수량": "NOT starts_with(invoice,'C') AND quantity < 0",
    "취소 C 송장": "starts_with(invoice,'C')",
    "ID 결측": "customer_id IS NULL",
}
L += [f"## L2 표본 크기별 포함 확률 (0단계 전 학습기간 원자료 {N:,}행)", "",
      "| 결함 | 행 수 | 비율 | 200행 | 1,000행 | 2,000행 |", "|---|---|---|---|---|---|"]
for name, cond in defects.items():
    c = con.execute(f"SELECT COUNT(*) FROM tr_raw WHERE {cond}").fetchone()[0]
    p = c / N
    pr = [1 - (1 - p) ** n for n in (200, 1000, 2000)]
    L.append(f"| {name} | {c:,} | {p * 100:.3f}% | {pr[0] * 100:.0f}% | {pr[1] * 100:.0f}% | {pr[2] * 100:.0f}% |")
L.append("")

# 4) RFM F 동점 (기준 시나리오 근사: 0단계 뒤, C 아닌 양수 수량 행의 고객별 구매일 수)
f = con.execute(f"""WITH d AS (SELECT customer_id, COUNT(DISTINCT CAST(invoice_date AS DATE)) AS f
                     FROM tr WHERE {buy} AND quantity > 0 GROUP BY customer_id)
                    SELECT COUNT(*), SUM(CASE WHEN f = 1 THEN 1 ELSE 0 END), SUM(CASE WHEN f = 2 THEN 1 ELSE 0 END),
                           quantile_disc(f, [0.2, 0.4, 0.6, 0.8]) FROM d""").fetchone()
L += ["## RFM F(구매일 수) 동점 규모 (구매가 있는 고객, 취소 차감 전 근사)",
      f"- 고객 {f[0]:,}명 중 구매일 1일 {f[1]:,}명({f[1] / f[0] * 100:.1f}%), 2일 {f[2]:,}명({f[2] / f[0] * 100:.1f}%)",
      f"- 20·40·60·80% 분위수 = {f[3]} → 값 기준 5분위는 경계가 겹침"]
(OUT / "review_checks.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L))
