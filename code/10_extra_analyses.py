"""여유가 있을 때 하는 추가 분석 (프로포절 4.5 민감도 분석 하위 항목 3개)

실행: python code/10_extra_analyses.py [무작위 삭제 반복 횟수, 기본 100]   (먼저 05, 07 실행)
결과: output/extra_analyses.md, output/extra_late_customers.csv, output/extra_gamma_gamma.csv,
      output/extra_random_deletion.csv

(1) 자료상 첫 관측이 2010-03-01 이후인 고객만 사용: 0단계 뒤 학습기간에서 첫 기록(취소 포함)이 2010-03-01 이후인 고객으로
    U를 줄이고 k = ⌈0.1N⌉로 24개 시나리오를 다시 선정. 자료 시작 전 이력이 안 보이는 문제가 결론을 바꾸는지 점검
(2) Gamma-Gamma 지출 모형(Fader, Hardie, & Lee, 2005b): 점수 = BG/NBD 기대 구매일 수 × Gamma-Gamma 기대 구매일당 지출.
    lifetimes 관례대로 반복 구매일(첫 구매일 제외)의 평균 지출 m̄과 반복 구매일 수 x를 씀. x ≥ 1이고 m̄ > 0인 고객으로 적합,
    x = 0이면 모집단 평균 지출. 음수 지출이 생기는 취소 (b)는 제외(16개 시나리오)
(3) 무작위 삭제 대조: 행을 지우는 규칙(중복 제거, 비상품 제외, 취소 행 삭제)마다 그 규칙이 지운 행 수만큼 무작위로 행을 지워
    명단 변화(Jaccard)와 포착률 변화를 규칙의 실제 효과와 비교. 비교 쌍은 기준에 가장 가까운 한 쌍씩:
      중복: s21 → s22(중복 제거), 비상품: s17 → s21(비상품 제외), 취소 행 삭제: s13(부호 합산) → s05(취소 행 삭제)
"""
import math
import os
import sys

for _v in ["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"]:
    os.environ.setdefault(_v, "1")
from multiprocessing import Pool  # noqa: E402
from pathlib import Path  # noqa: E402

import duckdb  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.optimize import minimize  # noqa: E402
from scipy.special import gammaln  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bgnbd  # noqa: E402
import rules_config as rc  # noqa: E402
from targeting import METHODS, features, scores, select, tie_hash  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
SC = OUT / "scenarios"
R_DEL = int(sys.argv[1]) if len(sys.argv) > 1 else 100

ydf = pd.read_parquet(OUT / "eval" / "eval_y.parquet").set_index("customer_id")
U = pd.Index(ydf.index)
Y = ydf["Y"]
H = pd.Series([tie_hash(c) for c in U], index=U)
CD = pd.read_parquet(SC / "customer_days.parquet")
SIDS = sorted(CD["scenario"].unique())


def parse(sid):
    p = sid.split("_")
    return {"S1": p[1][3:], "S2": p[2][3:], "S3": p[3][3:], "S4": p[4][3:]}


BASE = [s for s in SIDS if parse(s) == rc.BASELINE][0]
SID = {s[:3]: s for s in SIDS}
FEATS = {s: features(d, U) for s, d in CD.groupby("scenario")}


def capture(A, pop):
    return Y.loc[A].sum() / Y.loc[pop].sum()


def jac(a, b):
    a, b = set(a), set(b)
    return len(a & b) / len(a | b)


def md(df):
    out = ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * len(df.columns)]
    for r in df.itertuples(index=False):
        out.append("| " + " | ".join(f"{v:,.3f}" if isinstance(v, (float, np.floating)) else str(v) for v in r) + " |")
    return out


def effects(met):
    """규칙 하나만 다른 쌍의 포착률 차이 평균 (%p)."""
    rows = []
    for m, mm in met.groupby("method"):
        key = mm.set_index(["S1", "S2", "S3", "S4"])["capture"]
        for sw, lo, hi in [("S1", "delete", "match"), ("S1", "signed", "match"), ("S2", "include", "exclude"),
                           ("S3", "none", "cap"), ("S4", "keep", "drop")]:
            j = ["S1", "S2", "S3", "S4"].index(sw)
            d = [key[tuple(hi if i == j else x for i, x in enumerate(idx))] - v for idx, v in key.items()
                 if idx[j] == lo and tuple(hi if i == j else x for i, x in enumerate(idx)) in key.index]
            if d:
                rows.append({"method": m, "rule": f"{sw} {lo}→{hi}", "pairs": len(d), "mean_diff_pp": np.mean(d) * 100})
    return pd.DataFrame(rows)


lines = ["# 추가 분석 (프로포절 4.5 '여유가 있으면' 3개 항목)", ""]

# ---------------- (1) 첫 관측 2010-03-01 이후 고객 ----------------
con = duckdb.connect()
con.execute(f"CREATE VIEW raw AS SELECT * FROM read_parquet('{(OUT / 'raw.parquet').as_posix()}')")
first_sheet = con.execute("SELECT sheet FROM raw GROUP BY sheet ORDER BY MIN(invoice_date) LIMIT 1").fetchone()[0]
first_obs = con.execute(f"""SELECT customer_id, MIN(invoice_date) AS f FROM raw
    WHERE NOT (sheet = '{first_sheet}' AND invoice_date >= '2010-12-01') AND {rc.COMMON_FILTER}
      AND invoice_date >= '{rc.TRAIN_START}' AND invoice_date < '{rc.TRAIN_END}' GROUP BY customer_id""").df() \
    .set_index("customer_id")["f"]
U_late = pd.Index(sorted(first_obs.index[first_obs >= pd.Timestamp("2010-03-01")]))
k_late = math.ceil(0.1 * len(U_late))
late_rows, sel_late = [], {}
for sid in SIDS:
    cache = {}
    sc, fit = scores(FEATS[sid].loc[U_late], H, cache)
    for m in METHODS:
        sel_late[(sid, m)] = select(sc, H, m, U_late, k_late)
for (sid, m), A in sel_late.items():
    late_rows.append({"scenario": sid, "method": m, **parse(sid), "capture": capture(A, U_late),
                      "jaccard": jac(A, sel_late[(BASE, m)])})
late = pd.DataFrame(late_rows)
late.to_csv(OUT / "extra_late_customers.csv", index=False)
main = pd.read_csv(OUT / "metrics.csv").query("population == 'U'")
cmp_eff = effects(late).merge(effects(main.assign(**{k: main[k] for k in ["S1", "S2", "S3", "S4"]})),
                              on=["method", "rule", "pairs"], suffixes=("_late", "_main"))
lines += ["## (1) 자료상 첫 관측이 2010-03-01 이후인 고객만", "",
          f"- N = {len(U_late):,}명 (U의 {len(U_late) / len(U) * 100:.1f}%), k = {k_late}",
          f"- 기준 시나리오 포착률: " + ", ".join(f"{m} {late[(late.scenario == BASE) & (late.method == m)]['capture'].iloc[0] * 100:.1f}%" for m in METHODS),
          f"- 24개 시나리오 최소 Jaccard: " + ", ".join(f"{m} {late[late.method == m]['jaccard'].min():.3f}" for m in METHODS), "",
          "규칙 효과(쌍 비교 평균 포착률 차이, %p): 주 분석(U 전체)과 비교", ""] + md(cmp_eff)


# ---------------- (2) Gamma-Gamma ----------------
def gg_fit(x, m):
    def nll(lp):
        p, q, v = np.exp(lp)
        ll = (gammaln(p * x + q) - gammaln(p * x) - gammaln(q) + q * np.log(v) + (p * x - 1) * np.log(m)
              + p * x * np.log(x) - (p * x + q) * np.log(x * m + v))
        return -ll.sum()
    best = None
    for st in ([1.0, 1.0, 1.0], [2.0, 3.0, 50.0]):
        r = minimize(nll, np.log(st), method="Nelder-Mead", options={"maxiter": 20000, "xatol": 1e-8, "fatol": 1e-8})
        if best is None or r.fun < best.fun:
            best = r
    return np.exp(best.x), best.success


def gg_expect(params, x, m):
    p, q, v = params
    w = p * x / (p * x + q - 1)
    return (1 - w) * (v * p / (q - 1)) + w * m


gg_rows, gg_fits = [], []
for sid in SIDS:
    if parse(sid)["S1"] == "signed":
        continue
    d = CD[(CD["scenario"] == sid) & CD["is_purchase_day"]].sort_values(["customer_id", "purchase_date"])
    d = d[d["customer_id"].isin(U)]
    rep = d.groupby("customer_id").apply(lambda g: g["net_amount"].iloc[1:].mean() if len(g) > 1 else np.nan,
                                         include_groups=False)
    feat = FEATS[sid]
    x = (feat["F"] - 1).clip(lower=0)
    mbar = rep.reindex(U)
    use = (x > 0) & (mbar > 0)
    params, ok = gg_fit(x[use].values.astype(float), mbar[use].values)
    gg_fits.append({"scenario": sid, "p": params[0], "q": params[1], "v": params[2], "converged": ok,
                    "n_fit": int(use.sum()), "excluded_nonpositive_mbar": int(((x > 0) & ~(mbar > 0)).sum())})
    spend = pd.Series(gg_expect(params, x.values.astype(float), mbar.fillna(0).clip(lower=0).values), index=U)
    cache = {}
    sc, fit = scores(feat, H, cache)
    sc["bgnbd_gg"] = sc["bgnbd"] * spend.where(feat["act"])
    A = select(sc, H, "bgnbd_gg", U, rc.K_TARGET)
    gg_rows.append({"scenario": sid, **parse(sid), "capture_bgnbd_gg": capture(A, U), "targets": A})
gg = pd.DataFrame(gg_rows)
gg["jaccard_vs_base"] = [jac(A, gg.loc[gg.scenario == BASE, "targets"].iloc[0]) for A in gg["targets"]]
gg = gg.merge(main[main.method == "bgnbd_spend"][["scenario", "capture"]].rename(columns={"capture": "capture_bgnbd_spend"}),
              on="scenario")
gg.drop(columns="targets").to_csv(OUT / "extra_gamma_gamma.csv", index=False)
ggf = pd.DataFrame(gg_fits)
gg_eff = effects(gg.rename(columns={"capture_bgnbd_gg": "capture"}).assign(method="bgnbd_gg"))
lines += ["", "## (2) BG/NBD × Gamma-Gamma 지출 (취소 (b) 제외 16개 시나리오)", "",
          f"- Gamma-Gamma 적합 수렴: {int(ggf['converged'].sum())}/{len(ggf)}, 기준 시나리오 모수 (p, q, v) = "
          f"({ggf.loc[ggf.scenario == BASE, 'p'].iloc[0]:.3f}, {ggf.loc[ggf.scenario == BASE, 'q'].iloc[0]:.3f}, {ggf.loc[ggf.scenario == BASE, 'v'].iloc[0]:.1f})",
          f"- 반복 구매일 평균 지출이 0 이하라 적합에서 뺀 고객: 시나리오당 최대 {int(ggf['excluded_nonpositive_mbar'].max())}명",
          f"- 기준 시나리오 포착률: BG/NBD × Gamma-Gamma {gg.loc[gg.scenario == BASE, 'capture_bgnbd_gg'].iloc[0] * 100:.2f}%, "
          f"BG/NBD × 과거 지출 {gg.loc[gg.scenario == BASE, 'capture_bgnbd_spend'].iloc[0] * 100:.2f}%",
          f"- 16개 시나리오 포착률 범위: {gg['capture_bgnbd_gg'].min() * 100:.2f}~{gg['capture_bgnbd_gg'].max() * 100:.2f}%, "
          f"최소 Jaccard {gg['jaccard_vs_base'].min():.3f}", "", "규칙 효과 (%p)", ""] + md(gg_eff)

# ---------------- (3) 무작위 삭제 대조 ----------------
PAIRS = {"중복 제거 (s21→s22)": ("s21", "s22"), "비상품 제외 (s17→s21)": ("s17", "s21"),
         "취소 행 삭제 (s13→s05)": ("s13", "s05")}
ROWS = {}


def rows_of(code):
    if code not in ROWS:
        ROWS[code] = pd.read_parquet(SC / f"{SID[code]}.parquet",
                                     columns=["customer_id", "purchase_date", "quantity", "amount", "is_cancel"])
    return ROWS[code]


def cdays(rows):
    cd = rows.groupby(["customer_id", "purchase_date"]).agg(net_amount=("amount", "sum")).reset_index()
    pd_ = rows[~rows["is_cancel"] & (rows["quantity"] > 0)][["customer_id", "purchase_date"]].drop_duplicates()
    pd_["is_purchase_day"] = True
    cd = cd.merge(pd_, how="left", on=["customer_id", "purchase_date"])
    cd["is_purchase_day"] = cd["is_purchase_day"].fillna(False).astype(bool)
    return cd


def select_all(feat):
    sc, fit = scores(feat, H, {})
    return {m: select(sc, H, m, U, rc.K_TARGET) for m in METHODS}, fit["converged"]


for name, (a, b) in PAIRS.items():
    rows_of(a); rows_of(b)
REF_SEL = {a: select_all(FEATS[SID[a]])[0] for a, _ in PAIRS.values()}
ACT_SEL = {b: select_all(FEATS[SID[b]])[0] for _, b in PAIRS.values()}


def one(args):
    name, r = args
    a, b = PAIRS[name]
    ra = ROWS[a]
    n_del = len(ra) - len(ROWS[b])
    rng = np.random.default_rng([rc.TIE_SEED, r, len(name)])
    keep = np.ones(len(ra), bool)
    keep[rng.choice(len(ra), n_del, replace=False)] = False
    sel, ok = select_all(features(cdays(ra[keep]), U))
    return [{"comparison": name, "rep": r, "method": m, "n_deleted": n_del, "converged": ok,
             "jaccard": jac(sel[m], REF_SEL[a][m]),
             "capture_diff": capture(sel[m], U) - capture(REF_SEL[a][m], U)} for m in METHODS]


with Pool(4) as pool:
    res = pool.map(one, [(n, r) for n in PAIRS for r in range(R_DEL)], chunksize=5)
rd = pd.DataFrame([x for r in res for x in r])
rd.to_csv(OUT / "extra_random_deletion.csv", index=False)
cmp_rows = []
for name, (a, b) in PAIRS.items():
    n_del = len(ROWS[a]) - len(ROWS[b])
    for m in METHODS:
        g = rd[(rd.comparison == name) & (rd.method == m) & rd.converged]
        aj = jac(ACT_SEL[b][m], REF_SEL[a][m])
        ac = capture(ACT_SEL[b][m], U) - capture(REF_SEL[a][m], U)
        cmp_rows.append({"비교": name, "지운 행": n_del, "방법": m, "실제 Jaccard": aj,
                         "무작위 Jaccard 중앙(2.5~97.5%)": f"{g['jaccard'].median():.3f} ({g['jaccard'].quantile(.025):.3f}~{g['jaccard'].quantile(.975):.3f})",
                         "무작위가 실제보다 명단을 덜 바꾼 비율": float((g["jaccard"] > aj).mean()),
                         "실제 포착률 차이(%p)": ac * 100,
                         "무작위 포착률 차이 중앙(%p)": g["capture_diff"].median() * 100,
                         "무작위 |차이| ≥ 실제 |차이| 비율": float((g["capture_diff"].abs() >= abs(ac) - 1e-12).mean())})
cmp = pd.DataFrame(cmp_rows)
lines += ["", f"## (3) 무작위 삭제 대조 ({R_DEL}회, BG/NBD 수렴 실패 {int((~rd.converged).sum() / len(METHODS))}회 제외)", "",
          "규칙이 지운 행 수만큼 무작위로 지웠을 때와 비교. '무작위가 실제보다 명단을 덜 바꾼 비율'이 1에 가까우면 "
          "그 규칙은 같은 양의 무작위 삭제보다 명단을 더 많이 바꾼 것", ""] + md(cmp)
(OUT / "extra_analyses.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
