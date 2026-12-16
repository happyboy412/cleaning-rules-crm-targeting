"""심사 의견 대응 점검 세 가지 (결과 산출 뒤 추가한 탐색적·민감도 분석, D42)

실행: python code/41_reviewer_checks.py
      (먼저 05·07·36 실행: output/scenarios/customer_days.parquet, output/eval/eval_y.parquet,
       output/bootstrap_more/boot_capture_B2000.parquet 필요. 주 분석 결과 파일은 덮어쓰지 않음)
결과: output/reviewer_checks/
  a_drop_large_customers.csv  (a) 평가기간 매출 3위(17450)·4위(12415) 고객을 각각·함께 뺀 규칙 효과 30개 점추정
  b_scenario_capture_ci_B2000.csv (b) 시나리오 × 방법 포착률 95% 구간 (2,000회)
  b_holm_B2000.csv            (b) 부트스트랩 2,000회 규칙 효과 30개: 95%·90% 구간, TOST p, 0 검정 p, Holm 보정
  h_cancel_matching.csv       (h) 취소 매칭 방식을 바꾼 세 변형의 규칙 효과 30개 점추정
  h_match_log_summary.csv     (h) 변형별 매칭 단계 건수·금액
  report.md                   요약

(a) 08의 drop_top 민감도와 같은 방식: U에서 해당 고객을 빼고 k = ceil(0.1·|U|)로 24개 시나리오 × 5개 방법을
    다시 선정·평가. 3위 고객은 BG/NBD 취소 효과를 움직인 고객, 4위 고객은 비상품 쪽 고객.
(b) 36의 2,000회 복제(수렴 실패 제외)에서 복제마다 규칙 효과를 계산.
    TOST p = max(P*(효과 ≤ −Δ), P*(효과 ≥ +Δ)), Δ = 1%p (부트스트랩 분포 백분위 기반, 90% 구간 판정과 같은 방향).
    0 검정 p = min(1, 2·min(P*(효과 ≤ 0), P*(효과 ≥ 0))).
    Holm 보정은 (i) 30개 전체, (ii) 설계상 모든 복제에서 0인 효과를 뺀 효과들에 각각 적용.
(h) 05의 매칭 규칙(cleaning.match_cancels)을 세 가지로 바꿔 S1 = match인 8개 시나리오만 다시 만들고
    나머지 16개 시나리오는 그대로 둔 채 규칙 효과를 다시 계산.
      fifo     : 1·2단계 후보를 오래된 구매부터 (주 분석은 최근 구매부터)
      noprice  : 1단계에서 단가 일치 조건을 뺌
      nodeduct : 2단계(부분 차감)를 하지 않음 → 1단계 정확 일치만 차감, 나머지는 미매칭
"""
import itertools
import math
import os
import sys

for _v in ["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"]:
    os.environ.setdefault(_v, "1")
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rules_config as rc  # noqa: E402
from targeting import METHODS, features, scores, select, tie_hash  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
EV = OUT / "eval"
RC_DIR = OUT / "reviewer_checks"
RC_DIR.mkdir(exist_ok=True)
SWITCH_ORDER = ["S1", "S2", "S3", "S4"]
DELTA = 0.01
LARGE = {"rank3_17450": [17450], "rank4_12415": [12415], "both": [17450, 12415]}

ydf = pd.read_parquet(EV / "eval_y.parquet").set_index("customer_id")
U = pd.Index(ydf.index)
Y = ydf["Y"]
H = pd.Series([tie_hash(c) for c in U], index=U)


def parse(sid):
    p = sid.split("_")
    return {"S1": p[1][3:], "S2": p[2][3:], "S3": p[3][3:], "S4": p[4][3:]}


def feats_from_cd(cd):
    return {sid: features(d, U) for sid, d in cd.groupby("scenario")}


CD = pd.read_parquet(OUT / "scenarios" / "customer_days.parquet")
FEATS = feats_from_cd(CD)
SIDS = sorted(FEATS)
BASE = [s for s in SIDS if parse(s) == rc.BASELINE][0]


# ---------------- 08과 같은 함수 (08은 불러오면 전체가 실행되므로 옮겨 씀) ----------------
def run_population(feats, pop, k, Hs, Ys, base=BASE):
    cache, sel, ok = {}, {}, True
    for sid, feat in feats.items():
        f = feat.loc[pop] if not feat.index.equals(pop) else feat
        sc, fit = scores(f, Hs, cache)
        ok &= fit["converged"]
        for m in METHODS:
            sel[(sid, m)] = select(sc, Hs, m, pop, k)
    tot = Ys.loc[pop].sum()
    rows = [{"scenario": sid, "method": m, **parse(sid), "capture": Ys.loc[A].sum() / tot}
            for (sid, m), A in sel.items()]
    return pd.DataFrame(rows), ok


COMPS = [("S2", "include", "exclude"), ("S3", "none", "cap"), ("S4", "keep", "drop"),
         ("S1", "delete", "match"), ("S1", "signed", "match"), ("S1", "delete", "signed")]


def rule_effects(met, col="capture"):
    rows = []
    for m, mm in met.groupby("method"):
        key = mm.set_index(SWITCH_ORDER)[col]
        for sw, lo, hi in COMPS:
            j = SWITCH_ORDER.index(sw)
            dif = []
            for idx, v in key.items():
                if idx[j] != lo:
                    continue
                hi_idx = tuple(hi if i == j else x for i, x in enumerate(idx))
                if hi_idx in key.index:
                    dif.append(key[hi_idx] - v)
            rows.append({"method": m, "rule": f"{sw} {lo}→{hi}", "pairs": len(dif), "mean_diff": np.mean(dif)})
    return pd.DataFrame(rows)


main, ok_main = run_population(FEATS, U, rc.K_TARGET, H, Y)
m07 = pd.read_csv(OUT / "metrics.csv").query("population == 'U'")
chk = main.merge(m07[["scenario", "method", "capture"]], on=["scenario", "method"])
assert np.allclose(chk["capture_x"], chk["capture_y"]), "주 분석 포착률이 07과 다름"
eff_main = rule_effects(main).rename(columns={"mean_diff": "main"})

# ---------------- (a) 대형 고객 제외 ----------------
rank = Y.sort_values(ascending=False)
rank_pos = {c: int(np.where(rank.index == c)[0][0]) + 1 for c in [17450, 12415]}
assert rank_pos == {17450: 3, 12415: 4}, rank_pos
a = eff_main.copy()
for name, drop in LARGE.items():
    pop = U.drop(drop)
    fj = {s: f.loc[pop] for s, f in FEATS.items()}
    met, ok = run_population(fj, pop, math.ceil(0.1 * len(pop)), H, Y)
    assert ok
    a = a.merge(rule_effects(met)[["method", "rule", "mean_diff"]].rename(columns={"mean_diff": name}),
                on=["method", "rule"])
for c in ["main", *LARGE]:
    a[c] = a[c] * 100
a.to_csv(RC_DIR / "a_drop_large_customers.csv", index=False)
print("(a) 완료", flush=True)

# ---------------- (b) 2,000회 부트스트랩 + Holm ----------------
boot = pd.read_parquet(OUT / "bootstrap_more" / "boot_capture_B2000.parquet")
n_rep = boot["rep"].nunique()
wide = boot.pivot_table(index=["rep", "method"], columns=SWITCH_ORDER, values="capture")
effb = []
for sw, lo, hi in COMPS:
    j = SWITCH_ORDER.index(sw)
    cols_lo = [c for c in wide.columns if c[j] == lo]
    cols_hi = [tuple(hi if i == j else x for i, x in enumerate(c)) for c in cols_lo]
    d = wide[cols_hi].values - wide[cols_lo].values
    effb.append(pd.DataFrame({"rep": wide.index.get_level_values(0), "method": wide.index.get_level_values(1),
                              "rule": f"{sw} {lo}→{hi}", "eff": d.mean(axis=1)}))
effb = pd.concat(effb)


def holm(p):
    p = np.asarray(p, float)
    o = np.argsort(p)
    adj = np.empty_like(p)
    run = 0.0
    for r, i in enumerate(o):
        run = max(run, min(1.0, (len(p) - r) * p[i]))
        adj[i] = run
    return adj


rows = []
for (m, rule), g in effb.groupby(["method", "rule"]):
    e = g["eff"].values
    structural = bool(np.all(e == 0))
    rows.append({"method": m, "rule": rule, "structural_zero": structural,
                 "lo95": np.quantile(e, 0.025) * 100, "hi95": np.quantile(e, 0.975) * 100,
                 "lo90": np.quantile(e, 0.05) * 100, "hi90": np.quantile(e, 0.95) * 100,
                 "p_tost": max(np.mean(e <= -DELTA), np.mean(e >= DELTA)),
                 "p_zero": 1.0 if structural else min(1.0, 2 * min(np.mean(e <= 0), np.mean(e >= 0)))})
b = eff_main.merge(pd.DataFrame(rows), on=["method", "rule"])
b["main"] *= 100
b["eq1_90ci"] = (b["lo90"] > -1) & (b["hi90"] < 1)
for col in ["p_tost", "p_zero"]:
    b[f"{col}_holm30"] = holm(b[col])
    ns = ~b["structural_zero"]
    b[f"{col}_holm_ns"] = np.nan
    b.loc[ns, f"{col}_holm_ns"] = holm(b.loc[ns, col])
b["eq1_holm30"] = b["p_tost_holm30"] < 0.05
b["eq1_holm_ns"] = b["structural_zero"] | (b["p_tost_holm_ns"] < 0.05)
b["excl0_holm30"] = b["p_zero_holm30"] < 0.05
b["excl0_holm_ns"] = (~b["structural_zero"]) & (b["p_zero_holm_ns"] < 0.05)
b.to_csv(RC_DIR / "b_holm_B2000.csv", index=False)
# 시나리오 × 방법 포착률 95% 구간 (표 1·표 7의 표본 구간 폭을 2,000회로 바꾸는 데 씀)
sci = boot.groupby(["scenario", "method"])["capture"].quantile([0.025, 0.975]).unstack()
sci.columns = ["capture_lo", "capture_hi"]
sci.reset_index().assign(reps=n_rep).to_csv(RC_DIR / "b_scenario_capture_ci_B2000.csv", index=False)
print("(b) 완료", flush=True)

# ---------------- (h) 취소 매칭 방식 민감도 ----------------
con = duckdb.connect()
con.execute(f"CREATE VIEW raw AS SELECT * FROM read_parquet('{(OUT / 'raw.parquet').as_posix()}')")
first_sheet = con.execute("SELECT sheet FROM raw GROUP BY sheet ORDER BY MIN(invoice_date) LIMIT 1").fetchone()[0]
con.execute(f"""CREATE TABLE train0 AS SELECT * FROM raw
    WHERE NOT (sheet = '{first_sheet}' AND invoice_date >= '2010-12-01')
      AND {rc.COMMON_FILTER}
      AND invoice_date >= '{rc.TRAIN_START}' AND invoice_date < '{rc.TRAIN_END}'""")
DUP_COLS = ["invoice", "stock_code", "description", "quantity", "invoice_date", "price", "customer_id", "country"]


def stage_s4(level):  # 05와 같음
    if level == "keep":
        return "SELECT * FROM train0"
    part = ", ".join(DUP_COLS)
    return f"""SELECT * EXCLUDE (rn) FROM (
        SELECT *, ROW_NUMBER() OVER (PARTITION BY {part} ORDER BY line_id) AS rn FROM train0) WHERE rn = 1"""


def pre_s1(s2, s3, s4):  # 05와 같음
    q = f"SELECT * FROM ({stage_s4(s4)})"
    if s2 == "exclude":
        q += f" WHERE NOT {rc.non_product_sql('stock_code')}"
    qty = rc.s3_cap_sql("quantity", cap=(s3 == "cap"), value=rc.QTY_CAP)
    q = f"""SELECT line_id, invoice, stock_code, description, CAST({qty} AS BIGINT) AS quantity,
                   invoice_date, price, customer_id FROM ({q}) ORDER BY line_id"""
    df = con.execute(q).df()
    df["is_cancel"] = df["invoice"].str.startswith("C")
    return df


def match_variant(df, variant):
    """cleaning.match_cancels와 같은 절차에 변형 하나를 적용. variant = main·fifo·noprice·nodeduct."""
    buy = df[~df["is_cancel"]].sort_values(["invoice_date", "line_id"]).copy()
    can = df[df["is_cancel"]].sort_values(["invoice_date", "line_id"])
    groups = {k: list(v) for k, v in buy.groupby(["customer_id", "stock_code"], sort=False).groups.items()}
    rem = buy["quantity"].astype("int64").to_dict()
    bdate = buy["invoice_date"].to_dict()
    bprice = buy["price"].round(6).to_dict()
    bprice_raw = buy["price"].to_dict()
    log = []
    for c in can.to_dict("records"):
        need = -int(c["quantity"])
        cand = [i for i in groups.get((c["customer_id"], c["stock_code"]), []) if bdate[i] <= c["invoice_date"]]
        if variant != "fifo":
            cand.reverse()
        p = round(float(c["price"]), 6)
        hit = next((i for i in cand if rem[i] == need and (variant == "noprice" or bprice[i] == p)), None)
        mq, ma = 0, 0.0
        if need > 0 and hit is not None:
            rem[hit] = 0
            stage, mq, ma = "1_exact", need, need * bprice_raw[hit]
        elif variant == "nodeduct":
            stage = "3_unmatched"
        else:
            left = need
            for i in cand:
                if left == 0:
                    break
                take = min(rem[i], left)
                if take > 0:
                    rem[i] -= take
                    left -= take
                    mq += take
                    ma += take * bprice_raw[i]
            stage = "2_deduct" if mq > 0 else "3_unmatched"
        log.append({"stage": stage, "cancel_qty": need, "matched_qty": mq, "matched_amount": ma,
                    "cancel_amount": need * float(c["price"])})
    buy["quantity"] = pd.Series(rem)
    out = buy[buy["quantity"] > 0].copy()
    out["amount"] = out["quantity"] * out["price"]
    out["purchase_date"] = out["invoice_date"].dt.normalize()
    return out, pd.DataFrame(log)


def customer_days(out, sid):  # 05와 같음 (match는 취소 행이 남지 않으므로 모든 남은 행이 구매 행)
    cd = out.groupby(["customer_id", "purchase_date"]).agg(net_amount=("amount", "sum")).reset_index()
    pdays = out[out["quantity"] > 0][["customer_id", "purchase_date"]].drop_duplicates()
    pdays["is_purchase_day"] = True
    cd = cd.merge(pdays, how="left", on=["customer_id", "purchase_date"])
    cd["is_purchase_day"] = cd["is_purchase_day"].fillna(False).astype(bool)
    cd.insert(0, "scenario", sid)
    return cd


match_sids = {tuple(parse(s)[k] for k in ["S2", "S3", "S4"]): s for s in SIDS if parse(s)["S1"] == "match"}
pre = {key: pre_s1(*key) for key in itertools.product(rc.SWITCHES["S2"], rc.SWITCHES["S3"], rc.SWITCHES["S4"])}
h = eff_main.copy()
h["main"] *= 100
logsum = []
for variant in ["main", "fifo", "noprice", "nodeduct"]:
    cds = []
    for key, sid in match_sids.items():
        out, log = match_variant(pre[key], variant)
        cds.append(customer_days(out, sid))
        logsum.append(log.groupby("stage").agg(lines=("stage", "size"), matched_qty=("matched_qty", "sum"),
                                               matched_amount=("matched_amount", "sum")).reset_index()
                      .assign(variant=variant, scenario=sid))
    cdv = pd.concat(cds)
    if variant == "main":  # 05를 그대로 재현하는지 확인
        ref = CD[CD["scenario"].isin(match_sids.values())].sort_values(["scenario", "customer_id", "purchase_date"])
        got = cdv.sort_values(["scenario", "customer_id", "purchase_date"])
        assert len(ref) == len(got) and np.allclose(ref["net_amount"].values, got["net_amount"].values), "05 재현 실패"
        continue
    fv = dict(FEATS)
    fv.update(feats_from_cd(cdv))
    met, ok = run_population(fv, U, rc.K_TARGET, H, Y)
    assert ok
    h = h.merge(rule_effects(met)[["method", "rule", "mean_diff"]].rename(columns={"mean_diff": variant}),
                on=["method", "rule"])
    h[variant] *= 100
    print(f"(h) {variant} 완료", flush=True)
h.to_csv(RC_DIR / "h_cancel_matching.csv", index=False)
pd.concat(logsum).to_csv(RC_DIR / "h_match_log_summary.csv", index=False)


# ---------------- 요약 ----------------
def md(df, cols):
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df[cols].iterrows():
        lines.append("| " + " | ".join(f"{v:.2f}" if isinstance(v, float) else str(v) for v in r) + " |")
    return "\n".join(lines)


def n_within(df, col, lim=1.0):
    return int((df[col].abs() < lim).sum())


rep = ["# 심사 의견 대응 점검 (code/41, 탐색적·민감도, D42)", "",
       "결과 산출 뒤 외부 심사 의견을 보고 추가한 분석. 주 분석 결과는 바꾸지 않음. 단위 %p.", "",
       "## (a) 평가기간 매출 3위·4위 고객 제외 (점추정)", "",
       f"|효과| < 1%p인 효과 수: 주 분석 {n_within(a, 'main')}/30, "
       + ", ".join(f"{k} {n_within(a, k)}/30" for k in LARGE), "",
       md(a, ["method", "rule", "main", *LARGE]), "",
       f"## (b) 부트스트랩 {n_rep}회 + Holm 보정", "",
       f"- 90% 구간 기준 ±1%p 동등: {int(b['eq1_90ci'].sum())}/30",
       f"- Holm(30개) 보정 TOST 동등: {int(b['eq1_holm30'].sum())}/30, "
       f"설계상 0 제외 Holm: {int(b['eq1_holm_ns'].sum())}/30 (설계상 0 {int(b['structural_zero'].sum())}개 포함)",
       f"- 95% 구간이 0 밖: {int(((b['lo95'] > 0) | (b['hi95'] < 0)).sum())}/30, "
       f"Holm(30개) 보정 뒤 0 기각: {int(b['excl0_holm30'].sum())}/30, 설계상 0 제외 Holm: {int(b['excl0_holm_ns'].sum())}/30", "",
       md(b, ["method", "rule", "main", "lo90", "hi90", "p_tost", "p_tost_holm_ns", "lo95", "hi95", "p_zero",
              "p_zero_holm_ns"]), "",
       "## (h) 취소 매칭 방식 변형 (점추정)", "",
       f"|효과| < 1%p인 효과 수: 주 분석 {n_within(h, 'main')}/30, "
       + ", ".join(f"{k} {n_within(h, k)}/30" for k in ["fifo", "noprice", "nodeduct"]), "",
       md(h, ["method", "rule", "main", "fifo", "noprice", "nodeduct"]),
       "", "### 변형별 매칭 단계 (8개 match 시나리오 합)", "",
       md(pd.concat(logsum).groupby(["variant", "stage"])[["lines", "matched_qty", "matched_amount"]].sum()
          .reset_index().astype({"lines": int, "matched_qty": int}), ["variant", "stage", "lines", "matched_qty", "matched_amount"]),
       ""]
(RC_DIR / "report.md").write_text("\n".join(rep), encoding="utf-8")
print("\n".join(rep))
