"""부트스트랩 신뢰구간, 분해 회귀, 사양 곡선, 민감도 분석 (프로포절 4.5)

실행: python code/08_bootstrap_and_sensitivity.py [부트스트랩 횟수, 기본 200]
     (먼저 05_make_scenarios.py, 05_make_scenarios.py 144, 07_targets_and_metrics.py 실행)
입력: output/scenarios/customer_days.parquet, output/scenarios_cap144/customer_days.parquet,
      output/eval/eval_y.parquet, output/eval/populations.parquet
결과:
  output/bootstrap/boot_capture.parquet  복제 × 시나리오 × 방법의 포착률·Jaccard (git 제외)
  output/bootstrap_ci.csv                시나리오 × 방법 포착률·기준 대비 차이·Jaccard의 95% 신뢰구간
  output/rule_effects.csv                규칙 효과(쌍 비교 평균)와 95% 신뢰구간, 민감도별 점추정
  output/decomposition.csv               분해 회귀 제곱합 비중 (방법 × 지표 × 항)
  output/sensitivity.csv                 민감도 분석 시나리오 × 방법 지표
  output/figures/spec_curve.png          사양 곡선
  output/inference_report.md             요약

부트스트랩(4.5): 고객 단위 대응 부트스트랩. 복제마다 U에서 N명을 복원 추출하고(중복 추출은 별개 ID),
  같은 표본을 24개 시나리오 전체에 적용해 RFM 분위 경계·BG/NBD 적합·선정을 다시 한다. 시드 = rc.TIE_SEED.
  BG/NBD가 수렴하지 않은 복제는 제외하고 횟수를 보고한다.
분해 회귀: 취소는 합 대비 2개, 나머지 ±1, 주효과 5 + 이원 상호작용 9. 균형 설계라 항들이 직교하므로
  제곱합 비중이 순서와 무관하다. p값은 계산하지 않는다.
"""
import math
import os
import sys

for _v in ["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"]:  # 병렬 프로세스마다 스레드 1개 (과다 구독 방지)
    os.environ.setdefault(_v, "1")
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rules_config as rc  # noqa: E402
from targeting import METHODS, features, scores, select, tie_hash  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
EV = OUT / "eval"
BOOT = OUT / "bootstrap"; BOOT.mkdir(exist_ok=True)
FIG = OUT / "figures"; FIG.mkdir(exist_ok=True)
B = int(sys.argv[1]) if len(sys.argv) > 1 else 200
SWITCH_ORDER = ["S1", "S2", "S3", "S4"]

ydf = pd.read_parquet(EV / "eval_y.parquet").set_index("customer_id")
pops = pd.read_parquet(EV / "populations.parquet").set_index("customer_id")
U = pd.Index(ydf.index)
U_buy = pd.Index(pops.index[pops["in_U_purchasers"]])
Y = ydf["Y"]
H = pd.Series([tie_hash(c) for c in U], index=U)


def parse(sid):
    p = sid.split("_")
    return {"S1": p[1][3:], "S2": p[2][3:], "S3": p[3][3:], "S4": p[4][3:]}


def load_feats(path, only=None):
    cd = pd.read_parquet(path)
    out = {}
    for sid, d in cd.groupby("scenario"):
        if only is None or only(parse(sid)):
            out[sid] = features(d, U)
    return out


FEATS = load_feats(OUT / "scenarios" / "customer_days.parquet")
SIDS = sorted(FEATS)
BASE = [s for s in SIDS if parse(s) == rc.BASELINE][0]


# ---------------- 공통: 한 모집단에서 24개 시나리오 지표 ----------------
def run_population(feats: dict, pop: pd.Index, k: int, Hs: pd.Series, Ys: pd.Series, base=BASE):
    """반환: DataFrame(scenario, method, capture, jaccard, precision), 수렴 실패 여부."""
    cache, sel, ok, nb = {}, {}, True, 0
    for sid, feat in feats.items():
        f = feat.loc[pop] if not feat.index.equals(pop) else feat
        sc, fit = scores(f, Hs, cache)
        ok &= fit["converged"]
        nb += int(fit.get("boundary", False))
        for m in METHODS:
            sel[(sid, m)] = select(sc, Hs, m, pop, k)
    truth = set(pd.DataFrame({"y": Ys.loc[pop].values, "h": Hs.loc[pop].values}, index=pop)
                .sort_values(["y", "h"], ascending=[False, True]).index[:k])
    tot = Ys.loc[pop].sum()
    rows = []
    for (sid, m), A in sel.items():
        As = set(A)
        Bs = set(sel[(base, m)]) if (base, m) in sel else None
        rows.append({"scenario": sid, "method": m, **parse(sid), "k": k,
                     "capture": Ys.loc[A].sum() / tot,
                     "jaccard": len(As & Bs) / len(As | Bs) if Bs is not None else np.nan,
                     "precision": len(As & truth) / k})
    out = pd.DataFrame(rows)
    out.attrs["boundary_fits"] = nb
    return out, ok


def rule_effects(met: pd.DataFrame, col="capture"):
    """한 규칙만 다른 쌍의 차이 평균 (이진 규칙 12쌍, 취소 수준 간 비교마다 8쌍)."""
    rows = []
    for m, mm in met.groupby("method"):
        key = mm.set_index(SWITCH_ORDER)[col]
        comps = [("S2", "include", "exclude"), ("S3", "none", "cap"), ("S4", "keep", "drop"),
                 ("S1", "delete", "match"), ("S1", "signed", "match"), ("S1", "delete", "signed")]
        for sw, lo, hi in comps:
            j = SWITCH_ORDER.index(sw)
            dif = []
            for idx, v in key.items():
                if idx[j] != lo:
                    continue
                hi_idx = tuple(hi if i == j else x for i, x in enumerate(idx))
                if hi_idx in key.index:
                    dif.append(key[hi_idx] - v)
            if dif:
                rows.append({"method": m, "rule": f"{sw} {lo}→{hi}", "pairs": len(dif), "mean_diff": np.mean(dif),
                             "min_diff": np.min(dif), "max_diff": np.max(dif)})
    return pd.DataFrame(rows)


# ---------------- 주 분석 재계산 (07과 같은지 확인) ----------------
main, _ = run_population(FEATS, U, rc.K_TARGET, H, Y)
m07 = pd.read_csv(OUT / "metrics.csv").query("population == 'U'")
chk = main.merge(m07[["scenario", "method", "capture", "jaccard_vs_baseline"]], on=["scenario", "method"])
same_as_07 = bool(np.allclose(chk["capture_x"], chk["capture_y"]) and np.allclose(chk["jaccard"], chk["jaccard_vs_baseline"]))


# ---------------- 부트스트랩 ----------------
def one_rep(b):
    rng = np.random.default_rng([rc.TIE_SEED, b])
    idx = rng.integers(0, len(U), len(U))
    orig = U.values[idx]
    copy = pd.Series(orig).groupby(orig).cumcount().values
    pid = pd.RangeIndex(len(U))
    Hb = pd.Series([tie_hash(c, int(j)) for c, j in zip(orig, copy)], index=pid)
    Yb = pd.Series(Y.values[idx], index=pid)
    fb = {}
    for sid, feat in FEATS.items():
        f = feat.iloc[idx].copy()
        f.index = pid
        fb[sid] = f
    met, ok = run_population(fb, pid, rc.K_TARGET, Hb, Yb)
    nb = met.attrs.get("boundary_fits", 0)
    met["rep"] = b
    met["boundary_fits"] = nb
    return met, ok


t0 = time.time()
first, ok0 = one_rep(0)
t_rep = time.time() - t0
print(f"부트스트랩 1회 {t_rep:.1f}초 → {B}회 예상 {t_rep * B / 4 / 60:.1f}분 (4코어)", flush=True)
res = [(first, ok0)]
with Pool(4) as pool:
    for i, r_ in enumerate(pool.imap(one_rep, range(1, B), chunksize=5), start=2):
        res.append(r_)
        if i % 20 == 0:
            print(f"  {i}/{B}회 ({time.time() - t0:.0f}초)", flush=True)
failed = [r[0]["rep"].iloc[0] for r in res if not r[1]]
boot = pd.concat([r[0] for r in res if r[1]], ignore_index=True)
boot.to_parquet(BOOT / "boot_capture.parquet", index=False)
n_ok = boot["rep"].nunique()
n_boundary_reps = int((boot.groupby("rep")["boundary_fits"].first() > 0).sum())

bb = boot.merge(boot[boot["scenario"] == BASE][["rep", "method", "capture"]].rename(columns={"capture": "base_cap"}),
                on=["rep", "method"])
bb["diff_vs_base"] = bb["capture"] - bb["base_cap"]
q = lambda s: pd.Series({"lo": s.quantile(0.025), "hi": s.quantile(0.975)})
ci = main.copy()
ci["diff_vs_base"] = ci["capture"] - ci.merge(main[main["scenario"] == BASE][["method", "capture"]], on="method",
                                              suffixes=("", "_b"))["capture_b"].values
for col in ["capture", "diff_vs_base", "jaccard"]:
    c = bb.groupby(["scenario", "method"])[col].apply(q).unstack().add_prefix(f"{col}_").reset_index()
    ci = ci.merge(c, on=["scenario", "method"])
ci.to_csv(OUT / "bootstrap_ci.csv", index=False)

eff_main = rule_effects(main)
eff_boot = pd.concat([rule_effects(g).assign(rep=r) for r, g in boot.groupby("rep")])
eff_ci = eff_boot.groupby(["method", "rule"])["mean_diff"].apply(q).unstack().reset_index()
eff_main = eff_main.merge(eff_ci, on=["method", "rule"]).rename(columns={"lo": "ci_lo", "hi": "ci_hi"})
eff_main["analysis"] = "main"


# ---------------- 분해 회귀 ----------------
def design(df):
    s1 = df["S1"].map({"delete": (1, 0), "signed": (0, 1), "match": (-1, -1)})
    X = {"S1": np.array(s1.tolist(), dtype=float)}
    for sw, lo in [("S2", "include"), ("S3", "none"), ("S4", "keep")]:
        X[sw] = np.where(df[sw] == lo, -1.0, 1.0)[:, None]
    groups = dict(X)
    names = list(X)
    for i in range(4):
        for j in range(i + 1, 4):
            a, b_ = X[names[i]], X[names[j]]
            groups[f"{names[i]}×{names[j]}"] = np.column_stack([a[:, p] * b_[:, q_] for p in range(a.shape[1])
                                                                for q_ in range(b_.shape[1])])
    return groups


def decompose(df, col):
    y = df[col].values.astype(float)
    g = design(df)
    rss = lambda cols: np.sum((y - np.column_stack([np.ones(len(y))] + cols) @
                               np.linalg.lstsq(np.column_stack([np.ones(len(y))] + cols), y, rcond=None)[0]) ** 2)
    full = rss(list(g.values()))
    tss = np.sum((y - y.mean()) ** 2)
    rows = [{"term": t, "df": v.shape[1], "ss_share": (rss([w for u, w in g.items() if u != t]) - full) / tss if tss > 0 else np.nan}
            for t, v in g.items()]
    rows = [dict(r_, ss_share=0.0 if abs(r_["ss_share"]) < 1e-9 else r_["ss_share"]) for r_ in rows]
    rows.append({"term": "잔차(삼원 이상)", "df": len(y) - 1 - sum(v.shape[1] for v in g.values()),
                 "ss_share": full / tss if tss > 0 else np.nan})
    return pd.DataFrame(rows)


dec = pd.concat([decompose(mm, col).assign(method=m, metric=col)
                 for m, mm in main.groupby("method") for col in ["capture", "jaccard"]])
dec.to_csv(OUT / "decomposition.csv", index=False)


# ---------------- 민감도 분석 ----------------
sens, eff_sens = [], []


def add_sens(name, met):
    met = met.assign(analysis=name)
    sens.append(met)
    eff_sens.append(rule_effects(met).assign(analysis=name))


for pct in [0.05, 0.20]:
    add_sens(f"target_{int(pct * 100)}pct", run_population(FEATS, U, math.ceil(pct * len(U)), H, Y)[0])
top = Y.sort_values(ascending=False).index
for j in [1, 2]:
    popj = U.drop(top[:j])
    fj = {s: f.loc[popj] for s, f in FEATS.items()}
    add_sens(f"drop_top{j}_eval", run_population(fj, popj, math.ceil(0.1 * len(popj)), H, Y)[0])
add_sens("U_purchasers", run_population({s: f.loc[U_buy] for s, f in FEATS.items()}, U_buy,
                                        rc.SENSITIVITY_U_PURCHASERS[1], H, Y)[0])
F144 = load_feats(OUT / "scenarios_cap144" / "customer_days.parquet")
add_sens("cap144", run_population(F144, U, rc.K_TARGET, H, Y)[0])
sens_df = pd.concat(sens, ignore_index=True)
sens_df.to_csv(OUT / "sensitivity.csv", index=False)
eff_all = pd.concat([eff_main] + eff_sens, ignore_index=True)
eff_all.to_csv(OUT / "rule_effects.csv", index=False)


# ---------------- 사양 곡선 ----------------
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

for fp in font_manager.findSystemFonts():
    if "NanumGothic.ttf" in fp:
        font_manager.fontManager.addfont(fp)
        plt.rcParams["font.family"] = "NanumGothic"
plt.rcParams["axes.unicode_minus"] = False
LABEL = {"past_sales": "과거 매출", "purchase_days": "과거 구매일 수", "rfm": "RFM", "bgnbd": "BG/NBD",
         "bgnbd_spend": "BG/NBD × 지출"}
COLOR = {"past_sales": "#257de0", "purchase_days": "#f47230", "rfm": "#00b894", "bgnbd": "#f2a600",
         "bgnbd_spend": "#ee7fac"}
MARK = {"past_sales": "o", "purchase_days": "s", "rfm": "^", "bgnbd": "D", "bgnbd_spend": "v"}
LEVEL = {"S1": [("delete", "(a) 삭제"), ("signed", "(b) 부호 합산"), ("match", "(c) 매칭")],
         "S2": [("include", "유지"), ("exclude", "제외")], "S3": [("none", "미적용"), ("cap", "600 상한")],
         "S4": [("keep", "유지"), ("drop", "제거")]}
SWNAME = {"S1": "취소", "S2": "비상품", "S3": "수량 상한", "S4": "중복"}
TEXT, GRID = "#333333", "#e6e6e6"

spec = ci.sort_values("capture").reset_index(drop=True)
nrow = sum(len(v) for v in LEVEL.values())
fig, (ax, ax2) = plt.subplots(2, 1, figsize=(11, 7.2), sharex=True, gridspec_kw={"height_ratios": [2.3, 1.4], "hspace": 0.05})
for m in METHODS:
    s = spec[spec["method"] == m]
    ax.vlines(s.index, s["capture_lo"] * 100, s["capture_hi"] * 100, color=COLOR[m], lw=1, alpha=0.55)
    ax.scatter(s.index, s["capture"] * 100, color=COLOR[m], marker=MARK[m], s=34, edgecolor="white", linewidth=1,
               zorder=3, label=LABEL[m])
bidx = spec[spec["scenario"] == BASE].index
ax.scatter(bidx, spec.loc[bidx, "capture"] * 100, s=110, facecolor="none", edgecolor=TEXT, linewidth=1.2, zorder=4,
           label="기준 시나리오")
ax.set_ylabel("포착률 (%)", color=TEXT)
ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True)
for sp in ["top", "right"]:
    ax.spines[sp].set_visible(False)
ax.legend(loc="upper left", frameon=False, ncol=3, fontsize=9)
ax.set_title(f"사양 곡선: 24개 정제 시나리오 × 5개 선정 방법의 평가기간 매출 포착률 (95% 부트스트랩 구간, {n_ok}회)",
             loc="left", fontsize=11, color=TEXT)
ylabels, r = [], 0
for sw in SWITCH_ORDER:
    for lv, lab in LEVEL[sw]:
        hit = spec.index[spec[sw] == lv]
        ax2.scatter(hit, [r] * len(hit), marker="|", s=40, color=[COLOR[m] for m in spec.loc[hit, "method"]])
        ylabels.append(f"{SWNAME[sw]}: {lab}")
        r += 1
ax2.set_yticks(range(nrow)); ax2.set_yticklabels(ylabels, fontsize=8.5, color=TEXT)
ax2.set_ylim(nrow - 0.5, -0.5)
ax2.set_xlabel("명세 (포착률 오름차순)", color=TEXT)
for y_ in [2.5, 4.5, 6.5]:
    ax2.axhline(y_, color=GRID, lw=0.8)
for sp in ["top", "right"]:
    ax2.spines[sp].set_visible(False)
fig.savefig(FIG / "spec_curve.png", dpi=200, bbox_inches="tight", facecolor="white")


# ---------------- 보고서 ----------------
def md(df, pct_cols=()):
    out = ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * len(df.columns)]
    for r_ in df.itertuples(index=False):
        cells = []
        for c, v in zip(df.columns, r_):
            if c in pct_cols and isinstance(v, (float, np.floating)):
                cells.append(f"{v * 100:.2f}")
            elif isinstance(v, (float, np.floating)):
                cells.append(f"{v:.3f}")
            else:
                cells.append(str(v))
        out.append("| " + " | ".join(cells) + " |")
    return out


em = eff_main.copy()
em["method"] = em["method"].map(LABEL)
base_ci = ci[ci["scenario"] == BASE][["method", "capture", "capture_lo", "capture_hi"]].copy()
base_ci["method"] = base_ci["method"].map(LABEL)
dec_c = dec[dec["metric"] == "capture"].pivot(index="term", columns="method", values="ss_share")[METHODS]
dec_c = dec_c.reindex(["S1", "S2", "S3", "S4", "S1×S2", "S1×S3", "S1×S4", "S2×S3", "S2×S4", "S3×S4", "잔차(삼원 이상)"])
dec_c.columns = [LABEL[c] for c in dec_c.columns]
sens_range = sens_df.groupby(["analysis", "method"])["capture"].agg(["min", "max"]).reset_index()
sens_range = sens_range.merge(sens_df[sens_df["scenario"] == BASE][["analysis", "method", "capture"]]
                              .rename(columns={"capture": "baseline"}), on=["analysis", "method"])
sens_range["method"] = sens_range["method"].map(LABEL)
key_rules = eff_all[eff_all["rule"].isin(["S1 delete→match", "S2 include→exclude", "S3 none→cap"])] \
    .pivot_table(index=["method", "rule"], columns="analysis", values="mean_diff").reset_index()
key_rules["method"] = key_rules["method"].map(LABEL)
cols = ["method", "rule", "main", "target_5pct", "target_20pct", "drop_top1_eval", "drop_top2_eval", "U_purchasers", "cap144"]
key_rules = key_rules[cols]

lines = ["# 부트스트랩, 분해 회귀, 사양 곡선, 민감도 분석", "",
         f"- 부트스트랩: 고객 단위 대응 {B}회 시도, BG/NBD 수렴 실패로 제외 {len(failed)}회, 사용 {n_ok}회 (1회 {t_rep:.1f}초). "
         f"BG/NBD가 경계 해(a + b > 10⁴)로 수렴한 시나리오가 있는 복제 {n_boundary_reps}회 (D9)",
         f"- 주 분석 재계산이 07의 metrics.csv와 같음: {'PASS' if same_as_07 else 'FAIL'}",
         "- 포착률·차이는 %, 구간은 2.5~97.5 백분위", "",
         "## 기준 시나리오 포착률과 95% 구간", ""] + md(base_ci, pct_cols=("capture", "capture_lo", "capture_hi"))
lines += ["", "## 규칙 효과: 한 규칙만 다른 쌍의 포착률 차이 평균 (%p)과 95% 구간", ""]
lines += md(em[["method", "rule", "pairs", "mean_diff", "ci_lo", "ci_hi", "min_diff", "max_diff"]],
            pct_cols=("mean_diff", "ci_lo", "ci_hi", "min_diff", "max_diff"))
lines += ["", "## 분해 회귀: 포착률 제곱합 비중 (24개 시나리오, 방법별)", "",
          "효과 크기 분해에만 쓴다. 24개 값은 같은 자료에서 나온 계산값이라 p값은 해석하지 않는다.", ""]
lines += md(dec_c.reset_index())
lines += ["", "## 민감도 분석: 포착률 범위 (24개 시나리오)", ""] + md(sens_range, pct_cols=("min", "max", "baseline"))
lines += ["", "## 민감도 분석: 주요 규칙 효과 (쌍 비교 평균, %p)", "",
          "main = 주 분석, target = 타깃 비율, drop_top = 평가기간 Y 상위 고객 제외, U_purchasers = 68명 제외, cap144 = 상한 144", ""]
lines += md(key_rules, pct_cols=tuple(cols[2:]))
lines += ["", "그림: output/figures/spec_curve.png"]
(OUT / "inference_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
