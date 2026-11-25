"""AI 실험(RQ4) L2·L3 프롬프트 만들기 (프로포절 4.6, PROTOCOL.md, 수정 기록 D2)

실행: python code/11_make_llm_prompts.py
입력: output/raw.parquet
결과: etc/ai_experiment/L2_sample.csv, L2_prompt.txt, L3_prompt.txt, L2_sample_defects.md (AI에게 주지 않음)

- 제공 자료: 0단계 전처리 전 학습기간 원자료 = 첫 시트의 2010-12-01 이전 행 502,938행 (04 코드와 같은 정의)
- L2 표본: 그 자료에서 고정 seed(rc.TIE_SEED)로 rc.L2_SAMPLE_ROWS(1,000)행 무작위 비복원 추출, 원본 행 순서로 정렬
- 열 이름은 L1과 같은 중립 이름(doc_id, item_code, ...)으로 바꾸고 데이터셋 이름·출처는 넣지 않음
- L2 = L1 문장 + 표본. L3 = L2 + 학습기간 자료 전체의 기술 통계 프로파일(해석 없이 숫자만) + 상세 분석 목적
- 프롬프트에 프로포절, 가설, 결함 목록, 연구자의 정제 규칙은 넣지 않음
"""
import sys
from pathlib import Path

import duckdb
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rules_config as rc  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
AI = ROOT / "etc" / "ai_experiment"
con = duckdb.connect()
con.execute(f"CREATE VIEW raw AS SELECT * FROM read_parquet('{(ROOT / 'output' / 'raw.parquet').as_posix()}')")
first_sheet = con.execute("SELECT sheet FROM raw GROUP BY sheet ORDER BY MIN(invoice_date) LIMIT 1").fetchone()[0]
src = con.execute(f"""SELECT * FROM raw WHERE sheet = '{first_sheet}' AND invoice_date < '{rc.TRAIN_END}'
                      ORDER BY line_id""").df()
assert len(src) == 502_938, len(src)

RENAME = {"invoice": "doc_id", "stock_code": "item_code", "description": "item_text", "quantity": "qty",
          "invoice_date": "ts", "price": "unit_price", "customer_id": "client_id", "country": "region"}
COLS = list(RENAME.values())


def generic(df):
    g = df.rename(columns=RENAME)[COLS].copy()
    g["client_id"] = g["client_id"].astype("Int64")
    g["ts"] = g["ts"].dt.strftime("%Y-%m-%d %H:%M")
    return g


s = src.sample(n=rc.L2_SAMPLE_ROWS, random_state=rc.TIE_SEED).sort_values("line_id")
gs = generic(s)
csv = gs.to_csv(index=False, lineterminator="\n")
(AI / "L2_sample.csv").write_text(csv, encoding="utf-8")

# ---------------- 프롬프트 문장 (L1_prompt.txt와 같은 문장을 최대한 유지) ----------------
L1 = (AI / "L1_prompt.txt").read_text(encoding="utf-8")
intro_l1 = "You will not see the data, only the column descriptions below."
assert intro_l1 in L1
cols_block = L1[L1.index("Columns:"):L1.index("Task:")].rstrip()
task = L1[L1.index("Task:"):].strip()
head = L1[:L1.index(intro_l1)].strip()

l2_intro = (f"Below are the column descriptions and a random sample of {rc.L2_SAMPLE_ROWS:,} rows from the log "
            "(CSV; an empty field means the value is missing).")
L2 = f"{head} {l2_intro}\n\n{cols_block}\n\nSample ({rc.L2_SAMPLE_ROWS:,} rows, CSV):\n{csv}\n{task}\n"

# ---------------- L3: 전체 학습기간 자료의 기술 통계 프로파일 ----------------
con.register("src", src)
p = con.execute("""SELECT COUNT(*), MIN(invoice_date), MAX(invoice_date), COUNT(DISTINCT invoice),
    COUNT(DISTINCT stock_code), COUNT(DISTINCT customer_id), COUNT(DISTINCT country),
    SUM(CASE WHEN customer_id IS NULL THEN 1 ELSE 0 END), SUM(CASE WHEN description IS NULL THEN 1 ELSE 0 END),
    SUM(CASE WHEN quantity < 0 THEN 1 ELSE 0 END), SUM(CASE WHEN quantity = 0 THEN 1 ELSE 0 END),
    SUM(CASE WHEN price < 0 THEN 1 ELSE 0 END), SUM(CASE WHEN price = 0 THEN 1 ELSE 0 END),
    MIN(quantity), MAX(quantity), MIN(price), MAX(price)
  FROM src""").fetchone()
qq = con.execute("SELECT quantile_cont(quantity, [0.001, 0.01, 0.5, 0.99, 0.999]) FROM src").fetchone()[0]
pq = con.execute("SELECT quantile_cont(price, [0.01, 0.5, 0.99]) FROM src").fetchone()[0]
prefix = con.execute("""SELECT CASE WHEN regexp_matches(invoice, '^[0-9]+$') THEN 'digits only'
                          ELSE 'starts with ''' || left(invoice, 1) || '''' END AS k, COUNT(*) n
                        FROM src GROUP BY 1 ORDER BY n DESC""").fetchall()
nd = con.execute("""SELECT stock_code, COUNT(*) n, any_value(description) FROM src
                    WHERE NOT regexp_matches(stock_code, '^[0-9]') GROUP BY 1 ORDER BY n DESC LIMIT 15""").fetchall()
nd_total = con.execute("SELECT COUNT(*), COUNT(DISTINCT stock_code) FROM src WHERE NOT regexp_matches(stock_code, '^[0-9]')").fetchone()
dup = con.execute("""SELECT SUM(n - 1) FROM (SELECT COUNT(*) n FROM src GROUP BY invoice, stock_code, description,
                     quantity, invoice_date, price, customer_id, country) WHERE n > 1""").fetchone()[0]
reg = con.execute("SELECT country, COUNT(*) n FROM src GROUP BY 1 ORDER BY n DESC LIMIT 5").fetchall()
cli = con.execute("""SELECT quantile_cont(n, [0.5, 0.9, 0.99]), MAX(n) FROM
                     (SELECT customer_id, COUNT(*) n FROM src WHERE customer_id IS NOT NULL GROUP BY 1)""").fetchone()

f = lambda v: f"{v:,}"
profile = [
    "Data profile of the full file (all rows, computed before any cleaning):",
    f"- Rows: {f(p[0])}; time range: {p[1]:%Y-%m-%d} to {p[2]:%Y-%m-%d}",
    f"- Distinct values: doc_id {f(p[3])}, item_code {f(p[4])}, client_id {f(p[5])}, region {f(p[6])}",
    f"- Missing values: client_id {f(p[7])} rows ({p[7] / p[0] * 100:.1f}%), item_text {f(p[8])} rows; other columns 0",
    "- doc_id format: " + ", ".join(f"{k} {f(n)} rows" for k, n in prefix),
    f"- qty: min {f(p[13])}, max {f(p[14])}; rows with qty < 0: {f(p[9])}; qty = 0: {f(p[10])}; "
    f"percentiles p0.1 {qq[0]:g}, p1 {qq[1]:g}, p50 {qq[2]:g}, p99 {qq[3]:g}, p99.9 {qq[4]:g}",
    f"- unit_price: min {p[15]:g}, max {p[16]:,g}; rows with unit_price < 0: {f(p[11])}; unit_price = 0: {f(p[12])}; "
    f"percentiles p1 {pq[0]:g}, p50 {pq[1]:g}, p99 {pq[2]:g}",
    f"- item_code not starting with a digit: {f(nd_total[0])} rows, {f(nd_total[1])} distinct codes. Most frequent:",
] + [f"    {c} ({f(n)} rows, e.g. \"{(d or '').strip()}\")" for c, n, d in nd] + [
    f"- Rows identical to an earlier row in all 8 columns: {f(int(dup))}",
    "- Top regions by rows: " + ", ".join(f"{c} {f(n)}" for c, n in reg),
    f"- Rows per client_id (excluding missing): median {cli[0][0]:g}, p90 {cli[0][1]:g}, p99 {cli[0][2]:g}, max {f(cli[1])}",
]
purpose = (
    "Analysis purpose in detail: The cleaned data will be aggregated to one record per client. Clients will be ranked "
    "by five methods, each used separately: (1) total past net sales, (2) number of distinct purchase days, "
    "(3) an RFM score (recency, frequency, monetary value, each split into quintiles and summed), "
    "(4) a BG/NBD model's expected number of purchase days in the next 52 weeks, and (5) that expected number "
    "multiplied by the client's average past spend per purchase day. A purchase day is a calendar day on which "
    "the client has at least one purchase line. For each method the top 10% of clients is selected. The selection "
    "is evaluated by the share of the clients' total net sales in the following 12 months that the selected "
    "clients account for.")
L3 = f"{head} {l2_intro}\n\n{cols_block}\n\n" + "\n".join(profile) + f"\n\n{purpose}\n\n" \
     f"Sample ({rc.L2_SAMPLE_ROWS:,} rows, CSV):\n{csv}\n{task}\n"
(AI / "L2_prompt.txt").write_text(L2, encoding="utf-8")
(AI / "L3_prompt.txt").write_text(L3, encoding="utf-8")

# ---------------- L2 표본에 실제로 든 결함 (채점용, AI에게 주지 않음) ----------------
np_codes = set(rc.NON_PRODUCT_CODES)
is_np = s["stock_code"].isin(np_codes) | s["stock_code"].str.startswith(tuple(rc.NON_PRODUCT_PREFIXES))
dup_in_src = src.duplicated(["invoice", "stock_code", "description", "quantity", "invoice_date", "price",
                             "customer_id", "country"], keep=False)
defects = [
    ("ID 결측", int(s["customer_id"].isna().sum())),
    ("0원 이하 가격", int((s["price"] <= 0).sum())),
    ("회계 조정 A 송장", int(s["invoice"].str.startswith("A").sum())),
    ("취소 C 송장", int(s["invoice"].str.startswith("C").sum())),
    ("C가 아닌 음수 수량", int((~s["invoice"].str.startswith("C") & (s["quantity"] < 0)).sum())),
    ("비상품 코드 (부록 A 목록)", int(is_np.sum())),
    ("숫자로 시작하지 않는 코드 전체", int((~s["stock_code"].str.match(r"^[0-9]")).sum())),
    ("대량 수량 |수량| > 600", int((s["quantity"].abs() > rc.QTY_CAP).sum())),
    ("대량 수량 |수량| > 144", int((s["quantity"].abs() > rc.QTY_CAP_SENSITIVITY).sum())),
    ("완전 중복 행(원자료에서 중복인 행이 표본에 든 수)", int(dup_in_src.loc[s.index].sum())),
    ("표본 안에서 서로 완전 중복인 쌍", int(s.duplicated(["invoice", "stock_code", "description", "quantity",
                                                        "invoice_date", "price", "customer_id", "country"]).sum())),
    ("상품 설명 결측", int(s["description"].isna().sum())),
]
tok = len(L3) / 4
md = [f"# L2 표본 결함 기록 (AI에게 주지 않음)", "",
      f"- seed {rc.TIE_SEED}, {rc.L2_SAMPLE_ROWS:,}행 / 원자료 {len(src):,}행 (첫 시트, 2010-12-01 전, 0단계 전)",
      f"- line_id 첫 5개: {list(s['line_id'][:5])}, 마지막: {int(s['line_id'].iloc[-1])}",
      f"- 프롬프트 길이: L2 {len(L2):,}자, L3 {len(L3):,}자 (영문 기준 대략 {tok / 1000:.0f}천 토큰)", "",
      "| 결함 | 표본에 든 행 수 | L2에서 관찰 가능 |", "|---|---|---|"]
md += [f"| {k} | {v} | {'예' if v > 0 else '아니요 (감점 안 함)'} |" for k, v in defects]
(AI / "L2_sample_defects.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print("\n".join(md))
print("\n--- L3 프로파일 ---\n" + "\n".join(profile))
