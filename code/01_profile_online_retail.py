"""
Online Retail II 기초 프로파일링 (연구계획서 v3의 [프로파일링 기입] 칸 채우기용)

사용법
  pip install duckdb pandas openpyxl
  python code/01_profile_online_retail.py input_data/online_retail_II.xlsx
  # 결과: output/profile_report.md (계획서 칸 번호 P1~P12와 같은 번호로 정리), output/raw.parquet (다음 실행부터 빠르게 읽음)

데이터: UCI Online Retail II, https://archive.ics.uci.edu/dataset/502/online+retail+ii
엑셀 두 시트(Year 2009-2010, Year 2010-2011)를 합쳐 읽습니다. 엑셀 읽기는 1~3분 걸립니다.
CSV 한 파일(같은 8개 컬럼)을 넣어도 됩니다.
"""
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

TRAIN_END = "2010-12-01"      # 학습: 2009-12-01 ~ 2010-11-30
HOLDOUT_END = "2011-12-10"    # 홀드아웃: 2010-12-01 ~ 2011-12-09
COLS = ["Invoice", "StockCode", "Description", "Quantity", "InvoiceDate", "Price", "Customer ID", "Country"]


def out_dir(path: Path) -> Path:
    """결과는 원본 옆이 아니라 프로젝트의 output/ 폴더에 저장 (원본 폴더는 수정하지 않음)"""
    d = path.resolve().parent.parent / "output"
    d.mkdir(exist_ok=True)
    return d


def load(path: Path) -> pd.DataFrame:
    cache = out_dir(path) / "raw.parquet"
    if cache.exists() and cache.stat().st_mtime > path.stat().st_mtime:
        return duckdb.sql(f"SELECT * FROM read_parquet('{cache.as_posix()}')").df()
    if path.suffix.lower() in (".xlsx", ".xls"):
        sheets = pd.read_excel(path, sheet_name=None, dtype={"Invoice": str, "StockCode": str})
        frames = []
        for name, df in sheets.items():
            df = df[COLS].copy()
            df["sheet"] = name
            df["row_in_sheet"] = range(len(df))
            frames.append(df)
        raw = pd.concat(frames, ignore_index=True)
    else:
        raw = pd.read_csv(path, dtype={"Invoice": str, "StockCode": str}, encoding_errors="replace")
        raw = raw[COLS].copy()
        raw["sheet"] = path.name
        raw["row_in_sheet"] = range(len(raw))
    raw.columns = ["invoice", "stock_code", "description", "quantity", "invoice_date",
                   "price", "customer_id", "country", "sheet", "row_in_sheet"]
    raw["invoice"] = raw["invoice"].astype(str).str.strip()
    raw["stock_code"] = raw["stock_code"].astype(str).str.strip()
    raw["invoice_date"] = pd.to_datetime(raw["invoice_date"])
    raw["customer_id"] = pd.to_numeric(raw["customer_id"], errors="coerce").astype("Int64")
    raw.insert(0, "line_id", range(len(raw)))
    duckdb.sql(f"COPY (SELECT * FROM raw) TO '{cache.as_posix()}' (FORMAT parquet)")  # pyarrow 없이 저장
    return raw


def md(df: pd.DataFrame) -> str:
    if df.empty:
        return "_(해당 없음)_\n"
    cols = list(df.columns)
    out = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for row in df.itertuples(index=False):
        cells = []
        for v in row:
            if isinstance(v, (int, float, np.integer, np.floating)) and not isinstance(v, bool) and pd.notna(v):
                cells.append(f"{int(v):,}" if float(v).is_integer() else f"{float(v):,.2f}")
            else:
                cells.append(str(v))
        out.append("| " + " | ".join(cells) + " |")
    return "\n".join(out) + "\n"


def main(path: Path) -> None:
    raw = load(path)
    con = duckdb.connect()
    con.register("raw_df", raw)
    con.execute("CREATE TABLE raw AS SELECT * FROM raw_df")
    q = lambda sql: con.execute(sql).df()
    rep = [f"# Online Retail II 프로파일링 결과\n\n원본 파일: `{path.name}`\n"]

    # P1. 시트 간 겹침 (같은 행이 두 시트에 모두 있는지, 같은 행이 여러 번이면 개수까지 맞춰 비교)
    sheets = q("SELECT sheet, COUNT(*) AS 행수, MIN(invoice_date) AS 시작, MAX(invoice_date) AS 끝 FROM raw GROUP BY sheet ORDER BY 시작")
    rep.append("## P1. 시트별 범위와 시트 간 겹침\n" + md(sheets))
    key = "invoice, stock_code, description, quantity, invoice_date, price, customer_id, country"
    con.execute(f"""
        CREATE TABLE numbered AS
        SELECT *, ROW_NUMBER() OVER (PARTITION BY sheet, {key} ORDER BY line_id) AS k FROM raw""")
    sheet_names = list(sheets["sheet"])
    overlap = 0
    if len(sheet_names) == 2:
        s1, s2 = sheet_names
        con.execute(f"""
            CREATE TABLE overlap_lines AS
            SELECT a.line_id FROM numbered a JOIN numbered b
              ON a.sheet = '{s1}' AND b.sheet = '{s2}' AND a.k = b.k
             AND a.invoice IS NOT DISTINCT FROM b.invoice AND a.stock_code IS NOT DISTINCT FROM b.stock_code
             AND a.description IS NOT DISTINCT FROM b.description AND a.quantity IS NOT DISTINCT FROM b.quantity
             AND a.invoice_date IS NOT DISTINCT FROM b.invoice_date AND a.price IS NOT DISTINCT FROM b.price
             AND a.customer_id IS NOT DISTINCT FROM b.customer_id AND a.country IS NOT DISTINCT FROM b.country""")
        overlap = con.execute("SELECT COUNT(*) FROM overlap_lines").fetchone()[0]
        rng = q("SELECT MIN(r.invoice_date) AS 겹침_시작, MAX(r.invoice_date) AS 겹침_끝 FROM overlap_lines o JOIN raw r USING (line_id)")
        rep.append(f"\n두 시트에 모두 있는 행: **{overlap:,}행** (첫 시트 쪽 사본을 지움)\n\n" + md(rng))
    else:
        con.execute("CREATE TABLE overlap_lines (line_id BIGINT)")

    # 분석용 기본 테이블: 시트 겹침 제거, 판정용 플래그 추가
    con.execute(f"""
        CREATE TABLE t AS
        SELECT r.*,
               quantity * price                                   AS amount,
               starts_with(invoice, 'C')                          AS is_cancel,
               NOT regexp_matches(stock_code, '^[0-9]')           AS is_nonproduct_candidate,
               customer_id IS NOT NULL                            AS has_cid,
               invoice_date < TIMESTAMP '{TRAIN_END}'             AS is_train,
               COUNT(*) OVER (PARTITION BY sheet, {key}) > 1      AS in_dup_group,
               ROW_NUMBER() OVER (PARTITION BY sheet, {key} ORDER BY line_id) > 1 AS is_extra_dup
        FROM raw r WHERE line_id NOT IN (SELECT line_id FROM overlap_lines)""")

    # P2. 범위별 결함 비율: 전체 / Customer ID 있음 / Customer ID 있음 + 학습 기간
    scopes = {"전체": "TRUE", "Customer ID 있음": "has_cid", "ID 있음 + 학습 기간": "has_cid AND is_train"}
    rows = []
    for name, cond in scopes.items():
        r = q(f"""
            SELECT COUNT(*) AS n, COUNT(DISTINCT invoice) AS inv, COUNT(DISTINCT customer_id) AS cust,
                   SUM(CASE WHEN NOT has_cid THEN 1 ELSE 0 END) AS miss_cid,
                   SUM(CASE WHEN description IS NULL THEN 1 ELSE 0 END) AS miss_desc,
                   SUM(CASE WHEN is_cancel THEN 1 ELSE 0 END) AS cancel,
                   SUM(CASE WHEN NOT is_cancel AND quantity < 0 THEN 1 ELSE 0 END) AS neg_not_c,
                   SUM(CASE WHEN is_nonproduct_candidate THEN 1 ELSE 0 END) AS nonprod,
                   SUM(CASE WHEN price <= 0 THEN 1 ELSE 0 END) AS price_le0,
                   SUM(CASE WHEN price < 0 THEN 1 ELSE 0 END) AS price_lt0,
                   SUM(CASE WHEN is_extra_dup THEN 1 ELSE 0 END) AS dup_extra,
                   SUM(ABS(amount)) AS abs_amt,
                   SUM(CASE WHEN is_cancel THEN ABS(amount) ELSE 0 END) AS cancel_amt,
                   SUM(CASE WHEN is_nonproduct_candidate THEN ABS(amount) ELSE 0 END) AS nonprod_amt,
                   SUM(CASE WHEN is_extra_dup THEN ABS(amount) ELSE 0 END) AS dup_amt
            FROM t WHERE {cond}""").iloc[0]
        n = r["n"]
        pct = lambda x: f"{int(x):,} ({100 * x / n:.2f}%)" if n else "0"
        amt = lambda x: f"{100 * x / r['abs_amt']:.2f}%" if r["abs_amt"] else "-"
        rows.append({"범위": name, "행": f"{int(n):,}", "송장": f"{int(r['inv']):,}", "고객": f"{int(r['cust']):,}",
                     "Customer ID 결측": pct(r["miss_cid"]), "Description 결측": pct(r["miss_desc"]),
                     "취소(C) 행": pct(r["cancel"]), "취소 금액 비중": amt(r["cancel_amt"]),
                     "C 아닌 음수 수량": pct(r["neg_not_c"]),
                     "비상품 후보 행": pct(r["nonprod"]), "비상품 금액 비중": amt(r["nonprod_amt"]),
                     "Price≤0": pct(r["price_le0"]), "Price<0": pct(r["price_lt0"]),
                     "동일 행 중복(추가분)": pct(r["dup_extra"]), "중복 금액 비중": amt(r["dup_amt"])})
    p2 = pd.DataFrame(rows).set_index("범위").T.reset_index().rename(columns={"index": "항목"})
    rep.append("\n## P2. 결함 비율 (시트 겹침 제거 후)\n금액 비중은 |수량×가격| 합 기준입니다.\n\n" + md(p2))

    # P3. 비상품 후보 코드 목록: 숫자로 시작하지 않는 StockCode. 하나씩 보고 상품/비상품을 정하세요.
    p3 = q("""
        SELECT stock_code, ANY_VALUE(description) AS 설명예시, COUNT(*) AS 행수,
               SUM(CASE WHEN has_cid THEN 1 ELSE 0 END) AS ID있는행, ROUND(SUM(amount), 2) AS 순금액
        FROM t WHERE is_nonproduct_candidate GROUP BY stock_code ORDER BY 행수 DESC LIMIT 60""")
    rep.append("\n## P3. 비상품 후보 StockCode (숫자로 시작하지 않는 코드, 상위 60개)\n"
               "POST·DOT·C2(배송비), M(수동), BANK CHARGES, D(할인), B(채무 조정), AMAZONFEE, ADJUST, TEST, S(샘플) 등은 비상품, "
               "DCGS·gift_ 등은 상품일 수 있으니 하나씩 판정해 목록을 사전 고정합니다.\n\n" + md(p3))

    # P4. Price ≤ 0 행 상세
    p4 = q("""
        SELECT CASE WHEN price < 0 THEN 'Price<0' ELSE 'Price=0' END AS 구분, has_cid AS ID있음,
               COUNT(*) AS 행수, COUNT(DISTINCT stock_code) AS 코드수, ANY_VALUE(description) AS 설명예시
        FROM t WHERE price <= 0 GROUP BY ALL ORDER BY ALL""")
    rep.append("\n## P4. Price ≤ 0 행\n" + md(p4))

    # P5. 수량 분위수
    p5 = q("""
        SELECT '양수 수량 (ID 있음)' AS 대상, COUNT(*) AS n,
               quantile_cont(quantity, 0.5) AS p50, quantile_cont(quantity, 0.9) AS p90,
               quantile_cont(quantity, 0.99) AS p99, quantile_cont(quantity, 0.999) AS p999, MAX(quantity) AS 최대
        FROM t WHERE has_cid AND quantity > 0
        UNION ALL
        SELECT '음수 수량 절댓값 (ID 있음)', COUNT(*),
               quantile_cont(-quantity, 0.5), quantile_cont(-quantity, 0.9),
               quantile_cont(-quantity, 0.99), quantile_cont(-quantity, 0.999), MAX(-quantity)
        FROM t WHERE has_cid AND quantity < 0""")
    big = q("SELECT invoice, stock_code, description, quantity, price, invoice_date, customer_id FROM t WHERE ABS(quantity) >= 10000 ORDER BY ABS(quantity) DESC LIMIT 10")
    rep.append("\n## P5. 수량 분위수\n" + md(p5) + "\n수량 절댓값 10,000 이상 행 (극단값 확인용):\n\n" + md(big))

    # P6. 월별 분포
    p6 = q("""
        SELECT strftime(invoice_date, '%Y-%m') AS 월, COUNT(*) AS 행수, COUNT(DISTINCT invoice) AS 송장수,
               COUNT(DISTINCT customer_id) AS 고객수,
               SUM(CASE WHEN is_cancel THEN 1 ELSE 0 END) AS 취소행,
               ROUND(SUM(CASE WHEN has_cid AND NOT is_cancel AND quantity > 0 THEN amount ELSE 0 END), 0) AS ID있는_양수매출
        FROM t GROUP BY 1 ORDER BY 1""")
    rep.append("\n## P6. 월별 거래량\n빈 달이나 급감한 달이 있으면 학습·홀드아웃 경계를 다시 봅니다.\n\n" + md(p6))

    # 분석 대상(cohort): ID 있고, 학습 기간에 수량>0 행이 하나라도 있는 고객
    con.execute("""
        CREATE TABLE cohort AS
        SELECT customer_id, MIN(invoice_date) AS first_purchase
        FROM t WHERE has_cid AND is_train AND quantity > 0 AND NOT is_cancel
        GROUP BY customer_id""")
    n = con.execute("SELECT COUNT(*) FROM cohort").fetchone()[0]
    p7m = q("SELECT strftime(first_purchase, '%Y-%m') AS 첫구매월, COUNT(*) AS 고객수 FROM cohort GROUP BY 1 ORDER BY 1")
    late = con.execute("SELECT COUNT(*) FROM cohort WHERE first_purchase >= TIMESTAMP '2010-03-01'").fetchone()[0]
    rep.append(f"\n## P7. 분석 대상 고객 (학습 기간 첫 구매)\n- N = **{n:,}명**, 타깃 인원 K = 10% = **{round(n * 0.1):,}명**\n"
               f"- 첫 구매가 2010-03 이후인 고객: {late:,}명 (민감도 분석용)\n- 주의: 데이터가 2009-12에 시작하므로 2009-12 첫 구매 고객 중 일부는 실제로는 더 이전부터 산 고객입니다.\n\n" + md(p7m))

    # P8. 취소 매칭 미리보기: 1단계(같은 고객·코드·수량 절댓값, 취소보다 이전의 원주문)로 몇 % 짝이 지어지는가
    p8 = q("""
        WITH c AS (SELECT * FROM t WHERE is_cancel AND has_cid),
        m AS (
          SELECT c.line_id,
                 MAX(o.invoice_date) AS orig_date
          FROM c JOIN t o
            ON o.customer_id = c.customer_id AND o.stock_code = c.stock_code
           AND NOT o.is_cancel AND o.quantity = -c.quantity AND o.invoice_date <= c.invoice_date
          GROUP BY c.line_id)
        SELECT COUNT(*) AS 취소행, COUNT(m.line_id) AS 단계1_매칭, ROUND(100.0 * COUNT(m.line_id) / COUNT(*), 1) AS 매칭률,
               SUM(CASE WHEN c.invoice_date >= TIMESTAMP '2010-12-01' AND m.orig_date < TIMESTAMP '2010-12-01' THEN 1 ELSE 0 END) AS 학습주문_홀드아웃취소
        FROM c LEFT JOIN m USING (line_id)""")
    rep.append("\n## P8. 취소 매칭 미리보기 (ID 있는 취소 행)\n1단계 정확 매칭만 본 값입니다. 같은 원주문을 여러 취소가 가리킬 수 있어 실제 매칭률은 이보다 조금 낮을 수 있습니다.\n\n" + md(p8))

    # P9. 송장 일관성: 송장 하나에 날짜·고객이 하나씩인가 (invoice -> date, customer 함수 종속)
    p9 = q("""
        SELECT COUNT(*) AS 송장수,
               SUM(CASE WHEN nd > 1 THEN 1 ELSE 0 END) AS 날짜여러개,
               SUM(CASE WHEN nc > 1 THEN 1 ELSE 0 END) AS 고객여러개
        FROM (SELECT invoice, COUNT(DISTINCT invoice_date) AS nd,
                     COUNT(DISTINCT COALESCE(CAST(customer_id AS VARCHAR), 'NULL')) AS nc
              FROM t GROUP BY invoice)""")
    rep.append("\n## P9. 송장 일관성 (invoice → 날짜·고객)\n0이 아니면 invoices 테이블 설계 전에 원인을 확인합니다.\n\n" + md(p9))

    # P10. Customer ID 결측의 선택 편향: 국가별로 ID 없는 매출 비중
    p10 = q("""
        SELECT country, ROUND(SUM(CASE WHEN NOT has_cid THEN amount ELSE 0 END), 0) AS ID없는_매출,
               ROUND(100.0 * SUM(CASE WHEN NOT has_cid THEN amount ELSE 0 END) / NULLIF(SUM(amount), 0), 1) AS ID없는_비중
        FROM t WHERE NOT is_cancel AND quantity > 0 GROUP BY country ORDER BY ID없는_매출 DESC LIMIT 10""")
    rep.append("\n## P10. Customer ID 결측 매출의 국가 분포 (상위 10개국)\n" + md(p10))

    # P11. B2B 기준: 학습 기간 고객별 '송장당 평균 수량'의 로그 IQR 기준, 상위 1%/5%
    p11 = q("""
        WITH inv AS (
          SELECT customer_id, invoice, SUM(quantity) AS q
          FROM t WHERE has_cid AND is_train AND NOT is_cancel AND quantity > 0
          GROUP BY ALL),
        cust AS (SELECT customer_id, AVG(q) AS avg_q FROM inv GROUP BY customer_id),
        s AS (SELECT quantile_cont(ln(avg_q), 0.25) AS q1, quantile_cont(ln(avg_q), 0.75) AS q3,
                     quantile_cont(avg_q, 0.95) AS p95, quantile_cont(avg_q, 0.99) AS p99 FROM cust)
        SELECT ROUND(exp(q3 + 1.5 * (q3 - q1)), 1) AS 로그IQR_경계,
               (SELECT COUNT(*) FROM cust, s s2 WHERE ln(avg_q) > s2.q3 + 1.5 * (s2.q3 - s2.q1)) AS 로그IQR_초과고객,
               ROUND(p95, 1) AS 상위5퍼_경계, ROUND(p99, 1) AS 상위1퍼_경계
        FROM s""")
    rep.append("\n## P11. B2B(도매) 기준 후보 (학습 기간, 고객별 송장당 평균 수량)\n하나를 골라 사전 고정합니다. B2C 트랙은 경계를 넘는 고객을 뺀 집단입니다.\n\n" + md(p11))

    # P12. 기준 시나리오에서 행이 빠지는 규모 (S1 매칭은 이후 단계라 여기서는 C 행 수만 표시)
    p12 = q("""
        SELECT COUNT(*) AS ID있는_행,
               SUM(CASE WHEN is_cancel THEN 1 ELSE 0 END) AS S1_취소행,
               SUM(CASE WHEN is_nonproduct_candidate THEN 1 ELSE 0 END) AS S2_비상품후보,
               SUM(CASE WHEN price <= 0 THEN 1 ELSE 0 END) AS 공통제외_Price이하0,
               SUM(CASE WHEN NOT is_cancel AND price > 0 AND quantity > 600 THEN 1 ELSE 0 END) AS S3_수량600초과,
               SUM(CASE WHEN is_extra_dup THEN 1 ELSE 0 END) AS S4_중복추가분
        FROM t WHERE has_cid""")
    rep.append("\n## P12. 스위치별로 건드리는 행 수 (ID 있음, 전체 기간)\n잡음 기준선(같은 수의 행을 무작위로 지우기)의 크기를 정할 때 씁니다. S3은 행을 지우지 않고 수량만 600으로 깎으며(code/rules_config.py), Price ≤ 0은 모든 시나리오에서 공통 제외입니다.\n\n" + md(p12))

    out = out_dir(path) / "profile_report.md"
    out.write_text("\n".join(rep), encoding="utf-8")
    print(f"저장: {out}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("사용법: python code/01_profile_online_retail.py input_data/online_retail_II.xlsx")
    main(Path(sys.argv[1]))
