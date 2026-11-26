"""정제 선택에 따른 변동은 충분히 큰가: 이미 계산한 결과를 실무 단위와 비교 기준으로 정리 (2026-11-26 교수님 피드백, D13)

새 분석이 아니라 07·08·10의 결과를 다시 묶는다. 사전 고정된 주 분석 값은 바뀌지 않는다.
실행: python code/13_variation_magnitude.py   (먼저 07, 08, 10 실행)
입력: output/metrics.csv, output/bootstrap_ci.csv, output/sensitivity.csv, output/extra_late_customers.csv, output/rule_effects.csv
결과: output/variation_magnitude.md, output/variation_magnitude.csv, output/figures/variation_magnitude.png

용어(교수님 피드백 반영): '포착률' = 다음 해 매출 중 선정 고객이 차지하는 몫. '적중률' = precision@10%,
  다음 해 매출 상위 10% 고객(434명) 중 명단에 든 비율. 둘 다 '다음 해 고매출 고객을 얼마나 잘 구분하나'를 잰다.
비교 기준
  (가) 정제 변동: 24개 시나리오 사이 범위(최대 − 최소), 기준 대비 명단 교체 인원
  (나) 방법 차이: 같은 기준 시나리오에서 5개 방법 사이 범위
  (다) 표본 변동: 기준 시나리오 포착률의 95% 부트스트랩 구간 폭
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rules_config as rc  # noqa: E402
from targeting import METHODS  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
LABEL = {"past_sales": "과거 매출", "purchase_days": "과거 구매일 수", "rfm": "RFM", "bgnbd": "BG/NBD",
         "bgnbd_spend": "BG/NBD × 과거 지출"}

met = pd.read_csv(OUT / "metrics.csv").query("population == 'U'")
ci = pd.read_csv(OUT / "bootstrap_ci.csv")
sens = pd.read_csv(OUT / "sensitivity.csv")
late = pd.read_csv(OUT / "extra_late_customers.csv")
eff = pd.read_csv(OUT / "rule_effects.csv").query("analysis == 'main'")
UY = met["U_Y"].iloc[0]
K = rc.K_TARGET
BASE = met.loc[met["scenario"].str.contains("S1-match_S2-exclude_S3-none_S4-keep"), "scenario"].iloc[0]
b = met[met["scenario"] == BASE].set_index("method")
bci = ci[ci["scenario"] == BASE].set_index("method")

rows = []
for m in METHODS:
    g = met[met["method"] == m]
    big = eff[eff["method"] == m].assign(a=lambda d: d["mean_diff"].abs()).sort_values("a").iloc[-1]
    rows.append({
        "방법": LABEL[m],
        "기준 포착률(%)": b.loc[m, "capture"] * 100,
        "정제 범위(%p)": (g["capture"].max() - g["capture"].min()) * 100,
        "정제 범위(£)": (g["capture"].max() - g["capture"].min()) * UY,
        "최대 교체 인원(434명 중)": int(round(g["replace_rate"].max() * K)),
        "최소 Jaccard": g["jaccard_vs_baseline"].min(),
        "적중률 범위(%p)": (g["precision_at_10"].max() - g["precision_at_10"].min()) * 100,
        "적중 고객 수 범위(명)": int(round((g["precision_at_10"].max() - g["precision_at_10"].min()) * K)),
        "가장 큰 규칙 효과": f"{big['rule']} {big['mean_diff'] * 100:+.2f}%p [{big['ci_lo'] * 100:+.2f}, {big['ci_hi'] * 100:+.2f}]",
        "표본 변동: 95% 구간 폭(%p)": (bci.loc[m, "capture_hi"] - bci.loc[m, "capture_lo"]) * 100,
    })
tab = pd.DataFrame(rows)
method_gap = (b["capture"].max() - b["capture"].min())
tab["정제 범위 ÷ 방법 차이"] = tab["정제 범위(%p)"] / (method_gap * 100)
tab["정제 범위 ÷ 표본 구간 폭"] = tab["정제 범위(%p)"] / tab["표본 변동: 95% 구간 폭(%p)"]
tab.to_csv(OUT / "variation_magnitude.csv", index=False)

# 변동이 커지는 조건: 분석별 24개 시나리오 포착률 범위(%p)
cond = {"주 분석 (U, 10%)": met.assign(analysis="main")}
for a, name in [("target_5pct", "타깃 5%"), ("target_20pct", "타깃 20%"), ("drop_top2_eval", "다음 해 상위 2명 제외"),
                ("U_purchasers", "U' (68명 제외)"), ("cap144", "수량 상한 144")]:
    cond[name] = sens[sens["analysis"] == a]
cond["첫 관측 2010-03 이후 고객"] = late
crow = []
for name, d in cond.items():
    r = {"조건": name}
    for m in METHODS:
        g = d[d["method"] == m]
        r[LABEL[m]] = (g["capture"].max() - g["capture"].min()) * 100
    crow.append(r)
ctab = pd.DataFrame(crow)


def md(df):
    out = ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * len(df.columns)]
    for r in df.itertuples(index=False):
        cells = []
        for c, v in zip(df.columns, r):
            if isinstance(v, (float, np.floating)):
                cells.append(f"{v:,.0f}" if "£" in c else f"{v:.2f}" if "%" in c or "÷" in c or "Jaccard" in c else f"{v:.2f}")
            else:
                cells.append(f"{v:,}" if isinstance(v, (int, np.integer)) else str(v))
        out.append("| " + " | ".join(cells) + " |")
    return out


best = b["capture"].idxmax(); worst = b["capture"].idxmin()
lines = ["# 정제 선택에 따른 변동은 충분히 큰가 (D13)", "",
         f"- 다음 해(평가기간) U 전체 매출: £{UY:,.0f}. 포착률 1%p ≈ £{UY / 100:,.0f}",
         f"- 방법 차이(기준 시나리오): {LABEL[best]} {b.loc[best, 'capture'] * 100:.1f}% − {LABEL[worst]} {b.loc[worst, 'capture'] * 100:.1f}% "
         f"= {method_gap * 100:.1f}%p (£{method_gap * UY:,.0f})",
         "- 정제 범위 = 24개 시나리오 포착률의 최대 − 최소. 가장 큰 규칙 효과 = 한 규칙만 다른 쌍의 평균 차이 [95% 부트스트랩 구간]", "",
         "## 방법별 변동 크기", ""] + md(tab)
lines += ["", "## 조건별 정제 범위(%p): 어디서 변동이 커지나", ""] + md(ctab)
lines += ["", "## 요약 문장 (원고용)", "",
          f"정제 선택 24가지에 따른 포착률 범위는 방법별로 {tab['정제 범위(%p)'].min():.1f}~{tab['정제 범위(%p)'].max():.1f}%p"
          f"(£{tab['정제 범위(£)'].min():,.0f}~£{tab['정제 범위(£)'].max():,.0f})였고, 434명 명단 중 최대 {tab['최대 교체 인원(434명 중)'].max()}명이 바뀌었다. "
          f"이는 같은 자료에서 선정 방법을 바꿀 때의 차이({method_gap * 100:.1f}%p)의 "
          f"{tab['정제 범위 ÷ 방법 차이'].min() * 100:.0f}~{tab['정제 범위 ÷ 방법 차이'].max() * 100:.0f}%, "
          f"표본 변동(95% 구간 폭 {tab['표본 변동: 95% 구간 폭(%p)'].min():.0f}~{tab['표본 변동: 95% 구간 폭(%p)'].max():.0f}%p)의 "
          f"{tab['정제 범위 ÷ 표본 구간 폭'].min() * 100:.0f}~{tab['정제 범위 ÷ 표본 구간 폭'].max() * 100:.0f}% 수준이었다. "
          "다만 변동은 방법과 고객 유형에 따라 고르지 않았다."]
(OUT / "variation_magnitude.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

# ---------------- 그림: 방법별 세 가지 변동 비교 ----------------
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

for fp in font_manager.findSystemFonts():
    if "NanumGothic.ttf" in fp:
        font_manager.fontManager.addfont(fp)
        plt.rcParams["font.family"] = "NanumGothic"
plt.rcParams["axes.unicode_minus"] = False
TEXT, GRID = "#333333", "#e6e6e6"
C_CLEAN, C_BOOT, C_METHOD = "#257de0", "#f47230", "#00b894"
fig, ax = plt.subplots(figsize=(9, 4.2))
y = np.arange(len(METHODS))[::-1]
for i, m in enumerate(METHODS):
    g = met[met["method"] == m]
    ax.plot([bci.loc[m, "capture_lo"] * 100, bci.loc[m, "capture_hi"] * 100], [y[i] - 0.18] * 2, color=C_BOOT, lw=6,
            solid_capstyle="round", alpha=0.55, label="표본 변동 (95% 부트스트랩 구간)" if i == 0 else None)
    ax.plot([g["capture"].min() * 100, g["capture"].max() * 100], [y[i] + 0.18] * 2, color=C_CLEAN, lw=6,
            solid_capstyle="round", label="정제 변동 (24개 시나리오 범위)" if i == 0 else None)
    ax.scatter([b.loc[m, "capture"] * 100], [y[i] + 0.18], s=46, color="white", edgecolor=TEXT, zorder=3,
               label="기준 시나리오" if i == 0 else None)
ax.axvspan(b["capture"].min() * 100, b["capture"].max() * 100, color=C_METHOD, alpha=0.10, lw=0,
           label="방법 차이 (기준 시나리오의 5개 방법 범위)")
ax.set_yticks(y); ax.set_yticklabels([LABEL[m] for m in METHODS], color=TEXT)
ax.set_xlabel("다음 해 매출 포착률 (%)", color=TEXT)
ax.grid(axis="x", color=GRID, lw=0.8); ax.set_axisbelow(True)
for sp in ["top", "right", "left"]:
    ax.spines[sp].set_visible(False)
ax.tick_params(axis="y", length=0)
ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, frameon=False, fontsize=9)
fig.savefig(OUT / "figures" / "variation_magnitude.png", dpi=200, bbox_inches="tight", facecolor="white")
print("\n".join(lines))
