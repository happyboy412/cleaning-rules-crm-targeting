"""교체 고객 분석 (프로포절 4.4): 기준 시나리오 대비 명단에 들어오고 나간 고객의 특성 비교

실행: python code/09_replacement_analysis.py   (먼저 07 실행)
입력: output/raw.parquet, output/eval/targets.parquet, output/eval/eval_y.parquet
결과: output/replacement_customers.csv (시나리오 × 방법 × 교체 고객 목록과 특성)
      output/replacement_report.md

고객 특성은 시나리오와 무관하게 0단계 뒤 학습기간 원자료(모든 상품 코드)에서 한 번만 계산한다.
  총구매액, 취소율(취소 금액 ÷ 총구매액), 구매 행 수, 행당 평균 수량, 최대 수량, 비상품 금액 비중,
  구매일 수, 평균 구매 간격(첫·마지막 구매일 사이 ÷ (구매일 수 − 1)), 평가기간 실적 Y
비교 단위: 기준 시나리오에서 규칙 하나만 바꾼 5개 시나리오(취소 a, 취소 b, 비상품 유지, 상한 적용, 중복 제거)와
  나머지 18개 시나리오 전체
"""
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rules_config as rc  # noqa: E402
from targeting import METHODS  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
con = duckdb.connect()
con.execute(f"CREATE VIEW raw AS SELECT * FROM read_parquet('{(OUT / 'raw.parquet').as_posix()}')")
first_sheet = con.execute("SELECT sheet FROM raw GROUP BY sheet ORDER BY MIN(invoice_date) LIMIT 1").fetchone()[0]
step0 = f"NOT (sheet = '{first_sheet}' AND invoice_date >= '2010-12-01') AND {rc.COMMON_FILTER}"
train = f"invoice_date >= '{rc.TRAIN_START}' AND invoice_date < '{rc.TRAIN_END}'"

ch = con.execute(f"""
WITH t AS (SELECT *, starts_with(invoice, 'C') AS c, {rc.non_product_sql('stock_code')} AS np,
                  CAST(invoice_date AS DATE) AS d FROM raw WHERE {step0} AND {train})
SELECT customer_id,
  SUM(CASE WHEN NOT c THEN quantity * price ELSE 0 END) AS gross,
  SUM(CASE WHEN c THEN -quantity * price ELSE 0 END) AS cancel_amt,
  SUM(CASE WHEN NOT c THEN 1 ELSE 0 END) AS buy_lines,
  AVG(CASE WHEN NOT c THEN quantity END) AS qty_per_line,
  MAX(CASE WHEN NOT c THEN quantity END) AS max_qty,
  SUM(CASE WHEN NOT c AND np THEN quantity * price ELSE 0 END) AS np_amt,
  COUNT(DISTINCT CASE WHEN NOT c THEN d END) AS buy_days,
  MIN(CASE WHEN NOT c THEN d END) AS first_d, MAX(CASE WHEN NOT c THEN d END) AS last_d
FROM t GROUP BY customer_id""").df().set_index("customer_id")
# DuckDB 병렬 합산 순서에 따라 금액 합에 1e-11 수준 차이가 생겨 중앙값 표시가 흔들리므로 소수 6자리로 반올림(점검 2026-11-26)
ch[["gross", "cancel_amt", "np_amt", "qty_per_line"]] = ch[["gross", "cancel_amt", "np_amt", "qty_per_line"]].round(6)
ch["cancel_rate"] = ch["cancel_amt"] / ch["gross"].where(ch["gross"] > 0)
ch["np_share"] = ch["np_amt"] / ch["gross"].where(ch["gross"] > 0)
ch["interval_days"] = (pd.to_datetime(ch["last_d"]) - pd.to_datetime(ch["first_d"])).dt.days / (ch["buy_days"] - 1).where(ch["buy_days"] > 1)
y = pd.read_parquet(OUT / "eval" / "eval_y.parquet").set_index("customer_id")
ch = ch.join(y[["Y"]], how="right")
FEAT = ["gross", "cancel_rate", "buy_lines", "qty_per_line", "max_qty", "np_share", "buy_days", "interval_days", "Y"]

t = pd.read_parquet(OUT / "eval" / "targets.parquet").query("population == 'U'")
sel = {k: set(g["customer_id"]) for k, g in t.groupby(["scenario", "method"])}
scen = sorted(t["scenario"].unique())


def parse(sid):
    p = sid.split("_")
    return {"S1": p[1][3:], "S2": p[2][3:], "S3": p[3][3:], "S4": p[4][3:]}


BASE = [s for s in scen if parse(s) == rc.BASELINE][0]
ONE = {}
for s in scen:
    diff = [k for k, v in parse(s).items() if v != rc.BASELINE[k]]
    if len(diff) == 1:
        ONE[s] = f"{diff[0]}: {rc.BASELINE[diff[0]]}→{parse(s)[diff[0]]}"

rows = []
for (s, m), A in sel.items():
    if s == BASE:
        continue
    Bs = sel[(BASE, m)]
    for c in A - Bs:
        rows.append({"scenario": s, "method": m, "direction": "in", "customer_id": c})
    for c in Bs - A:
        rows.append({"scenario": s, "method": m, "direction": "out", "customer_id": c})
rep = pd.DataFrame(rows).merge(ch[FEAT], left_on="customer_id", right_index=True, how="left")
rep["change"] = rep["scenario"].map(ONE).fillna("규칙 2개 이상 변경")
# DuckDB 병렬 합산 순서에 따라 1e-11 수준 부동소수점 차이가 나므로 저장할 때 소수 6자리로 반올림(점검 2026-11-26)
rep.round(6).to_csv(OUT / "replacement_customers.csv", index=False)

# 요약: 규칙 하나만 바꾼 경우, 방법별 들어온/나간 고객 중앙값과 Y 합 차이
summ = []
for (chg, m), g in rep[rep["change"] != "규칙 2개 이상 변경"].groupby(["change", "method"]):
    i, o = g[g["direction"] == "in"], g[g["direction"] == "out"]
    summ.append({"규칙": chg, "방법": m, "교체(명)": len(i),
                 "들어온 Y합": i["Y"].sum(), "나간 Y합": o["Y"].sum(),
                 "포착률 변화(%p)": (i["Y"].sum() - o["Y"].sum()) / y["Y"].sum() * 100,
                 "취소율 중앙(들/나)": f"{i['cancel_rate'].median():.3f} / {o['cancel_rate'].median():.3f}",
                 "총구매액 중앙(들/나)": f"{i['gross'].median():,.0f} / {o['gross'].median():,.0f}",
                 "비상품 비중 중앙(들/나)": f"{i['np_share'].median():.3f} / {o['np_share'].median():.3f}",
                 "구매 간격 중앙(들/나)": f"{i['interval_days'].median():.0f} / {o['interval_days'].median():.0f}"})
summ = pd.DataFrame(summ)

# 전체 23개 시나리오를 묶은 비교 (방향별 평균 특성) + 기준 명단·U 전체
tgt = ch.loc[list(sel[(BASE, "past_sales")])]
pool = rep.drop_duplicates(["method", "direction", "customer_id"])
prof = pool.groupby(["method", "direction"])[FEAT].median().reset_index()
ref = pd.DataFrame([{"method": "(참고) U 전체", "direction": "-", **ch[FEAT].median().to_dict()}] +
                   [{"method": f"(참고) 기준 명단 {m}", "direction": "-",
                     **ch.loc[list(sel[(BASE, m)]), FEAT].median().to_dict()} for m in METHODS])
prof = pd.concat([prof, ref], ignore_index=True)

# 포착률 변화의 집중도: 교체 고객 중 Y가 큰 2명의 기여(들어오면 +Y, 나가면 −Y)가 변화의 얼마인가
conc = []
for (s, m), g in rep.groupby(["scenario", "method"]):
    g = g.assign(contrib=np.where(g["direction"] == "in", g["Y"], -g["Y"]))
    d_all = g["contrib"].sum()
    d_top = g.loc[g["Y"].nlargest(2).index, "contrib"].sum()
    conc.append({"scenario": s, "method": m, "d_all": d_all, "d_top2": d_top})
conc = pd.DataFrame(conc)
conc_s = conc.groupby("method").apply(lambda g: pd.Series({
    "시나리오": len(g),
    "포착률 변화 평균(%p)": g["d_all"].mean() / y["Y"].sum() * 100,
    "교체 고객 중 Y 상위 2명 기여 평균(%p)": g["d_top2"].mean() / y["Y"].sum() * 100,
    "나머지 교체 고객 기여 평균(%p)": (g["d_all"] - g["d_top2"]).mean() / y["Y"].sum() * 100}),
    include_groups=False).reset_index()
top2_any = rep["customer_id"].isin(set(y["Y"].nlargest(2).index)).any()

# 점검: 교체 수 = k × (1 − |A∩B|/k) 와 metrics.csv 의 replace_rate 일치
met = pd.read_csv(OUT / "metrics.csv").query("population == 'U'").set_index(["scenario", "method"])
cnt = rep.groupby(["scenario", "method", "direction"]).size().unstack(fill_value=0)
ok = bool(((cnt["in"] == cnt["out"]) & np.isclose(cnt["in"], met.loc[cnt.index, "replace_rate"] * rc.K_TARGET)).all())
ok_y = bool(np.allclose((conc.set_index(["scenario", "method"])["d_all"] / y["Y"].sum()),
                        met.loc[conc.set_index(["scenario", "method"]).index, "capture"]
                        - met.xs(BASE, level="scenario")["capture"].reindex(conc["method"]).values))


def md(df):
    out = ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * len(df.columns)]
    for r in df.itertuples(index=False):
        out.append("| " + " | ".join(f"{v:,.3f}" if isinstance(v, (float, np.floating)) else str(v) for v in r) + " |")
    return out


lines = ["# 교체 고객 분석 (기준 시나리오 대비, 모집단 U, k = 434)", "",
         f"- 점검: 들어온 수 = 나간 수 = k × 교체율 (metrics.csv와 일치): {'PASS' if ok else 'FAIL'}",
         f"- 점검: (들어온 Y − 나간 Y) ÷ U의 Y 합 = 포착률 차이 (metrics.csv와 일치): {'PASS' if ok_y else 'FAIL'}",
         "- 고객 특성은 0단계 뒤 학습기간 원자료(시나리오와 무관)로 계산. Y = 평가기간 순상품매출", "",
         "## 규칙 하나만 바꾼 시나리오의 교체 고객", ""] + md(summ)
lines += ["", "## 교체 고객 특성 중앙값 (기준 외 23개 시나리오를 묶고 고객 중복 제거)", ""] + md(prof)
lines += ["", "## 포착률 변화가 교체 고객 몇 명에 몰렸나 (기준 외 23개 시나리오 평균)", "",
          f"U 전체에서 평가기간 Y 상위 2명이 교체 고객에 든 적이 있는가: {'예' if top2_any else '아니요 (항상 명단 안 또는 밖)'}", ""] + md(conc_s)
(OUT / "replacement_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
