"""기간 분할 민감도: 12개월 학습 · 6개월 평가 창을 한 달씩 밀며 반복 (2026-11-26 교수님 제안, 수정 기록 D16)

사전 고정된 주 분석(12개월 학습 · 12개월 평가 한 번)은 그대로 두고, 탐색적 민감도로 추가한다.
각 창에서 05·07과 같은 정제 규칙·선정 방법·지표 정의를 그대로 쓴다(코드 공유: cleaning.match_cancels, targeting).
바뀌는 것은 기간뿐: 학습 [s, s+12개월), 평가 [s+12개월, s+18개월), 기준일 = 학습 마지막 날, BG/NBD 예측 26주
(평가 6개월 ≈ 26주). U = 그 창의 0단계 뒤 학습기간 기록이 있는 고객, k = ⌈0.1N⌉.
창 시작: 2009-12 ~ 2010-06 (평가 끝이 2011-12-01을 넘지 않는 7개 창). 겹치는 창이라 서로 독립 표본이 아님.

검증: '--check' 로 실행하면 주 분석 기간(12개월 · 12개월, 52주)으로 같은 함수를 돌려 output/metrics.csv(U)와
포착률·Jaccard가 같은지 확인한다.
실행: python code/16_window_slide.py --check ; python code/16_window_slide.py
입력: output/raw.parquet
결과: output/window_slide.csv, output/window_slide_rule_effects.csv, output/window_slide.md
"""
import itertools
import math
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rules_config as rc  # noqa: E402
import targeting  # noqa: E402
from cleaning import match_cancels  # noqa: E402
from targeting import METHODS, features, scores, select, tie_hash  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
DUP_COLS = ["invoice", "stock_code", "description", "quantity", "invoice_date", "price", "customer_id", "country"]
LABEL = {"past_sales": "과거 매출", "purchase_days": "과거 구매일 수", "rfm": "RFM", "bgnbd": "BG/NBD",
         "bgnbd_spend": "BG/NBD × 과거 지출"}

con = duckdb.connect()
con.execute(f"CREATE VIEW raw AS SELECT * FROM read_parquet('{(OUT / 'raw.parquet').as_posix()}')")
first_sheet = con.execute("SELECT sheet FROM raw GROUP BY sheet ORDER BY MIN(invoice_date) LIMIT 1").fetchone()[0]
step0 = f"NOT (sheet = '{first_sheet}' AND invoice_date >= '2010-12-01') AND {rc.COMMON_FILTER}"  # 05·07과 같음


def scenario_days(ts, te):
    """05와 같은 규칙으로 24개 시나리오의 고객 × 날짜 (구매일 여부, 순금액)."""
    con.execute("DROP TABLE IF EXISTS train0")
    con.execute(f"CREATE TABLE train0 AS SELECT * FROM raw WHERE {step0} AND invoice_date >= '{ts}' AND invoice_date < '{te}'")
    pre = {}
    out = {}
    for n, (s1, s2, s3, s4) in enumerate(itertools.product(*(rc.SWITCHES[k] for k in ["S1", "S2", "S3", "S4"])), 1):
        key = (s2, s3, s4)
        if key not in pre:
            q = "SELECT * FROM train0" if s4 == "keep" else f"""SELECT * EXCLUDE (rn) FROM (SELECT *, ROW_NUMBER() OVER
                (PARTITION BY {', '.join(DUP_COLS)} ORDER BY line_id) AS rn FROM train0) WHERE rn = 1"""
            q = f"SELECT * FROM ({q})" + (f" WHERE NOT {rc.non_product_sql('stock_code')}" if s2 == "exclude" else "")
            qty = rc.s3_cap_sql("quantity", cap=(s3 == "cap"), value=rc.QTY_CAP)
            df = con.execute(f"""SELECT line_id, invoice, stock_code, CAST({qty} AS BIGINT) AS quantity, invoice_date, price,
                                 customer_id FROM ({q}) ORDER BY line_id""").df()
            df["is_cancel"] = df["invoice"].str.startswith("C")
            pre[key] = df
        df = pre[key]
        if s1 == "delete":
            o = df[~df["is_cancel"]].copy()
        elif s1 == "signed":
            o = df.copy()
        else:
            buy, _ = match_cancels(df)
            buy["quantity"] = buy["remaining"]
            o = buy[buy["quantity"] > 0].drop(columns=["remaining", "price_r"])
        o["amount"] = o["quantity"] * o["price"]
        o["purchase_date"] = o["invoice_date"].dt.normalize()
        cd = o.groupby(["customer_id", "purchase_date"]).agg(net_amount=("amount", "sum")).reset_index()
        pd_ = o[~o["is_cancel"] & (o["quantity"] > 0)][["customer_id", "purchase_date"]].drop_duplicates()
        pd_["is_purchase_day"] = True
        cd = cd.merge(pd_, how="left", on=["customer_id", "purchase_date"])
        cd["is_purchase_day"] = cd["is_purchase_day"].fillna(False).astype(bool)
        out[f"s{n:02d}_S1-{s1}_S2-{s2}_S3-{s3}_S4-{s4}"] = cd
    return out


def eval_y(te, ee):
    """07과 같은 주 참조 Y: 평가기간 0단계 뒤, 비상품 제외, 취소는 평가기간 원주문 매칭 차감."""
    df = con.execute(f"""SELECT line_id, invoice, stock_code, quantity, invoice_date, price, customer_id FROM raw
        WHERE {step0} AND invoice_date >= '{te}' AND invoice_date < '{ee}' AND NOT {rc.non_product_sql('stock_code')}
        ORDER BY line_id""").df()
    df["is_cancel"] = df["invoice"].str.startswith("C")
    buy, _ = match_cancels(df)
    return (buy["remaining"] * buy["price"]).groupby(buy["customer_id"]).sum()


def run_window(ts, te, ee, t_weeks):
    U = pd.Index(sorted(con.execute(f"""SELECT DISTINCT customer_id FROM raw WHERE {step0}
        AND invoice_date >= '{ts}' AND invoice_date < '{te}'""").df()["customer_id"]))
    k = math.ceil(0.1 * len(U))
    H = pd.Series([tie_hash(c) for c in U], index=U)
    targeting.REF = pd.Timestamp(te) - pd.Timedelta(days=1)   # 기준일 = 학습 마지막 날 (주 분석: 2010-11-30)
    Y = eval_y(te, ee).reindex(U).fillna(0)
    o = pd.DataFrame({"y": Y, "h": H}).sort_values(["y", "h"], ascending=[False, True])
    truth = set(o.index[:k])
    cds = scenario_days(ts, te)
    base = [s for s in cds if s.endswith("S1-match_S2-exclude_S3-none_S4-keep")][0]
    cache, sel = {}, {}
    for sid, cd in cds.items():
        sc, _ = scores(features(cd, U), H, cache, t_weeks=t_weeks)
        for m in METHODS:
            sel[(sid, m)] = select(sc, H, m, U, k)
    rows = []
    for (sid, m), A in sel.items():
        As, B = set(A), set(sel[(base, m)])
        p = sid.split("_")
        rows.append({"window": ts, "train": f"{ts}~{te}", "eval_end": ee, "N": len(U), "k": k, "scenario": sid,
                     "S1": p[1][3:], "S2": p[2][3:], "S3": p[3][3:], "S4": p[4][3:], "method": m,
                     "capture": Y.loc[A].sum() / Y.sum(), "jaccard_vs_baseline": len(As & B) / len(As | B),
                     "swapped_vs_baseline": len(B - As), "precision_at_10": len(As & truth) / k,
                     "U_Y": Y.sum(), "Y_zero_share": float((Y <= 0).mean())})
    return pd.DataFrame(rows), sel


def add_months(d, n):
    return str((pd.Timestamp(d) + pd.DateOffset(months=n)).date())


if "--check" in sys.argv:
    df, _ = run_window(rc.TRAIN_START, rc.TRAIN_END, rc.EVAL_END, rc.EVAL_WEEKS)
    met = pd.read_csv(OUT / "metrics.csv").query("population == 'U'").set_index(["scenario", "method"])
    d = df.set_index(["scenario", "method"]).join(met[["capture", "jaccard_vs_baseline"]], rsuffix="_07")
    dc = (d["capture"] - d["capture_07"]).abs().max()
    dj = (d["jaccard_vs_baseline"] - d["jaccard_vs_baseline_07"]).abs().max()
    print(f"CHECK 주 분석 재현: 포착률 최대 차이 {dc:.2e}, Jaccard 최대 차이 {dj:.2e}, N = {df['N'].iloc[0]}, k = {df['k'].iloc[0]}")
    assert dc < 1e-9 and dj < 1e-12, "주 분석과 다름"
    print("PASS")
    sys.exit(0)

starts = [add_months("2009-12-01", i) for i in range(7)]
allr = []
for s in starts:
    te, ee = add_months(s, 12), add_months(s, 18)
    df, _ = run_window(s, te, ee, 26)
    allr.append(df)
    g = df.groupby("method")["capture"].agg(["min", "max"])
    print(s, te, ee, f"N={df['N'].iloc[0]}", {m: f"{g.loc[m, 'min']:.3f}~{g.loc[m, 'max']:.3f}" for m in METHODS}, flush=True)
res = pd.concat(allr, ignore_index=True)
res.to_csv(OUT / "window_slide.csv", index=False)

# 규칙 효과(한 규칙만 다른 쌍의 포착률 차이 평균)를 창별로
RULES = [("S1", "delete", "match"), ("S1", "signed", "match"), ("S1", "delete", "signed"),
         ("S2", "include", "exclude"), ("S3", "none", "cap"), ("S4", "keep", "drop")]
eff = []
for (w, m), g in res.groupby(["window", "method"]):
    g = g.set_index(["S1", "S2", "S3", "S4"])["capture"]
    for r, a, b in RULES:
        i = ["S1", "S2", "S3", "S4"].index(r)
        diffs = [g[k2] - g[k1] for k1 in g.index if k1[i] == a
                 for k2 in [tuple(b if j == i else v for j, v in enumerate(k1))]]
        eff.append({"window": w, "method": m, "rule": f"{r} {a}→{b}", "mean_diff": float(np.mean(diffs))})
eff = pd.DataFrame(eff)
eff.to_csv(OUT / "window_slide_rule_effects.csv", index=False)

# 요약
L = ["# 기간 분할 민감도: 12개월 학습 · 6개월 평가, 한 달씩 7개 창 (D16, 탐색적)", "",
     "주 분석(12개월 · 12개월)과 같은 규칙·방법·지표. 창들이 겹치므로 독립 반복이 아님. 포착률 단위 %.", ""]
L += ["## 창별 기준 시나리오 포착률과 24개 시나리오 범위(%p)", "",
      "| 학습 시작 | N | " + " | ".join(f"{LABEL[m]} 기준 (범위)" for m in METHODS) + " |", "|---|---|" + "---|" * len(METHODS)]
for w, g in res.groupby("window"):
    cells = []
    for m in METHODS:
        x = g[g["method"] == m]
        b = x[x["scenario"].str.endswith("S1-match_S2-exclude_S3-none_S4-keep")]["capture"].iloc[0]
        cells.append(f"{b*100:.1f} ({(x['capture'].max()-x['capture'].min())*100:.2f})")
    L.append(f"| {w[:7]} | {g['N'].iloc[0]:,} | " + " | ".join(cells) + " |")
L += ["", "## 정제 범위 대 방법 차이 (창별)", "", "| 학습 시작 | 정제 범위 최대(%p) | 기준 시나리오 방법 간 차이(%p) | 비율 | 최대 교체(기준 대비, 명) |", "|---|---|---|---|---|"]
for w, g in res.groupby("window"):
    rng = g.groupby("method")["capture"].agg(lambda x: x.max() - x.min()).max()
    bb = g[g["scenario"].str.endswith("S1-match_S2-exclude_S3-none_S4-keep")]["capture"]
    gap = bb.max() - bb.min()
    L.append(f"| {w[:7]} | {rng*100:.2f} | {gap*100:.2f} | {rng/gap*100:.0f}% | {g['swapped_vs_baseline'].max()} / {g['k'].iloc[0]} |")
L += ["", "## 규칙 효과의 부호가 창마다 같은가 (포착률 차이 평균, %p: 7개 창의 최소 ~ 최대, 같은 부호 창 수)", "",
      "| 규칙 | " + " | ".join(LABEL[m] for m in METHODS) + " |", "|---|" + "---|" * len(METHODS)]
for r, a, b in RULES:
    cells = []
    for m in METHODS:
        v = eff[(eff["rule"] == f"{r} {a}→{b}") & (eff["method"] == m)]["mean_diff"] * 100
        pos, neg = int((v > 1e-12).sum()), int((v < -1e-12).sum())
        cells.append(f"{v.min():+.2f} ~ {v.max():+.2f} (+{pos}/−{neg})")
    L.append(f"| {r} {a}→{b} | " + " | ".join(cells) + " |")
(OUT / "window_slide.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L))
