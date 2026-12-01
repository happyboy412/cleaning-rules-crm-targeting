"""23. 영문 원고용 그림 2개를 저장된 결과에서 다시 그림 (새 계산 없음)

08의 사양 곡선과 13의 변동 크기 그림을 같은 자료·같은 모양으로, 글자만 영어로 그린다.
실행: python code/23_figures_en.py   (먼저 07, 08 실행)
입력: output/metrics.csv, output/bootstrap_ci.csv
결과: output/figures/spec_curve_en.png, output/figures/variation_magnitude_en.png
"""
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
FIG = OUT / "figures"
METHODS = ["past_sales", "purchase_days", "rfm", "bgnbd", "bgnbd_spend"]
BASE_KEY = "S1-match_S2-exclude_S3-none_S4-keep"
N_BOOT = 200  # output/inference_report.md: 200회 사용
plt.rcParams["axes.unicode_minus"] = False
TEXT, GRID = "#333333", "#e6e6e6"

met = pd.read_csv(OUT / "metrics.csv").query("population == 'U'")
ci = pd.read_csv(OUT / "bootstrap_ci.csv")
BASE = ci.loc[ci["scenario"].str.contains(BASE_KEY), "scenario"].iloc[0]

# ---------------- Figure 1: specification curve ----------------
LABEL = {"past_sales": "Past sales", "purchase_days": "Purchase days", "rfm": "RFM", "bgnbd": "BG/NBD",
         "bgnbd_spend": "BG/NBD × spend"}
COLOR = {"past_sales": "#257de0", "purchase_days": "#f47230", "rfm": "#00b894", "bgnbd": "#f2a600",
         "bgnbd_spend": "#ee7fac"}
MARK = {"past_sales": "o", "purchase_days": "s", "rfm": "^", "bgnbd": "D", "bgnbd_spend": "v"}
LEVEL = {"S1": [("delete", "(a) delete"), ("signed", "(b) signed sum"), ("match", "(c) match")],
         "S2": [("include", "keep"), ("exclude", "exclude")], "S3": [("none", "none"), ("cap", "cap at 600")],
         "S4": [("keep", "keep"), ("drop", "drop")]}
SWNAME = {"S1": "Cancellations", "S2": "Non-product", "S3": "Quantity cap", "S4": "Duplicates"}

spec = ci.sort_values("capture").reset_index(drop=True)
nrow = sum(len(v) for v in LEVEL.values())
fig, (ax, ax2) = plt.subplots(2, 1, figsize=(11, 7.2), sharex=True,
                              gridspec_kw={"height_ratios": [2.3, 1.4], "hspace": 0.05})
for m in METHODS:
    s = spec[spec["method"] == m]
    ax.vlines(s.index, s["capture_lo"] * 100, s["capture_hi"] * 100, color=COLOR[m], lw=1, alpha=0.55)
    ax.scatter(s.index, s["capture"] * 100, color=COLOR[m], marker=MARK[m], s=34, edgecolor="white", linewidth=1,
               zorder=3, label=LABEL[m])
bidx = spec[spec["scenario"] == BASE].index
ax.scatter(bidx, spec.loc[bidx, "capture"] * 100, s=110, facecolor="none", edgecolor=TEXT, linewidth=1.2, zorder=4,
           label="Reference scenario")
ax.set_ylabel("Capture rate (%)", color=TEXT)
ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True)
for sp in ["top", "right"]:
    ax.spines[sp].set_visible(False)
ax.legend(loc="upper left", frameon=False, ncol=3, fontsize=9)
ax.set_title(f"Next-year revenue capture of 24 cleaning scenarios × 5 selection methods "
             f"(95% bootstrap intervals, {N_BOOT} replicates)", loc="left", fontsize=11, color=TEXT)
ylabels, r = [], 0
for sw in ["S1", "S2", "S3", "S4"]:
    for lv, lab in LEVEL[sw]:
        hit = spec.index[spec[sw] == lv]
        ax2.scatter(hit, [r] * len(hit), marker="|", s=40, color=[COLOR[m] for m in spec.loc[hit, "method"]])
        ylabels.append(f"{SWNAME[sw]}: {lab}")
        r += 1
ax2.set_yticks(range(nrow)); ax2.set_yticklabels(ylabels, fontsize=8.5, color=TEXT)
ax2.set_ylim(nrow - 0.5, -0.5)
ax2.set_xlabel("Specification (sorted by capture rate)", color=TEXT)
for y_ in [2.5, 4.5, 6.5]:
    ax2.axhline(y_, color=GRID, lw=0.8)
for sp in ["top", "right"]:
    ax2.spines[sp].set_visible(False)
fig.savefig(FIG / "spec_curve_en.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.close(fig)

# ---------------- Figure 2: variation magnitude ----------------
LABEL2 = dict(LABEL, bgnbd_spend="BG/NBD × past spend")
b = met[met["scenario"] == BASE].set_index("method")
bci = ci[ci["scenario"] == BASE].set_index("method")
C_CLEAN, C_BOOT, C_METHOD = "#257de0", "#f47230", "#00b894"
fig, ax = plt.subplots(figsize=(9, 4.2))
y = np.arange(len(METHODS))[::-1]
for i, m in enumerate(METHODS):
    g = met[met["method"] == m]
    ax.plot([bci.loc[m, "capture_lo"] * 100, bci.loc[m, "capture_hi"] * 100], [y[i] - 0.18] * 2, color=C_BOOT, lw=6,
            solid_capstyle="round", alpha=0.55, label="Sampling variation (95% bootstrap interval)" if i == 0 else None)
    ax.plot([g["capture"].min() * 100, g["capture"].max() * 100], [y[i] + 0.18] * 2, color=C_CLEAN, lw=6,
            solid_capstyle="round", label="Cleaning variation (range over 24 scenarios)" if i == 0 else None)
    ax.scatter([b.loc[m, "capture"] * 100], [y[i] + 0.18], s=46, color="white", edgecolor=TEXT, zorder=3,
               label="Reference scenario" if i == 0 else None)
ax.axvspan(b["capture"].min() * 100, b["capture"].max() * 100, color=C_METHOD, alpha=0.10, lw=0,
           label="Method gap (range of 5 methods, reference scenario)")
ax.set_yticks(y); ax.set_yticklabels([LABEL2[m] for m in METHODS], color=TEXT)
ax.set_xlabel("Next-year revenue capture rate (%)", color=TEXT)
ax.grid(axis="x", color=GRID, lw=0.8); ax.set_axisbelow(True)
for sp in ["top", "right", "left"]:
    ax.spines[sp].set_visible(False)
ax.tick_params(axis="y", length=0)
ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, frameon=False, fontsize=9)
fig.savefig(FIG / "variation_magnitude_en.png", dpi=200, bbox_inches="tight", facecolor="white")
print("saved:", FIG / "spec_curve_en.png", FIG / "variation_magnitude_en.png")
