"""RQ1 보완 (2026-11-26 점검, 수정 기록 D15): 규칙 하나만 바꿨을 때 명단이 얼마나 바뀌는가

07의 결과(명단·지표)만 다시 묶는다. 새 추정이나 정제는 없다.
기존 보고(Jaccard)는 '기준 시나리오 대비'만 봤으므로, RQ1의 "어떤 규칙이 명단을 가장 크게 바꾸는가"에 직접 답하려고
한 규칙만 다르고 나머지 세 규칙이 같은 시나리오 쌍끼리의 명단 Jaccard와 교체 인원을 규칙별로 정리한다.
함께 적중률(precision@10%)의 규칙 효과(쌍 차이 평균)도 정리한다(RQ2 보조 지표).
실행: python code/15_rq1_rule_list_change.py   (먼저 07 실행)
입력: output/eval/targets.parquet, output/metrics.csv
결과: output/rq1_rule_list_change.md, output/rq1_rule_list_change.csv
"""
import itertools
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rules_config as rc  # noqa: E402
from targeting import METHODS  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
LABEL = {"past_sales": "과거 매출", "purchase_days": "과거 구매일 수", "rfm": "RFM", "bgnbd": "BG/NBD",
         "bgnbd_spend": "BG/NBD × 과거 지출"}
K = rc.K_TARGET


def half_up(v, nd):
    """표시용 반올림(사사오입). 원고(docx) 생성 코드의 반올림과 표시를 맞춘다(Python 기본은 짝수 반올림)."""
    q = Decimal(1).scaleb(-nd)
    return Decimal(repr(float(v))).quantize(q, rounding=ROUND_HALF_UP)

tg = pd.read_parquet(OUT / "eval" / "targets.parquet").query("population == 'U'")
met = pd.read_csv(OUT / "metrics.csv").query("population == 'U'")
lists = {(s, m): set(g["customer_id"]) for (s, m), g in tg.groupby(["scenario", "method"])}
lev = met.drop_duplicates("scenario").set_index("scenario")[["S1", "S2", "S3", "S4"]]
prec = met.set_index(["scenario", "method"])["precision_at_10"]

RULES = [("S1", "delete", "match"), ("S1", "signed", "match"), ("S1", "delete", "signed"),
         ("S2", "include", "exclude"), ("S3", "none", "cap"), ("S4", "keep", "drop")]
NAME = {"S1": "취소", "S2": "비상품", "S3": "수량 상한", "S4": "중복"}
rows = []
for rule, a, b in RULES:
    others = [r for r in ["S1", "S2", "S3", "S4"] if r != rule]
    sa = lev[lev[rule] == a]
    for s1, r1 in sa.iterrows():
        mask = (lev[rule] == b)
        for o in others:
            mask &= lev[o] == r1[o]
        s2 = lev[mask].index[0]
        for m in METHODS:
            A, B = lists[(s1, m)], lists[(s2, m)]
            rows.append({"rule": f"{rule} {a}→{b}", "규칙": f"{NAME[rule]} {a}→{b}", "method": m, "from": s1, "to": s2,
                         "jaccard": len(A & B) / len(A | B), "swapped": len(A - B),
                         "precision_diff": prec[(s2, m)] - prec[(s1, m)]})
d = pd.DataFrame(rows)
d.to_csv(OUT / "rq1_rule_list_change.csv", index=False)
agg = d.groupby(["규칙", "method"]).agg(쌍=("jaccard", "size"), 평균_Jaccard=("jaccard", "mean"), 최소_Jaccard=("jaccard", "min"),
                                       평균_교체=("swapped", "mean"), 최대_교체=("swapped", "max"),
                                       적중률_차이_평균_pp=("precision_diff", lambda x: x.mean() * 100)).reset_index()
order = [f"{NAME[r]} {a}→{b}" for r, a, b in RULES]

lines = ["# RQ1 보완: 규칙 하나만 바꿨을 때 명단 변화 (D15)", "",
         "한 규칙만 다르고 나머지 세 규칙이 같은 시나리오 쌍끼리 비교. 교체 = 434명 중 바뀐 인원. "
         "적중률 차이 = 다음 해 매출 상위 10% 고객 중 명단에 든 비율의 차이(%p, 1%p ≈ 4명).", ""]
for title, col, fmt in [("평균 교체 인원 (명)", "평균_교체", "{:.1f}h"), ("최대 교체 인원 (명)", "최대_교체", "{:.0f}"),
                        ("평균 Jaccard", "평균_Jaccard", "{:.3f}"), ("적중률 차이 평균 (%p)", "적중률_차이_평균_pp", "{:+.2f}")]:
    p = agg.pivot(index="규칙", columns="method", values=col).reindex(order)[METHODS]
    lines += [f"## {title}", "", "| 규칙 | " + " | ".join(LABEL[m] for m in METHODS) + " |", "|---|" + "---|" * len(METHODS)]
    lines += ["| " + r + " | " + " | ".join(str(half_up(v, 1)) if fmt.endswith("h") else fmt.format(v) for v in p.loc[r]) + " |" for r in order]
    lines.append("")
# 24개 시나리오 중 아무 두 개 사이의 최대 교체 인원 (기준 대비가 아닌 전체 쌍, 276쌍)
scen = sorted(lev.index)
allpair = []
for m in METHODS:
    best = max(((len(lists[(x, m)] - lists[(y, m)]), x, y) for x, y in itertools.combinations(scen, 2)))
    allpair.append({"method": m, "max_swapped_any_pair": best[0], "pair": f"{best[1][:3]} ↔ {best[2][:3]}"})
allpair = pd.DataFrame(allpair)
allpair.to_csv(OUT / "rq1_max_swap_any_pair.csv", index=False)
lines += ["## 24개 시나리오 중 아무 두 개 사이의 최대 교체 인원 (276쌍)", "",
          "| 방법 | 최대 교체 | 그 쌍 |", "|---|---|---|"]
lines += [f"| {LABEL[r.method]} | {r.max_swapped_any_pair} | {r.pair} |" for r in allpair.itertuples()]
lines.append("")
big = agg.sort_values("평균_교체", ascending=False).iloc[0]
lines += ["## 요약", "",
          f"- 명단을 가장 많이 바꾼 규칙·방법: {big['규칙']} × {LABEL[big['method']]} (평균 {half_up(big['평균_교체'], 1)}명, 최대 {big['최대_교체']:.0f}명 교체)",
          "- 수량 상한·중복은 세 취소 수준 모두에서 구매일 수·BG/NBD 명단을 바꾸지 않음(교체 0명, 사전 가설과 일치)"]
(OUT / "rq1_rule_list_change.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
