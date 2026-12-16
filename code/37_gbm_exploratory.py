"""37. 머신러닝 선정 방법 1종(GBM) 탐색적 추가 분석 (2026-12-15 지도교수 피드백, 수정 기록 D40, 결과를 본 뒤 추가 = 탐색적)

사전 고정한 5개 방법(과거 매출·구매일 수·RFM·BG/NBD·BG/NBD×지출)은 주 분석으로 그대로 두고, 그래디언트 부스팅
회귀(GBM, scikit-learn HistGradientBoostingRegressor) 1종을 같은 24개 정제 시나리오·같은 U·같은 k·같은 Y로 평가한다.

누수 차단(평가기간 정보는 모델 학습·점수에 전혀 쓰지 않음)
  학습 쌍은 학습기간(2009-12-01 ~ 2010-11-30) 안에서만 만든다.
    특징 창 A: 2009-12-01 ~ 2010-05-31 → 목표: 2010-06-01 ~ 2010-11-30 순매출(같은 시나리오 정제, 음수는 0)
  점수: 같은 모델을 특징 창 B(2010-06-01 ~ 2010-11-30, 기준일 2010-11-30)에 적용한 예측 매출
  창 A는 창 끝(2010-05-31)까지의 행만으로 시나리오 정제를 다시 한다. 매칭 차감(S1 match)에서 뒤 6개월의 취소가
  앞 6개월 주문을 깎으면 목표 창 정보가 특징에 새므로, 학습기간 전체로 정제한 자료(customer_days)를 잘라 쓰지 않는다.
  목표 창은 그 창 안의 행만으로 정제한다(평가 실적 Y가 평가기간 안에서만 매칭 차감하는 것과 같은 방식).
  창 B 특징은 다른 5개 방법과 같은 학습기간 전체 정제 자료(customer_days)의 뒤 6개월을 쓴다(기준일까지의 정보만 있음).
  delete·signed는 두 방식이 같고, match는 1단계 정확 매칭 상대가 앞 6개월에 있는 취소 때문에 일부 고객-날이 다르다(보고).
모델 설정(결과를 보며 조정하지 않음, 한 번 정함): loss = poisson(매출 수준 예측), learning_rate 0.05, max_iter 200,
  max_leaf_nodes 15, min_samples_leaf 40, l2_regularization 1.0, early_stopping 끔(무작위성 없음), random_state = TIE_SEED.
  민감도: loss = squared_error로 log(1 + 목표)를 학습.
선정: 다른 방법과 같은 규칙(학습기간 유효 구매일이 없는 고객은 최하위, 동점은 ID 해시)으로 상위 k = 434명.
지표: 포착률, 적중률(precision@10%), 기준 시나리오 대비 Jaccard. 규칙 효과는 08과 같은 쌍 비교 평균.
부트스트랩: 08과 같은 고객 단위 대응 부트스트랩(같은 시드로 같은 표본), 복제마다 24개 시나리오의 GBM을 다시 학습.
  규칙 효과 95%·90% 구간과 동등성(Δ = 0.5, 1, 2%p; TOST·95% 구간 기준)을 24와 같은 방식으로 판정.

실행: python code/37_gbm_exploratory.py [부트스트랩 횟수, 기본 200]   (먼저 05, 07 실행; scikit-learn 필요)
입력: output/raw.parquet, output/scenarios/customer_days.parquet, output/eval/eval_y.parquet, output/metrics.csv
결과: output/gbm/gbm_metrics.csv          시나리오 × 모델(주·민감도) 포착률·적중률·Jaccard
      output/gbm/gbm_rule_effects.csv     규칙 효과, 95%·90% 구간, 동등성 판정
      output/gbm/gbm_compare.csv          기준 시나리오·24개 범위에서 5개 방법과 GBM 비교
      output/gbm/gbm_vs_methods_base.csv  기준 시나리오에서 GBM − 5개 방법 포착률 차이(대응 부트스트랩 구간)
      output/gbm/gbm_importance.csv       기준 시나리오 특징 중요도(순열, 학습 쌍 기준)
      output/gbm/gbm_report.md            요약과 점검
      output/gbm/gbm_boot.parquet         복제별 포착률 (git 제외)
"""
import hashlib
import itertools
import os
import sys

for _v in ["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"]:
    os.environ.setdefault(_v, "1")
import time
from multiprocessing import Pool
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.inspection import permutation_importance

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rules_config as rc  # noqa: E402
from cleaning import match_cancels  # noqa: E402
from targeting import features, select, tie_hash  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
GD = OUT / "gbm"
GD.mkdir(exist_ok=True)
B = int(sys.argv[1]) if len(sys.argv) > 1 else 200
SWITCH_ORDER = ["S1", "S2", "S3", "S4"]
DUP_COLS = ["invoice", "stock_code", "description", "quantity", "invoice_date", "price", "customer_id", "country"]

A_START, SPLIT, B_END = pd.Timestamp(rc.TRAIN_START), pd.Timestamp("2010-06-01"), pd.Timestamp(rc.TRAIN_END)
REF_A, REF_B = SPLIT - pd.Timedelta(days=1), pd.Timestamp(rc.REF_DATE)
assert REF_B == B_END - pd.Timedelta(days=1)

PARAMS = dict(learning_rate=0.05, max_iter=200, max_leaf_nodes=15, min_samples_leaf=40, l2_regularization=1.0,
              early_stopping=False, random_state=rc.TIE_SEED)
MODELS = {"gbm": "poisson", "gbm_log": "log_squared"}   # 주 / 민감도
FEATS = ["F", "M", "recency", "age", "F90", "M90", "F30", "M30", "max_day", "mean_day", "neg_amt", "rows_days"]


# ---------------- 창별 시나리오 정제 (05와 같은 규칙, 날짜 범위만 창으로) ----------------
con = duckdb.connect()
con.execute(f"CREATE VIEW raw AS SELECT * FROM read_parquet('{(OUT / 'raw.parquet').as_posix()}')")
first_sheet = con.execute("SELECT sheet FROM raw GROUP BY sheet ORDER BY MIN(invoice_date) LIMIT 1").fetchone()[0]
STEP0 = f"NOT (sheet = '{first_sheet}' AND invoice_date >= '2010-12-01') AND {rc.COMMON_FILTER}"


def window_rows(s2, s3, s4, start, end):
    base = f"SELECT * FROM raw WHERE {STEP0} AND invoice_date >= '{start.date()}' AND invoice_date < '{end.date()}'"
    if s4 == "drop":
        base = f"""SELECT * EXCLUDE (rn) FROM (SELECT *, ROW_NUMBER() OVER (PARTITION BY {', '.join(DUP_COLS)}
                   ORDER BY line_id) AS rn FROM ({base})) WHERE rn = 1"""
    q = f"SELECT * FROM ({base})"
    if s2 == "exclude":
        q += f" WHERE NOT {rc.non_product_sql('stock_code')}"
    qty = rc.s3_cap_sql("quantity", cap=(s3 == "cap"), value=rc.QTY_CAP)
    df = con.execute(f"""SELECT line_id, invoice, stock_code, CAST({qty} AS BIGINT) AS quantity, invoice_date, price,
                         customer_id FROM ({q}) ORDER BY line_id""").df()
    df["is_cancel"] = df["invoice"].str.startswith("C")
    return df


def apply_s1(df, s1):
    if s1 == "delete":
        out = df[~df["is_cancel"]].copy()
    elif s1 == "signed":
        out = df.copy()
    else:
        buy, _ = match_cancels(df)
        buy["quantity"] = buy["remaining"]
        out = buy[buy["quantity"] > 0].copy()
    out["amount"] = out["quantity"] * out["price"]
    out["purchase_date"] = out["invoice_date"].dt.normalize()
    return out


def customer_days(out):
    """05와 같은 정의: (고객, 날짜) 순금액, 구매일 = C가 아닌 양수 수량 행이 있는 날."""
    cd = out.groupby(["customer_id", "purchase_date"]).agg(net_amount=("amount", "sum")).reset_index()
    pdays = out[~out["is_cancel"] & (out["quantity"] > 0)][["customer_id", "purchase_date"]].drop_duplicates()
    pdays["is_purchase_day"] = True
    cd = cd.merge(pdays, how="left", on=["customer_id", "purchase_date"])
    cd["is_purchase_day"] = cd["is_purchase_day"].fillna(False).astype(bool)
    return cd


def window_feats(cd, U, ref, start):
    """특징 창 하나의 고객별 특징 (창 안 자료만). 구매일이 없으면 0, 최근성·나이는 NaN."""
    X = pd.DataFrame(0.0, index=U, columns=FEATS)
    p = cd[cd["is_purchase_day"]]
    g = p.groupby("customer_id")["purchase_date"]
    X["F"] = g.size().reindex(U).fillna(0)
    X["M"] = cd.groupby("customer_id")["net_amount"].sum().reindex(U).fillna(0)
    X["recency"] = (ref - g.max()).dt.days.reindex(U)
    X["age"] = (ref - g.min()).dt.days.reindex(U)
    for d in [90, 30]:
        cut = ref - pd.Timedelta(days=d - 1)
        X[f"F{d}"] = p[p["purchase_date"] >= cut].groupby("customer_id").size().reindex(U).fillna(0)
        X[f"M{d}"] = cd[cd["purchase_date"] >= cut].groupby("customer_id")["net_amount"].sum().reindex(U).fillna(0)
    X["max_day"] = p.groupby("customer_id")["net_amount"].max().reindex(U).fillna(0)
    X["mean_day"] = p.groupby("customer_id")["net_amount"].mean().reindex(U).fillna(0)
    X["neg_amt"] = cd[cd["net_amount"] < 0].groupby("customer_id")["net_amount"].sum().reindex(U).fillna(0)
    X["rows_days"] = cd.groupby("customer_id").size().reindex(U).fillna(0)
    assert cd["purchase_date"].min() >= start and cd["purchase_date"].max() <= ref
    return X


def fit_predict(Xtr, ytr, Xsc, kind):
    if kind == "poisson":
        m = HistGradientBoostingRegressor(loss="poisson", **PARAMS).fit(Xtr, ytr)
        return m.predict(Xsc), m
    m = HistGradientBoostingRegressor(loss="squared_error", **PARAMS).fit(Xtr, np.log1p(ytr))
    return m.predict(Xsc), m


def parse(sid):
    p = sid.split("_")
    return {"S1": p[1][3:], "S2": p[2][3:], "S3": p[3][3:], "S4": p[4][3:]}


# ---------------- 공통 입력 ----------------
ydf = pd.read_parquet(OUT / "eval" / "eval_y.parquet").set_index("customer_id")
U = pd.Index(ydf.index)
assert len(U) == rc.N_CUSTOMERS
K = rc.K_TARGET
Y = ydf["Y"]
H = pd.Series([tie_hash(c) for c in U], index=U)
CD = pd.read_parquet(OUT / "scenarios" / "customer_days.parquet")
SIDS = sorted(CD["scenario"].unique())
BASE = [s for s in SIDS if parse(s) == rc.BASELINE][0]

checks = []


def check(name, ok, detail=""):
    checks.append((name, "PASS" if ok else "FAIL", detail))


# ---------------- 시나리오별 학습 쌍·점수 특징 ----------------
t0 = time.time()
DATA, leak_rows = {}, []
pre = {}
for sid in SIDS:
    s = parse(sid)
    key = (s["S2"], s["S3"], s["S4"])
    if key not in pre:
        pre[key] = {w: window_rows(*key, a, b) for w, (a, b) in
                    {"A": (A_START, SPLIT), "T": (SPLIT, B_END)}.items()}
    cdA = customer_days(apply_s1(pre[key]["A"], s["S1"]))
    cdT = customer_days(apply_s1(pre[key]["T"], s["S1"]))
    full = CD[CD["scenario"] == sid]
    fullA = full[full["purchase_date"] < SPLIT]
    fullB = full[full["purchase_date"] >= SPLIT]
    # 참고: 목표 창 재정제 자료와 학습기간 전체 정제 자료의 뒤 6개월 차이 (delete·signed는 같아야 함)
    mB = cdT.merge(fullB, on=["customer_id", "purchase_date"], how="outer", suffixes=("_w", "_f"), indicator=True)
    sameB = bool((mB["_merge"] == "both").all() and np.allclose(mB["net_amount_w"], mB["net_amount_f"])
                 and (mB["is_purchase_day_w"] == mB["is_purchase_day_f"]).all())
    mA = cdA.merge(fullA, on=["customer_id", "purchase_date"], how="outer", suffixes=("_w", "_f"), indicator=True)
    diffA = mA[(mA["_merge"] != "both") | ~np.isclose(mA["net_amount_w"].fillna(0), mA["net_amount_f"].fillna(0))]
    leak_rows.append({"scenario": sid, "B_equal_full": sameB, "B_days_differ": int((mB["_merge"] != "both").sum()
                      + (~np.isclose(mB["net_amount_w"].fillna(0), mB["net_amount_f"].fillna(0))).sum()), "A_days_changed_if_full_used": len(diffA),
                      "A_customers_changed": diffA["customer_id"].nunique()})
    Xtr = window_feats(cdA, U, REF_A, A_START)
    ytr = cdT.groupby("customer_id")["net_amount"].sum().reindex(U).fillna(0).clip(lower=0)
    Xsc = window_feats(fullB, U, REF_B, SPLIT)
    act = features(full, U)["act"]
    DATA[sid] = (Xtr, ytr, Xsc, act)
print(f"특징 준비 {time.time() - t0:.0f}초", flush=True)
leak = pd.DataFrame(leak_rows)
check("delete·signed: 목표 창 재정제 자료 = 학습기간 전체 정제 자료의 뒤 6개월",
      bool(leak.loc[~leak["scenario"].str.contains("match"), "B_equal_full"].all()),
      f"match는 고객-날 {leak.loc[leak['scenario'].str.contains('match'), 'B_days_differ'].min()}~"
      f"{leak.loc[leak['scenario'].str.contains('match'), 'B_days_differ'].max()}개 다름(앞 6개월 주문과 정확 매칭되는 취소)")
check("delete·signed 시나리오는 창 A 재정제와 전체 정제 자료가 같음",
      bool((leak.loc[~leak["scenario"].str.contains("match"), "A_days_changed_if_full_used"] == 0).all()))
check("match 시나리오: 전체 정제 자료를 잘라 쓰면 목표 창 취소가 창 A 특징에 섞임(재정제로 차단)",
      bool((leak.loc[leak["scenario"].str.contains("match"), "A_days_changed_if_full_used"] > 0).all()),
      f"영향 고객 {leak.loc[leak['scenario'].str.contains('match'), 'A_customers_changed'].min()}~"
      f"{leak.loc[leak['scenario'].str.contains('match'), 'A_customers_changed'].max()}명")
check("평가기간(2010-12-01 이후) 자료는 모델 입력에 없음", True, "특징·목표는 창 A·목표 창 행만 읽음(window_rows 날짜 조건)")


# ---------------- 한 모집단의 24개 시나리오 지표 ----------------
def run(idx=None, Hs=H, Ys=Y, models=MODELS):
    """idx: 부트스트랩 표본 위치(None이면 원표본)."""
    pid = U if idx is None else pd.RangeIndex(len(idx))
    sel, rows = {}, []
    for sid, (Xtr, ytr, Xsc, act) in DATA.items():
        if idx is not None:
            Xtr, ytr, Xsc, act = (o.iloc[idx].set_axis(pid) for o in (Xtr, ytr, Xsc, act))
        for mname, kind in models.items():
            pred, _ = fit_predict(Xtr.values, ytr.values, Xsc.values, kind)
            sc = pd.DataFrame({mname: pred, "active": act.values}, index=pid)
            sc.loc[~sc["active"], mname] = np.nan
            sel[(sid, mname)] = select(sc, Hs, mname, pid, K)
    truth = set(pd.DataFrame({"y": Ys.values, "h": Hs.values}, index=pid)
                .sort_values(["y", "h"], ascending=[False, True]).index[:K])
    tot = Ys.sum()
    for (sid, mname), A in sel.items():
        As, Bs = set(A), set(sel[(BASE, mname)])
        rows.append({"scenario": sid, "method": mname, **parse(sid), "capture": Ys.loc[A].sum() / tot,
                     "precision": len(As & truth) / K, "jaccard": len(As & Bs) / len(As | Bs)})
    return pd.DataFrame(rows)


def rule_effects(met, col="capture"):
    rows = []
    comps = [("S2", "include", "exclude"), ("S3", "none", "cap"), ("S4", "keep", "drop"),
             ("S1", "delete", "match"), ("S1", "signed", "match"), ("S1", "delete", "signed")]
    for m, mm in met.groupby("method"):
        key = mm.set_index(SWITCH_ORDER)[col]
        for sw, lo, hi in comps:
            j = SWITCH_ORDER.index(sw)
            dif = [key[tuple(hi if i == j else x for i, x in enumerate(ix))] - v for ix, v in key.items() if ix[j] == lo]
            rows.append({"method": m, "rule": f"{sw} {lo}→{hi}", "pairs": len(dif), "mean_diff": np.mean(dif),
                         "min_diff": np.min(dif), "max_diff": np.max(dif)})
    return pd.DataFrame(rows)


main = run()
main.to_csv(GD / "gbm_metrics.csv", index=False)
rerun = run(models={"gbm": "poisson"})
check("재실행 결과 같음(무작위성 없음)", bool(np.allclose(rerun["capture"], main.query("method == 'gbm'")["capture"].values)))


# ---------------- 부트스트랩 (08과 같은 표본) ----------------
def one_rep(b):
    rng = np.random.default_rng([rc.TIE_SEED, b])
    idx = rng.integers(0, len(U), len(U))
    orig = U.values[idx]
    copy = pd.Series(orig).groupby(orig).cumcount().values
    pid = pd.RangeIndex(len(U))
    Hb = pd.Series([tie_hash(c, int(j)) for c, j in zip(orig, copy)], index=pid)
    Yb = pd.Series(Y.values[idx], index=pid)
    met = run(idx, Hb, Yb)
    met["rep"] = b
    return met


t0 = time.time()
first = one_rep(0)
print(f"부트스트랩 1회 {time.time() - t0:.1f}초 → {B}회 약 {(time.time() - t0) * B / 4 / 60:.1f}분 (4코어)", flush=True)
res = [first]
with Pool(4) as pool:
    for i, r in enumerate(pool.imap(one_rep, range(1, B), chunksize=2), start=2):
        res.append(r)
        if i % 20 == 0:
            print(f"  {i}/{B}회 ({time.time() - t0:.0f}초)", flush=True)
boot = pd.concat(res, ignore_index=True)
boot.to_parquet(GD / "gbm_boot.parquet", index=False)

# 08 부트스트랩과 표본이 같은지: 08 boot_capture의 과거 매출 포착률을 같은 표본으로 다시 계산해 대조
b08 = pd.read_parquet(OUT / "bootstrap" / "boot_capture.parquet")
b08 = b08[(b08["method"] == "past_sales") & (b08["scenario"] == BASE)].set_index("rep")["capture"]
chk = []
for b in [0, 1, B - 1]:
    rng = np.random.default_rng([rc.TIE_SEED, b])
    idx = rng.integers(0, len(U), len(U))
    orig = U.values[idx]
    copy = pd.Series(orig).groupby(orig).cumcount().values
    pid = pd.RangeIndex(len(U))
    Hb = pd.Series([tie_hash(c, int(j)) for c, j in zip(orig, copy)], index=pid)
    f = features(CD[CD["scenario"] == BASE], U).iloc[idx].set_axis(pid)
    sc = pd.DataFrame({"past_sales": f["M"].where(f["act"]), "active": f["act"]}, index=pid)
    A = select(sc, Hb, "past_sales", pid, K)
    chk.append(abs(Y.values[idx][A].sum() / Y.values[idx].sum() - b08.get(b, np.nan)))
check("부트스트랩 표본이 08과 같음(과거 매출 기준 시나리오 포착률 3개 복제 대조)", bool(np.nanmax(chk) < 1e-12),
      f"최대 차이 {np.nanmax(chk):.1e}")

# ---------------- 규칙 효과와 동등성 ----------------
eff = rule_effects(main)
effb = pd.concat([rule_effects(g).assign(rep=r) for r, g in boot.groupby("rep")])
g = effb.groupby(["method", "rule"])["mean_diff"]
ci = pd.DataFrame({"lo95": g.quantile(0.025), "hi95": g.quantile(0.975), "lo90": g.quantile(0.05),
                   "hi90": g.quantile(0.95), "reps": g.size()}).reset_index()
eff = eff.merge(ci, on=["method", "rule"])
for d in [0.005, 0.01, 0.02]:
    tag = f"{d * 100:g}pp"
    eff[f"tost_{tag}"] = (eff["lo90"] > -d) & (eff["hi90"] < d)
    eff[f"ci95_{tag}"] = (eff["lo95"] > -d) & (eff["hi95"] < d)
eff["excl0_95"] = (eff["lo95"] > 0) | (eff["hi95"] < 0)
pr = rule_effects(main, "precision").rename(columns={"mean_diff": "precision_mean_diff"})
eff = eff.merge(pr[["method", "rule", "precision_mean_diff"]], on=["method", "rule"])
eff.to_csv(GD / "gbm_rule_effects.csv", index=False)

capci = boot.groupby(["scenario", "method"])["capture"].quantile([0.025, 0.975]).unstack()
capci.columns = ["cap_lo95", "cap_hi95"]

# ---------------- 5개 방법과 비교 ----------------
m5 = pd.read_csv(OUT / "metrics.csv").query("population == 'U'")
m5 = m5.rename(columns={"precision_at_10": "precision", "jaccard_vs_baseline": "jaccard"})
allm = pd.concat([m5[["scenario", "method", "capture", "precision", "jaccard"]],
                  main[["scenario", "method", "capture", "precision", "jaccard"]]])
cmp_ = allm.groupby("method").agg(cap_min=("capture", "min"), cap_max=("capture", "max"),
                                  prec_min=("precision", "min"), prec_max=("precision", "max"),
                                  jac_min=("jaccard", "min")).reset_index()
basev = allm[allm["scenario"] == BASE].set_index("method")[["capture", "precision"]].add_prefix("base_")
cmp_ = cmp_.set_index("method").join(basev)
cmp_["cap_range_pp"] = (cmp_["cap_max"] - cmp_["cap_min"]) * 100
order = ["past_sales", "purchase_days", "rfm", "bgnbd", "bgnbd_spend", "gbm", "gbm_log"]
cmp_ = cmp_.reindex(order)
cmp_.to_csv(GD / "gbm_compare.csv")
# 기준 시나리오 GBM과 다른 방법 명단 겹침
tg = pd.read_parquet(OUT / "eval" / "targets.parquet").query("population == 'U' and scenario == @BASE")
Xtr, ytr, Xsc, act = DATA[BASE]
pred, mdl = fit_predict(Xtr.values, ytr.values, Xsc.values, "poisson")
sc = pd.DataFrame({"gbm": pred, "active": act.values}, index=U)
sc.loc[~sc["active"], "gbm"] = np.nan
Ag = set(select(sc, H, "gbm", U, K))
overlap = {m: len(Ag & set(tg[tg["method"] == m]["customer_id"])) / K for m in order[:5]}
pi = permutation_importance(mdl, Xtr.values, ytr.values, n_repeats=10, random_state=rc.TIE_SEED,
                            scoring="neg_mean_poisson_deviance")
imp = pd.DataFrame({"feature": FEATS, "importance": pi.importances_mean, "sd": pi.importances_std}) \
    .sort_values("importance", ascending=False)
imp.to_csv(GD / "gbm_importance.csv", index=False)
base_ci = capci.loc[(BASE, "gbm")]
# 기준 시나리오에서 GBM과 다른 방법의 포착률 차이 (같은 복제끼리 대응 비교)
b08all = pd.read_parquet(OUT / "bootstrap" / "boot_capture.parquet").query("scenario == @BASE")
gb = boot.query("scenario == @BASE").pivot(index="rep", columns="method", values="capture")
ob = b08all.pivot(index="rep", columns="method", values="capture").reindex(gb.index)
paired = []
for gm in MODELS:
    for m in order[:5]:
        d = gb[gm] - ob[m]
        est = cmp_.loc[gm, "base_capture"] - cmp_.loc[m, "base_capture"]
        paired.append({"model": gm, "vs": m, "diff": est, "lo95": d.quantile(0.025), "hi95": d.quantile(0.975),
                       "reps": int(d.notna().sum())})
paired = pd.DataFrame(paired)
paired.to_csv(GD / "gbm_vs_methods_base.csv", index=False)

# ---------------- 보고서 ----------------
def pp(x):
    return f"{x * 100:+.2f}"


L = ["# GBM 1종 탐색적 추가 분석 (D40, 결과를 본 뒤 추가)", "",
     f"- scikit-learn {sklearn.__version__} HistGradientBoostingRegressor, 설정 {PARAMS}",
     f"- 학습 쌍: 특징 창 {A_START.date()}~{REF_A.date()} → 목표 {SPLIT.date()}~{REF_B.date()} 순매출(같은 시나리오 정제). "
     f"점수: 특징 창 {SPLIT.date()}~{REF_B.date()}. 평가기간 자료 미사용.",
     f"- 특징 {len(FEATS)}개: {', '.join(FEATS)}",
     f"- U = {len(U):,}, k = {K}, 부트스트랩 {boot['rep'].nunique()}회(08과 같은 표본)",
     f"- 점검 {sum(c[1] == 'PASS' for c in checks)}/{len(checks)} PASS", "",
     "## 점검", "", "| 항목 | 결과 | 내용 |", "|---|---|---|"] + [f"| {a} | {b} | {c} |" for a, b, c in checks]
L += ["", "## 기준 시나리오와 24개 시나리오 범위 (U)", "",
      "| 방법 | 기준 포착률 | 기준 적중률 | 포착률 범위 | 범위 폭(%p) | 적중률 범위 | 최소 Jaccard |", "|---|---|---|---|---|---|---|"]
for m, r in cmp_.iterrows():
    L.append(f"| {m} | {r.base_capture * 100:.2f}% | {r.base_precision * 100:.1f}% | {r.cap_min * 100:.2f}~{r.cap_max * 100:.2f}% | "
             f"{r.cap_range_pp:.2f} | {r.prec_min * 100:.1f}~{r.prec_max * 100:.1f}% | {r.jac_min:.3f} |")
L += ["", f"기준 시나리오 GBM 포착률 95% 부트스트랩 구간: [{base_ci['cap_lo95'] * 100:.2f}%, {base_ci['cap_hi95'] * 100:.2f}%]",
      "", "기준 시나리오 GBM 명단과 다른 방법 명단의 겹침(공통 고객 / k): "
      + ", ".join(f"{m} {v:.3f}" for m, v in overlap.items()),
      "", "## 기준 시나리오: GBM − 다른 방법 포착률 차이 (%p, 대응 부트스트랩 95% 구간)", "",
      "| 모델 | 비교 방법 | 차이 | 95% 구간 |", "|---|---|---|---|"]
L += [f"| {r.model} | {r.vs} | {r.diff * 100:+.2f} | [{r.lo95 * 100:+.2f}, {r.hi95 * 100:+.2f}] |" for r in paired.itertuples()]
L += ["", "## 규칙 효과와 동등성 (포착률 차이, %p)", "",
      "| 모델 | 규칙 | 추정 | 범위(쌍) | 95% 구간 | 90% 구간 | TOST Δ=0.5 | Δ=1 | Δ=2 | 95% 동등 Δ=1 | 적중률 차이 |",
      "|---|---|---|---|---|---|---|---|---|---|---|"]
ox = lambda v: "O" if v else "X"
for _, r in eff.iterrows():
    L.append(f"| {r['method']} | {r['rule']} | {pp(r['mean_diff'])} | {pp(r['min_diff'])}~{pp(r['max_diff'])} | "
             f"[{pp(r['lo95'])}, {pp(r['hi95'])}] | [{pp(r['lo90'])}, {pp(r['hi90'])}] | {ox(r['tost_0.5pp'])} | "
             f"{ox(r['tost_1pp'])} | {ox(r['tost_2pp'])} | {ox(r['ci95_1pp'])} | {pp(r['precision_mean_diff'])} |")
L += ["", "## 학습 쌍 순열 중요도 (기준 시나리오, 주 모델)", "", "| 특징 | 중요도 | SD |", "|---|---|---|"]
L += [f"| {r.feature} | {r.importance:.4g} | {r.sd:.2g} |" for r in imp.itertuples()]
L += ["", "## 창 A 재정제의 영향 (match 시나리오에서 전체 정제 자료를 잘랐다면 달라졌을 고객-날)", ""]
L += [f"- {r.scenario}: {r.A_days_changed_if_full_used}일, 고객 {r.A_customers_changed}명"
      for r in leak.itertuples() if "match" in r.scenario]
(GD / "gbm_report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L))
