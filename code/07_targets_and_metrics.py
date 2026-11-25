"""평가 실적 Y, 24개 시나리오 × 5개 방법 타깃 선정(상위 10%), Jaccard·포착률 (프로포절 4.3~4.4, 수정 기록 D5·D6·D8)

실행: python code/07_targets_and_metrics.py   (먼저 05_make_scenarios.py 실행)
입력: output/raw.parquet, output/scenarios/customer_days.parquet
결과:
  output/eval/eval_y.parquet        고객별 평가 실적 Y (주 참조 규칙, 강건성 참조 2개, 30·90일, 평가기간 구매일 수)
  output/eval/scores.parquet        시나리오 × 방법 × 고객 점수·순위
  output/eval/bgnbd_fits.csv        BG/NBD 적합 결과 (입력이 같은 시나리오는 재사용)
  output/metrics.csv                시나리오 × 방법 × 모집단(U, U') 지표
  output/metrics_report.md          요약 표와 점검 결과

평가 실적 Y (모든 시나리오 공통, 한 번만 계산)
  주 참조: 0단계 → 중복 유지 → 비상품 제외 → 수량 상한 없음 → 평가기간 주문에 매칭된 취소만 차감 (기준 시나리오와 같은 규칙)
  경계 취소(평가기간 취소 중 평가기간 원주문이 없고 학습기간에 같은 고객·상품 구매가 있는 것)는 차감하지 않고 따로 집계
  강건성 R2: 중복 제거 뒤 같은 방식, R3: 평가기간 취소를 기록일 기준으로 모두 차감(부호 합산)
  30·90일: 평가 시작부터 30·90일 안의 행만으로 같은 주 참조 규칙을 다시 적용
"""
import hashlib
import math
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bgnbd  # noqa: E402
import rules_config as rc  # noqa: E402
from cleaning import match_cancels  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
EV = OUT / "eval"
EV.mkdir(exist_ok=True)
METHODS = ["past_sales", "purchase_days", "rfm", "bgnbd", "bgnbd_spend"]
DUP_COLS = ["invoice", "stock_code", "description", "quantity", "invoice_date", "price", "customer_id", "country"]
REF = pd.Timestamp(rc.REF_DATE)
EVAL_START = pd.Timestamp(rc.TRAIN_END)

con = duckdb.connect()
con.execute(f"CREATE VIEW raw AS SELECT * FROM read_parquet('{(OUT / 'raw.parquet').as_posix()}')")
first_sheet = con.execute("SELECT sheet FROM raw GROUP BY sheet ORDER BY MIN(invoice_date) LIMIT 1").fetchone()[0]
step0 = f"NOT (sheet = '{first_sheet}' AND invoice_date >= '2010-12-01') AND {rc.COMMON_FILTER}"


def tie_hash(cid) -> int:
    return int(hashlib.sha256(f"{rc.TIE_SEED}:{int(cid)}".encode()).hexdigest()[:15], 16)


# ---------------- 고객 집합 U, U' ----------------
U = con.execute(f"""SELECT DISTINCT customer_id FROM raw WHERE {step0}
                    AND invoice_date >= '{rc.TRAIN_START}' AND invoice_date < '{rc.TRAIN_END}'""").df()["customer_id"]
U_buy = con.execute(f"""SELECT DISTINCT customer_id FROM raw WHERE {step0} AND NOT starts_with(invoice, 'C')
                    AND invoice_date >= '{rc.TRAIN_START}' AND invoice_date < '{rc.TRAIN_END}'""").df()["customer_id"]
U = pd.Index(sorted(U)); U_buy = pd.Index(sorted(U_buy))
assert len(U) == rc.N_CUSTOMERS and math.ceil(0.1 * len(U)) == rc.K_TARGET
assert (len(U_buy), math.ceil(0.1 * len(U_buy))) == rc.SENSITIVITY_U_PURCHASERS
POPS = {"U": (U, rc.K_TARGET), "U_purchasers": (U_buy, rc.SENSITIVITY_U_PURCHASERS[1])}
H = pd.Series([tie_hash(c) for c in U], index=U)


# ---------------- 평가 실적 Y ----------------
def eval_rows(end: str, dedup: bool = False) -> pd.DataFrame:
    base = f"SELECT * FROM raw WHERE {step0} AND invoice_date >= '{rc.TRAIN_END}' AND invoice_date < '{end}'"
    if dedup:
        base = f"""SELECT * EXCLUDE (rn) FROM (SELECT *, ROW_NUMBER() OVER (PARTITION BY {', '.join(DUP_COLS)}
                   ORDER BY line_id) AS rn FROM ({base})) WHERE rn = 1"""
    df = con.execute(f"""SELECT line_id, invoice, stock_code, quantity, quantity AS orig_quantity, invoice_date, price,
                         customer_id FROM ({base}) WHERE NOT {rc.non_product_sql('stock_code')} ORDER BY line_id""").df()
    df["is_cancel"] = df["invoice"].str.startswith("C")
    return df


def y_matched(df):
    buy, log = match_cancels(df)
    buy["amt"] = buy["remaining"] * buy["price"]
    return buy, log


ev = eval_rows(rc.EVAL_END)
buy, elog = y_matched(ev)
Y = buy.groupby("customer_id")["amt"].sum()
eval_days = buy[buy["remaining"] > 0].assign(d=lambda d: d["invoice_date"].dt.normalize()) \
    .groupby("customer_id")["d"].nunique()
gross_eval = buy.groupby("customer_id").apply(lambda g: (g["quantity"] * g["price"]).sum())
# 경계 취소: 평가기간 원주문과 매칭되지 않은 취소 수량 중, 같은 고객·상품의 학습기간 구매가 있는 것
train_pairs = set(map(tuple, con.execute(f"""SELECT DISTINCT customer_id, stock_code FROM raw WHERE {step0}
    AND NOT starts_with(invoice, 'C') AND invoice_date >= '{rc.TRAIN_START}' AND invoice_date < '{rc.TRAIN_END}'""").fetchall()))
um = elog[elog["unmatched_qty"] > 0]
bnd = um[[(c, s) in train_pairs for c, s in zip(um["customer_id"], um["stock_code"])]]
boundary = {"rows": len(bnd), "qty": int(bnd["unmatched_qty"].sum()), "amount": float(bnd["unmatched_amount"].sum()),
            "customers": bnd["customer_id"].nunique()}
other_unmatched = {"rows": len(um) - len(bnd), "amount": float(um["unmatched_amount"].sum() - bnd["unmatched_amount"].sum())}

ev2 = eval_rows(rc.EVAL_END, dedup=True)
Y_R2 = y_matched(ev2)[0].groupby("customer_id")["amt"].sum()
Y_R3 = (ev["quantity"] * ev["price"]).groupby(ev["customer_id"]).sum()
Y30 = y_matched(eval_rows(str((EVAL_START + pd.Timedelta(days=30)).date())))[0].groupby("customer_id")["amt"].sum()
Y90 = y_matched(eval_rows(str((EVAL_START + pd.Timedelta(days=90)).date())))[0].groupby("customer_id")["amt"].sum()
company_total = float(Y.sum())  # ID가 있는 모든 고객(학습기간 신규 아닌 고객 + 평가기간 신규 고객)

ydf = pd.DataFrame(index=U)
for name, s in [("Y", Y), ("Y_R2_dedup", Y_R2), ("Y_R3_signed", Y_R3), ("Y_30d", Y30), ("Y_90d", Y90),
                ("eval_purchase_days", eval_days), ("eval_gross", gross_eval)]:
    ydf[name] = s.reindex(U).fillna(0)
ydf.index.name = "customer_id"
ydf.reset_index().to_parquet(EV / "eval_y.parquet", index=False)


# ---------------- 시나리오별 특징과 점수 ----------------
cd = pd.read_parquet(OUT / "scenarios" / "customer_days.parquet")
scenarios = sorted(cd["scenario"].unique())
base_sid = [s for s in scenarios if s.endswith(f"S1-{rc.BASELINE['S1']}_S2-{rc.BASELINE['S2']}_S3-{rc.BASELINE['S3']}_S4-{rc.BASELINE['S4']}")][0]


def quintile(values: pd.Series) -> pd.Series:
    """D5: (값, ID 해시) 오름차순 정렬 뒤 순위로 5등분 → 1~5 (값이 클수록 높은 점수)."""
    order = pd.DataFrame({"v": values, "h": H.reindex(values.index)}).sort_values(["v", "h"]).index
    n = len(order)
    return pd.Series(np.floor(5 * np.arange(n) / n).astype(int) + 1, index=order).reindex(values.index)


fit_cache, fit_rows, score_frames = {}, [], []
for sid in scenarios:
    d = cd[cd["scenario"] == sid]
    pdays = d[d["is_purchase_day"]]
    g = pdays.groupby("customer_id")["purchase_date"].agg(["min", "max", "count"])
    feat = pd.DataFrame(index=U)
    feat["F"] = g["count"].reindex(U).fillna(0).astype(int)
    feat["M"] = d.groupby("customer_id")["net_amount"].sum().reindex(U).fillna(0.0)
    act = feat["F"] > 0
    feat.loc[act, "recency_days"] = (REF - g["max"]).dt.days.reindex(U[act]).values
    feat.loc[act, "x"] = feat.loc[act, "F"] - 1
    feat.loc[act, "tx"] = ((g["max"] - g["min"]).dt.days / 7).reindex(U[act]).values
    feat.loc[act, "T"] = ((REF - g["min"]).dt.days / 7).reindex(U[act]).values

    a = feat[act]
    key = hashlib.sha256(pd.util.hash_pandas_object(a[["x", "tx", "T"]]).values.tobytes()
                         + a.index.values.tobytes()).hexdigest()[:16]
    if key not in fit_cache:
        fit_cache[key] = bgnbd.fit(a["x"].values, a["tx"].values, a["T"].values)
    f = fit_cache[key]
    fit_rows.append({"scenario": sid, "input_key": key, "n_fit": int(act.sum()), "converged": f["converged"],
                     "attempts": f["attempts"], "r": f["params"][0], "alpha": f["params"][1],
                     "a": f["params"][2], "b": f["params"][3], "loglik": f["ll"]})
    E = pd.Series(0.0, index=U)
    if f["converged"]:
        E[act] = bgnbd.expected(f["params"], rc.EVAL_WEEKS, a["x"].values, a["tx"].values, a["T"].values)

    sc = pd.DataFrame(index=U)
    sc["past_sales"] = feat["M"]
    sc["purchase_days"] = feat["F"].astype(float)
    rq = quintile(-a["recency_days"]); fq = quintile(a["F"].astype(float)); mq = quintile(a["M"])
    mq[a["M"] < 0] = 1  # 순매출 음수 고객은 M 최하위 분위
    sc["rfm"] = (rq + fq + mq).reindex(U).astype(float)
    sc["bgnbd"] = E
    sc["bgnbd_spend"] = E * (feat["M"] / feat["F"].where(act))
    for m in METHODS:
        sc.loc[~act, m] = np.nan  # 유효 구매일이 없는 고객은 최하위
    sc["active"] = act
    sc["scenario"] = sid
    score_frames.append(sc.reset_index().rename(columns={"index": "customer_id"}))

scores = pd.concat(score_frames, ignore_index=True)
pd.DataFrame(fit_rows).to_csv(EV / "bgnbd_fits.csv", index=False)


def select(sc: pd.DataFrame, method: str, pop: pd.Index, k: int) -> list:
    s = sc.set_index("customer_id").loc[pop]
    o = pd.DataFrame({"act": s["active"].astype(int), "v": s[method].fillna(-np.inf), "h": H.reindex(pop)})
    o = o.sort_values(["act", "v", "h"], ascending=[False, False, True])
    return list(o.index[:k])


rank_rows, sel = [], {}
for (sid), sc in scores.groupby("scenario"):
    for m in METHODS:
        for pname, (pop, k) in POPS.items():
            sel[(sid, m, pname)] = select(sc, m, pop, k)
            rank_rows += [{"scenario": sid, "method": m, "population": pname, "rank": i + 1, "customer_id": c}
                          for i, c in enumerate(sel[(sid, m, pname)])]
pd.DataFrame(rank_rows).to_parquet(EV / "targets.parquet", index=False)
scores.to_parquet(EV / "scores.parquet", index=False)

# ---------------- 지표 ----------------
truth = {}
for pname, (pop, k) in POPS.items():
    o = pd.DataFrame({"y": ydf.loc[pop, "Y"], "h": H.reindex(pop)}).sort_values(["y", "h"], ascending=[False, True])
    truth[pname] = set(o.index[:k])

rows = []
for (sid, m, pname), A in sel.items():
    pop, k = POPS[pname]
    yA = ydf.loc[A]; yU = ydf.loc[pop]
    B = set(sel[(base_sid, m, pname)]); As = set(A)
    inter = len(As & B)
    parts = sid.split("_")
    rows.append({
        "scenario": sid, "S1": parts[1][3:], "S2": parts[2][3:], "S3": parts[3][3:], "S4": parts[4][3:],
        "method": m, "population": pname, "k": k,
        "capture": yA["Y"].sum() / yU["Y"].sum(),
        "jaccard_vs_baseline": inter / len(As | B), "replace_rate": 1 - inter / k,
        "precision_at_10": len(As & truth[pname]) / k,
        "capture_R2_dedup": yA["Y_R2_dedup"].sum() / yU["Y_R2_dedup"].sum(),
        "capture_R3_signed": yA["Y_R3_signed"].sum() / yU["Y_R3_signed"].sum(),
        "capture_30d": yA["Y_30d"].sum() / yU["Y_30d"].sum(),
        "capture_90d": yA["Y_90d"].sum() / yU["Y_90d"].sum(),
        "share_company_total": yA["Y"].sum() / company_total,
        "target_Y": yA["Y"].sum(), "target_eval_purchase_days": yA["eval_purchase_days"].sum(),
        "U_Y": yU["Y"].sum(),
    })
met = pd.DataFrame(rows).sort_values(["population", "method", "scenario"])
met.to_csv(OUT / "metrics.csv", index=False)

# ---------------- 점검 ----------------
checks = []


def check(name, ok, detail=""):
    checks.append((name, "PASS" if ok else "FAIL", detail))


fits = pd.DataFrame(fit_rows)
check("BG/NBD 모든 시나리오 수렴", bool(fits["converged"].all()),
      f"고유 입력 {fits['input_key'].nunique()}개, 재시도 {int((fits['attempts'] > 1).sum())}회")
check("모든 명단 크기 = k, 중복 없음", all(len(set(A)) == POPS[p][1] for (s, m, p), A in sel.items()))
check("모든 명단 ⊆ 모집단", all(set(A).issubset(set(POPS[p][0])) for (s, m, p), A in sel.items()))
check("기준 시나리오 Jaccard = 1", bool((met.loc[met["scenario"] == base_sid, "jaccard_vs_baseline"] == 1).all()))
check("Y는 음수 없음 (주 참조, 매칭 차감만)", bool((ydf["Y"] >= -1e-9).all()),
      f"Y_R3 음수 고객 {int((ydf['Y_R3_signed'] < 0).sum())}명")
# 사전 예측 점검: 구매일 수·BG/NBD 명단이 S4, S3에 대해 (a)·(b)에서 바뀌지 않음 (Jaccard = 1)
pr = []
for m in ["purchase_days", "bgnbd"]:
    for sw, (lo, hi) in {"S4": ("keep", "drop"), "S3": ("none", "cap")}.items():
        for s1 in rc.SWITCHES["S1"]:
            jj = []
            for s_lo in [s for s in scenarios if f"S1-{s1}_" in s and f"{sw}-{lo}" in s]:
                s_hi = s_lo.replace(f"{sw}-{lo}", f"{sw}-{hi}").split("_", 1)[1]
                s_hi = [s for s in scenarios if s.endswith(s_hi)][0]
                A1, A2 = set(sel[(s_lo, m, "U")]), set(sel[(s_hi, m, "U")])
                jj.append(len(A1 & A2) / len(A1 | A2))
            pr.append({"방법": m, "스위치": sw, "S1": s1, "최소 Jaccard": min(jj), "평균 Jaccard": np.mean(jj)})
pred = pd.DataFrame(pr)
check("예측: S1 (a)·(b)에서 S4·S3를 바꿔도 구매일 수·BG/NBD 명단 Jaccard = 1",
      bool((pred.loc[pred["S1"] != "match", "최소 Jaccard"] == 1).all()))


def md(df):
    out = ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * len(df.columns)]
    for r in df.itertuples(index=False):
        out.append("| " + " | ".join(f"{v:,.3f}" if isinstance(v, float) else str(v) for v in r) + " |")
    return out


U_ = met[met["population"] == "U"]
piv_c = U_.pivot(index="scenario", columns="method", values="capture")[METHODS].reset_index()
piv_j = U_.pivot(index="scenario", columns="method", values="jaccard_vs_baseline")[METHODS].reset_index()
eff = []
for m in METHODS:
    mm = U_[U_["method"] == m].set_index("scenario")
    for sw, (lo, hi) in {"S2": ("include", "exclude"), "S3": ("none", "cap"), "S4": ("keep", "drop")}.items():
        lo_s = mm[mm[sw] == lo].copy(); hi_s = mm[mm[sw] == hi]
        lo_s["pair"] = lo_s.index.map(lambda s: s.split("_", 1)[1].replace(f"{sw}-{lo}", f"{sw}-{hi}"))
        hi_map = {s.split("_", 1)[1]: s for s in hi_s.index}
        dif = [hi_s.loc[hi_map[p], "capture"] - lo_s.loc[i, "capture"] for i, p in zip(lo_s.index, lo_s["pair"])]
        eff.append({"방법": m, "규칙": f"{sw} {lo}→{hi}", "쌍": len(dif), "포착률 차이 평균(%p)": np.mean(dif) * 100,
                    "최소": np.min(dif) * 100, "최대": np.max(dif) * 100})
    for lo, hi in [("delete", "match"), ("signed", "match"), ("delete", "signed")]:
        lo_s = mm[mm["S1"] == lo]; hi_s = mm[mm["S1"] == hi]
        hi_map = {s.split("_", 2)[2]: s for s in hi_s.index}
        dif = [hi_s.loc[hi_map[s.split("_", 2)[2]], "capture"] - lo_s.loc[s, "capture"] for s in lo_s.index]
        eff.append({"방법": m, "규칙": f"S1 {lo}→{hi}", "쌍": len(dif), "포착률 차이 평균(%p)": np.mean(dif) * 100,
                    "최소": np.min(dif) * 100, "최대": np.max(dif) * 100})
eff = pd.DataFrame(eff)
sens = met[met["scenario"] == base_sid].pivot(index="method", columns="population", values="capture").reindex(METHODS).reset_index()
rng_tab = met.groupby(["population", "method"])["capture"].agg(["min", "median", "max"]).reset_index()

lines = ["# 타깃 선정과 평가 지표 (24개 시나리오 × 5개 방법)", "",
         f"- U = {len(U):,}명, k = {rc.K_TARGET}; 민감도 U' = {len(U_buy):,}명, k = {rc.SENSITIVITY_U_PURCHASERS[1]}",
         f"- 기준 시나리오: {base_sid}",
         f"- 평가 실적 Y (주 참조) 합: U {ydf['Y'].sum():,.2f}, ID 있는 전체 고객 {company_total:,.2f} (U 비중 {ydf['Y'].sum() / company_total * 100:.1f}%)",
         f"- U 평가기간 총상품매출 {ydf['eval_gross'].sum():,.2f}, 매칭 차감 {ydf['eval_gross'].sum() - ydf['Y'].sum():,.2f}, "
         f"평가기간 구매가 없는 U 고객 {int((ydf['eval_purchase_days'] == 0).sum()):,}명",
         f"- 경계 취소(차감하지 않음): {boundary['rows']:,}행, 수량 {boundary['qty']:,}, 금액 {boundary['amount']:,.2f}, 고객 {boundary['customers']:,}명. "
         f"그 밖의 미매칭 취소 {other_unmatched['rows']:,}행, {other_unmatched['amount']:,.2f}",
         f"- 점검: {sum(c[1] == 'PASS' for c in checks)}/{len(checks)} PASS", "",
         "## 점검", "", "| 항목 | 결과 | 내용 |", "|---|---|---|"] + [f"| {a} | {b} | {c} |" for a, b, c in checks]
lines += ["", "## 사전 예측 점검 (구매일 수·BG/NBD, 모집단 U)", ""] + md(pred)
lines += ["", "## 포착률 범위 (24개 시나리오)", ""] + md(rng_tab)
lines += ["", "## 규칙 효과: 한 규칙만 다른 쌍의 포착률 차이 (U)", ""] + md(eff)
lines += ["", "## 포착률 (U)", ""] + md(piv_c)
lines += ["", "## 기준 시나리오 대비 Jaccard (U)", ""] + md(piv_j)
lines += ["", "## 민감도: 기준 시나리오 포착률, U와 U' (취소만 있는 68명 제외)", ""] + md(sens)
lines += ["", "부트스트랩 신뢰구간, 분해 회귀, 사양 곡선, 나머지 민감도 분석은 다음 단계 코드에서 계산한다."]
(OUT / "metrics_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
