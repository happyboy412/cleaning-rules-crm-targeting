"""비용 없는 추가 점검 2가지 (외부 심사 2차 의견, 결과 산출 뒤 추가한 탐색적 분석, D44, 원고 미반영)

실행: python code/43_share_curve_bgnbd_fixed.py
      (먼저 05·07 실행. 주 분석 결과 파일은 덮어쓰지 않음)
결과: output/reviewer_checks/extra2/
  share_curve_effects.csv   선정 비율 1~30%(1%p 간격)마다 규칙 효과 30개 점추정(%p)
  share_curve_summary.csv   비율별 ±1%p 안 효과 수, 주요 4개 효과, 방법별 기준 시나리오 포착률·순위
  k_zoom_bgnbd.csv          k = 400~470명(1명 간격)에서 BG/NBD 취소·비상품 효과와 RFM 비상품 효과
  bgnbd_fixed_params.csv    BG/NBD 모수를 기준 시나리오 적합값으로 고정했을 때와 시나리오마다 재적합했을 때의
                            BG/NBD·BG/NBD×지출 규칙 효과(입력 변화 몫 = 고정, 재적합 추가 몫 = 재적합 − 고정)
  bgnbd_params_by_scenario.csv  시나리오별 적합 모수(r, α, a, b)와 수렴 여부
  report.md                 요약

선정 규칙·U·Y·동점 처리는 07과 같음. 비율 p에서 k = ceil(p·N). 점수는 시나리오마다 한 번만 계산하고 k만 바꿈.
"""
import math
import os
import sys

for _v in ["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"]:
    os.environ.setdefault(_v, "1")
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bgnbd  # noqa: E402
import rules_config as rc  # noqa: E402
from targeting import METHODS, features, scores, select, tie_hash  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
XD = OUT / "reviewer_checks" / "extra2"
XD.mkdir(parents=True, exist_ok=True)
SW = ["S1", "S2", "S3", "S4"]
COMPS = [("S2", "include", "exclude"), ("S3", "none", "cap"), ("S4", "keep", "drop"),
         ("S1", "delete", "match"), ("S1", "signed", "match"), ("S1", "delete", "signed")]
KEY4 = [("bgnbd", "S1 delete→match"), ("bgnbd", "S2 include→exclude"), ("rfm", "S2 include→exclude"),
        ("bgnbd", "S1 signed→match")]

ydf = pd.read_parquet(OUT / "eval" / "eval_y.parquet").set_index("customer_id")
U = pd.Index(ydf.index)
Y = ydf["Y"]
YT = Y.sum()
H = pd.Series([tie_hash(c) for c in U], index=U)


def parse(sid):
    p = sid.split("_")
    return {"S1": p[1][3:], "S2": p[2][3:], "S3": p[3][3:], "S4": p[4][3:]}


CD = pd.read_parquet(OUT / "scenarios" / "customer_days.parquet")
FEATS = {sid: features(d, U) for sid, d in CD.groupby("scenario")}
SIDS = sorted(FEATS)
BASE = [s for s in SIDS if parse(s) == rc.BASELINE][0]
cache, SC, FIT = {}, {}, {}
for sid in SIDS:
    SC[sid], FIT[sid] = scores(FEATS[sid], H, cache)
    assert FIT[sid]["converged"]


def capture_table(sc_map, k, methods=METHODS):
    return pd.DataFrame([{"scenario": sid, "method": m, **parse(sid), "capture": Y.loc[select(sc, H, m, U, k)].sum() / YT}
                         for sid, sc in sc_map.items() for m in methods])


def rule_effects(met):
    rows = []
    for m, mm in met.groupby("method"):
        key = mm.set_index(SW)["capture"]
        for sw, lo, hi in COMPS:
            j = SW.index(sw)
            dif = [key[tuple(hi if i == j else x for i, x in enumerate(idx))] - v for idx, v in key.items() if idx[j] == lo]
            rows.append({"method": m, "rule": f"{sw} {lo}→{hi}", "mean_diff": 100 * np.mean(dif)})
    return pd.DataFrame(rows)


# 주 분석 재현 확인
main = capture_table(SC, rc.K_TARGET)
m07 = pd.read_csv(OUT / "metrics.csv").query("population == 'U'")
chk = main.merge(m07[["scenario", "method", "capture"]], on=["scenario", "method"])
assert np.allclose(chk.capture_x, chk.capture_y)
eff_main = rule_effects(main)

# ---------------- 1. 선정 비율 1~30% ----------------
N = len(U)
rows, summ = [], []
for p in range(1, 31):
    k = math.ceil(p / 100 * N)
    met = capture_table(SC, k)
    e = rule_effects(met).assign(pct=p, k=k)
    rows.append(e)
    b = met[met.scenario == BASE].set_index("method")["capture"] * 100
    d = {"pct": p, "k": k, "n_within_1pp": int((e.mean_diff.abs() < 1).sum()), "max_abs_effect": e.mean_diff.abs().max()}
    for m, r in KEY4[:3]:
        d[f"{m} {r}"] = float(e.query("method == @m and rule == @r").mean_diff.iloc[0])
    for m in METHODS:
        d[f"base_capture_{m}"] = b[m]
    d["best_method_base"] = b.idxmax()
    d["method_gap_base"] = b.max() - b.min()
    d["range_max_over_methods"] = max((met[met.method == m].capture.max() - met[met.method == m].capture.min()) * 100 for m in METHODS)
    summ.append(d)
curve = pd.concat(rows, ignore_index=True)
curve.to_csv(XD / "share_curve_effects.csv", index=False)
cs = pd.DataFrame(summ)
cs.to_csv(XD / "share_curve_summary.csv", index=False)
assert np.allclose(curve.query("pct == 10").set_index(["method", "rule"]).mean_diff.sort_index(),
                   eff_main.set_index(["method", "rule"]).mean_diff.sort_index())

# k 확대 (BG/NBD, RFM만)
zr = []
for k in range(400, 471):
    met = capture_table(SC, k, methods=["bgnbd", "rfm"])
    e = rule_effects(met)
    d = {"k": k}
    for m, r in KEY4[:3]:
        d[f"{m} {r}"] = float(e.query("method == @m and rule == @r").mean_diff.iloc[0])
    zr.append(d)
zoom = pd.DataFrame(zr)
zoom.to_csv(XD / "k_zoom_bgnbd.csv", index=False)

# ---------------- 2. BG/NBD 모수 고정 vs 재적합 ----------------
pars = pd.DataFrame([{"scenario": sid, **parse(sid), "converged": FIT[sid]["converged"],
                      **dict(zip(["r", "alpha", "a", "b"], np.asarray(FIT[sid]["params"], float)))} for sid in SIDS])
pars.to_csv(XD / "bgnbd_params_by_scenario.csv", index=False)
P0 = FIT[BASE]["params"]
SCF = {}
for sid in SIDS:
    feat = FEATS[sid]
    act = feat["act"]
    a = feat[act]
    E = pd.Series(0.0, index=feat.index)
    E[act] = bgnbd.expected(P0, rc.EVAL_WEEKS, a["x"].values, a["tx"].values, a["T"].values)
    sc = SC[sid].copy()
    sc["bgnbd"] = E
    sc["bgnbd_spend"] = E * (feat["M"] / feat["F"].where(act))
    sc.loc[~act, ["bgnbd", "bgnbd_spend"]] = np.nan
    SCF[sid] = sc
fixed = rule_effects(capture_table(SCF, rc.K_TARGET, methods=["bgnbd", "bgnbd_spend"])).rename(columns={"mean_diff": "fixed_params"})
fx = eff_main[eff_main.method.isin(["bgnbd", "bgnbd_spend"])].rename(columns={"mean_diff": "refit"}).merge(fixed, on=["method", "rule"])
fx["refit_extra"] = fx["refit"] - fx["fixed_params"]
# 기준 시나리오에서 고정 모수 = 재적합이어야 함
bf = capture_table({BASE: SCF[BASE]}, rc.K_TARGET, ["bgnbd"]).capture.iloc[0]
assert abs(bf - main.query("scenario == @BASE and method == 'bgnbd'").capture.iloc[0]) < 1e-12
# 명단 교체 수(기준 시나리오 대비): 고정 vs 재적합
jr = []
base_sel = {m: set(select(SC[BASE], H, m, U, rc.K_TARGET)) for m in ["bgnbd", "bgnbd_spend"]}
for sid in SIDS:
    for m in ["bgnbd", "bgnbd_spend"]:
        jr.append({"scenario": sid, "method": m,
                   "swap_refit": len(set(select(SC[sid], H, m, U, rc.K_TARGET)) - base_sel[m]),
                   "swap_fixed": len(set(select(SCF[sid], H, m, U, rc.K_TARGET)) - base_sel[m])})
jr = pd.DataFrame(jr)
fx.to_csv(XD / "bgnbd_fixed_params.csv", index=False)
jr.to_csv(XD / "bgnbd_fixed_swaps.csv", index=False)


# ---------------- 요약 ----------------
def md(df, nd=2):
    out = ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * df.shape[1]]
    for _, r in df.iterrows():
        out.append("| " + " | ".join(f"{v:.{nd}f}" if isinstance(v, (float, np.floating)) else str(v) for v in r) + " |")
    return out


L = ["# 선정 비율 곡선과 BG/NBD 모수 고정 점검 (결과 산출 뒤 추가, 탐색적, 점추정)", "",
     f"- 주 분석 재현: 07 포착률과 일치, 10% 행의 규칙 효과 = 주 분석. 기준 시나리오 = {BASE}", "",
     "## 1. 선정 비율 1~30%", ""]
L += md(cs[["pct", "k", "n_within_1pp", "max_abs_effect", "bgnbd S1 delete→match", "bgnbd S2 include→exclude",
            "rfm S2 include→exclude", "best_method_base", "method_gap_base", "range_max_over_methods"]]) + [""]
L += ["## 2. k = 400~470 확대(주 분석 k = 434)", ""]
zz = zoom.iloc[::5]
L += md(zz) + [""]
for c in zoom.columns[1:]:
    big = zoom[zoom[c].abs() > 1]
    L.append(f"- {c}: |효과| > 1%p인 k {len(big)}개/71 (범위 {zoom[c].min():.2f} ~ {zoom[c].max():.2f})")
L += ["", "## 3. BG/NBD 모수 고정(기준 시나리오 적합값) vs 시나리오마다 재적합", "",
      f"- 기준 모수 r, α, a, b = {', '.join(f'{v:.4g}' for v in np.asarray(P0, float))}",
      f"- 시나리오별 모수 범위: r {pars.r.min():.4g}~{pars.r.max():.4g}, α {pars.alpha.min():.4g}~{pars.alpha.max():.4g}, "
      f"a {pars.a.min():.4g}~{pars.a.max():.4g}, b {pars.b.min():.4g}~{pars.b.max():.4g}", ""]
L += md(fx) + [""]
js = jr.groupby("method")[["swap_refit", "swap_fixed"]].agg(["mean", "max"]).round(2)
js.columns = ["_".join(c) for c in js.columns]
L += ["### 기준 명단 대비 교체 인원(24개 시나리오)", ""] + md(js.reset_index()) + [""]
(XD / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print("완료")
