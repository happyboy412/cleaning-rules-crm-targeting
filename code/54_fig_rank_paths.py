"""그림: 핵심 고객의 순위 이동 경로 4단계 (D49, 원고 그림 1 교체).
입력: output/reviewer_checks/review4/rank_paths.csv (code/52 R4-4).
출력: output/figures/rank_paths.png(한국어), output/figures/rank_paths_en.png(영문), 300dpi.
실행: python code/54_fig_rank_paths.py
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib import font_manager  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
P = pd.read_csv(ROOT / "output" / "reviewer_checks" / "review4" / "rank_paths.csv")
FIG = ROOT / "output" / "figures"
TEXT, GRID, INK, MUTED = "#333333", "#e6e6e6", "#257de0", "#8a8a8a"
STATES = ["r1_A", "r2_own_fixed", "r3_all_fixed", "r4_B_refit"]
LAB = {
    "en": dict(states=["A: initial records", "Own records changed\n(others, fit as in A)",
                       "All records changed\n(fit as in A)", "All records changed,\nrefit"],
               x="Rank (left = higher)", sel="selected", out="not selected", cut="last selected rank",
               titles={("main", 17450, "bgnbd"): "UK customer A · BG/NBD · cancellations: deletion → matching",
                       ("main", 12415, "bgnbd"): "UK customer B · BG/NBD · non-product lines: included → excluded",
                       ("main", 12415, "rfm"): "UK customer B · RFM · non-product lines: included → excluded",
                       ("Olist", 95535, "bgnbd_spend"): "Olist customer · BG/NBD × past spend · all orders → delivered only"}),
    "ko": dict(states=["A: 처음 기록", "본인 기록만 변경\n(다른 고객·모수는 A)", "모든 기록 변경\n(모수는 A)", "모든 기록 변경,\n재적합"],
               x="순위 (왼쪽일수록 높음)", sel="선정", out="미선정", cut="마지막 선정 순위",
               titles={("main", 17450, "bgnbd"): "영국 고객 A · BG/NBD · 취소: 삭제 → 매칭",
                       ("main", 12415, "bgnbd"): "영국 고객 B · BG/NBD · 비상품 줄: 포함 → 제외",
                       ("main", 12415, "rfm"): "영국 고객 B · RFM · 비상품 줄: 포함 → 제외",
                       ("Olist", 95535, "bgnbd_spend"): "Olist 고객 · BG/NBD × 과거 매출 · 전체 주문 → 배송 완료만"}),
}


def draw(lang):
    if lang == "ko":
        for fp in font_manager.findSystemFonts():
            if "NanumGothic.ttf" in fp:
                font_manager.fontManager.addfont(fp)
                plt.rcParams["font.family"] = "NanumGothic"
    else:
        plt.rcParams["font.family"] = "DejaVu Sans"
    plt.rcParams["axes.unicode_minus"] = False
    lb = LAB[lang]
    fig, axes = plt.subplots(len(P), 1, figsize=(8.6, 2.3 * len(P)), sharex=False)
    for ax, r in zip(axes, P.itertuples()):
        ranks = [getattr(r, s) for s in STATES]
        k = r.k
        lo, hi = min(ranks + [k]), max(ranks + [k])
        pad = max(40, 0.35 * (hi - lo))
        ax.set_xlim(lo - pad, hi + pad)  # 왼쪽 = 높은 순위(작은 번호)
        ys = list(range(len(STATES)))[::-1]
        ax.axvline(k + 0.5, color=TEXT, lw=1, ls="--", zorder=1)
        ax.plot(ranks, ys, color=GRID, lw=2, zorder=2)
        for x, y in zip(ranks, ys):
            sel = x <= k
            ax.scatter([x], [y], s=70, zorder=3, facecolor=INK if sel else "white", edgecolor=INK, linewidth=2)
            ax.annotate(f"{x:,}", (x, y), xytext=(0, 7), textcoords="offset points", ha="center", va="bottom",
                        fontsize=8.5, color=TEXT)
        ax.set_yticks(ys)
        ax.set_yticklabels(lb["states"], fontsize=8, color=TEXT)
        ax.set_ylim(-0.6, len(STATES) - 0.2)
        ax.set_title(lb["titles"][(r.unit, int(r.customer), r.method)] + f"  (k = {k:,})", loc="left", fontsize=9.5,
                     color=TEXT)
        ax.tick_params(axis="x", labelsize=8, colors=TEXT)
        for sp in ("top", "right", "left"):
            ax.spines[sp].set_visible(False)
        ax.spines["bottom"].set_color(MUTED)
        ax.grid(axis="x", color=GRID, lw=0.6)
        ax.set_axisbelow(True)
    axes[-1].set_xlabel(lb["x"], fontsize=9, color=TEXT)
    h = [plt.Line2D([], [], marker="o", ls="", markersize=8, markerfacecolor=INK, markeredgecolor=INK, label=lb["sel"]),
         plt.Line2D([], [], marker="o", ls="", markersize=8, markerfacecolor="white", markeredgecolor=INK, markeredgewidth=2,
                    label=lb["out"]),
         plt.Line2D([], [], color=TEXT, ls="--", lw=1, label=lb["cut"])]
    fig.legend(handles=h, loc="upper center", ncol=3, frameon=False, fontsize=9, bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    out = FIG / ("rank_paths_en.png" if lang == "en" else "rank_paths.png")
    fig.savefig(out, dpi=300)
    plt.close(fig)
    print(out)


if __name__ == "__main__":
    for lg in sys.argv[1:] or ["en", "ko"]:
        draw(lg)
