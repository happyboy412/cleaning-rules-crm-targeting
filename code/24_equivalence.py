"""24. 규칙 효과의 동등성 검정: '차이가 실무적으로 작은가' (2026-12-01 지도교수 피드백, 수정 기록 D20, 사후 결정)

'구간이 0을 포함한다(유의하지 않다)'는 '차이가 작다'는 뜻이 아니다. 그래서 포착률 차이의 허용 범위(동등성 한계) Δ를
정하고, 각 규칙 효과가 그 범위 안에 있는지 두 가지로 판정한다.
  (1) TOST(α = 0.05): 부트스트랩 90% 백분위 구간이 [−Δ, +Δ] 안에 있으면 동등(두 단측 검정을 각각 5%에서 기각하는 것과 같음)
  (2) 95% 구간 기준: 95% 백분위 구간이 [−Δ, +Δ] 안에 있으면 동등(더 엄격)
주 한계 Δ = 1%p, 민감도 Δ = 0.5%p, 2%p. Δ는 주 결과를 본 뒤 정했으므로 사전 등록 분석이 아니다(D20).
Δ = 1%p 근거: 다음 해 매출 약 £65,800(U 전체 다음 해 매출의 1%), 적중률로 약 4명, 기준 시나리오 방법 간 차이(12.1%p)의 약 8%.

실행: python code/24_equivalence.py   (먼저 08, 22 실행)
입력: output/bootstrap/boot_capture.parquet(08의 복제별 포착률, 커밋 안 함), output/rule_effects.csv(검증용),
      output/external/external_bootstrap_reps.csv, output/external/external_bootstrap_ci.csv(검증용)
결과: output/equivalence.csv, output/equivalence.md
검증: 복제에서 다시 계산한 95% 구간이 08·22가 저장한 구간과 같은지 먼저 확인한다.
"""
import itertools
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
MARGINS = [0.005, 0.01, 0.02]
MAIN_MARGIN = 0.01
METHODS = ["past_sales", "purchase_days", "rfm", "bgnbd", "bgnbd_spend"]
LEVELS = {"S1": ["delete", "signed", "match"], "S2": ["include", "exclude"], "S3": ["none", "cap"], "S4": ["keep", "drop"]}

# ---------- 주 분석: 복제별 규칙 효과 ----------
boot = pd.read_parquet(OUT / "bootstrap" / "boot_capture.parquet")
sw = list(LEVELS)
rows = []
for s in sw:
    others = [o for o in sw if o != s]
    for a, b in itertools.combinations(LEVELS[s], 2):
        if s == "S1":
            # 08과 같은 방향 이름: delete→match, signed→match, delete→signed
            pairs = {("delete", "match"), ("signed", "match"), ("delete", "signed")}
            if (a, b) not in pairs:
                a, b = b, a
        A = boot[boot[s] == a].set_index(["rep", "method"] + others)["capture"]
        Bv = boot[boot[s] == b].set_index(["rep", "method"] + others)["capture"]
        d = (Bv - A.reindex(Bv.index)).groupby(level=["rep", "method"]).mean().rename("value").reset_index()
        d["rule"] = f"{s} {a}→{b}"
        rows.append(d)
main = pd.concat(rows, ignore_index=True)
main["dataset"] = "OnlineRetailII"

eff = pd.read_csv(OUT / "rule_effects.csv").query("analysis == 'main'")
chk = main.groupby(["method", "rule"])["value"].quantile([0.025, 0.975]).unstack()
m = eff.set_index(["method", "rule"])[["ci_lo", "ci_hi"]].join(chk)
dev = max((m["ci_lo"] - m[0.025]).abs().max(), (m["ci_hi"] - m[0.975]).abs().max())
print(f"[검증] 주 분석 95% 구간 재계산 최대 차이 {dev:.2e} ({len(m)}개 효과)")
assert len(m) == 30 and dev < 1e-9
est_main = eff.set_index(["method", "rule"])["mean_diff"]

# ---------- 독립 자료 ----------
xr = pd.read_csv(OUT / "external" / "external_bootstrap_reps.csv").query("stat == 'rule_effect'")
xc = pd.read_csv(OUT / "external" / "external_bootstrap_ci.csv").query("stat == 'rule_effect'")
chk = xr.groupby(["dataset", "method", "rule"])["value"].quantile([0.025, 0.975]).unstack()
m = xc.set_index(["dataset", "method", "rule"])[["ci_lo", "ci_hi"]].join(chk)
dev = max((m["ci_lo"] - m[0.025]).abs().max(), (m["ci_hi"] - m[0.975]).abs().max())
print(f"[검증] 독립 자료 95% 구간 재계산 최대 차이 {dev:.2e} ({len(m)}개 효과)")
assert dev < 1e-9
est_x = xc.set_index(["dataset", "method", "rule"])["estimate"]

allr = pd.concat([main[["dataset", "method", "rule", "rep", "value"]], xr[["dataset", "method", "rule", "rep", "value"]]])
g = allr.groupby(["dataset", "method", "rule"])["value"]
res = pd.DataFrame({"lo90": g.quantile(0.05), "hi90": g.quantile(0.95), "lo95": g.quantile(0.025), "hi95": g.quantile(0.975),
                    "reps": g.size()}).reset_index()
res["estimate"] = [est_main[(r.method, r.rule)] if r.dataset == "OnlineRetailII" else est_x[(r.dataset, r.method, r.rule)]
                   for r in res.itertuples()]
for d in MARGINS:
    tag = f"{d * 100:g}pp"
    res[f"tost_{tag}"] = (res["lo90"] > -d) & (res["hi90"] < d)
    res[f"ci95_{tag}"] = (res["lo95"] > -d) & (res["hi95"] < d)
res["excl0_95"] = (res["lo95"] > 0) | (res["hi95"] < 0)
order = {"OnlineRetailII": 0, "CDNOW": 1, "Olist": 2, "CompleteJourney": 3}
res = res.sort_values(["dataset", "rule", "method"], key=lambda s: s.map(order) if s.name == "dataset" else s)
res.to_csv(OUT / "equivalence.csv", index=False)

# ---------- 요약 ----------
L = ["# 규칙 효과의 동등성 검정 (D20, 사후 결정)", "",
     "판정: TOST = 90% 부트스트랩 구간이 [−Δ, +Δ] 안(α = 0.05). 95% = 95% 구간이 [−Δ, +Δ] 안. 주 한계 Δ = 1%p.", "",
     "| 자료 | 효과 수 | 0을 포함하지 않음(95%) | TOST 동등 Δ=0.5 | Δ=1 | Δ=2 | 95% 구간 동등 Δ=1 |", "|---|---|---|---|---|---|---|"]
for ds, gg in res.groupby("dataset", sort=False):
    L.append(f"| {ds} | {len(gg)} | {gg['excl0_95'].sum()} | {gg['tost_0.5pp'].sum()} | {gg['tost_1pp'].sum()} | "
             f"{gg['tost_2pp'].sum()} | {gg['ci95_1pp'].sum()} |")
L += ["", "## Δ = 1%p에서 동등으로 판정되지 않은 효과", "", "| 자료 | 방법 | 규칙 | 추정(%p) | 90% 구간 | 95% 구간 |", "|---|---|---|---|---|---|"]
for r in res[~res["tost_1pp"]].itertuples():
    L.append(f"| {r.dataset} | {r.method} | {r.rule} | {r.estimate * 100:+.2f} | [{r.lo90 * 100:+.2f}, {r.hi90 * 100:+.2f}] | "
             f"[{r.lo95 * 100:+.2f}, {r.hi95 * 100:+.2f}] |")
(OUT / "equivalence.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L))
