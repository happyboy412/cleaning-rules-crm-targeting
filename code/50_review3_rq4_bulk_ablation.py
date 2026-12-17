"""외부 심사 3차 추가 분석 7: RQ4 대량 주문 삭제만 되돌리기 (결과 산출 뒤 추가한 탐색적 분석, D46, 원고 미반영, API 호출 없음)
정의: etc/review3_analyses_definitions.md 7절 (커밋 9671194, 적용 전 고정).
capture_by_run.csv에서 large_qty:drop이 적용된 실행(28회)을 code/30 파이프라인 그대로 다시 계산: (원래) 그대로, (되돌림) large_qty 항목만 none.
먼저 원래 설정의 포착률이 capture_by_run.csv와 같은지 확인.
실행: python code/50_review3_rq4_bulk_ablation.py
결과: output/reviewer_checks/review3/rq4_bulk_ablation.csv, report_50.md
"""
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location("x30", HERE / "30_rq4_capture_link.py")
x30 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(x30)
import review3_common as r3  # noqa: E402
import rules_config as rc  # noqa: E402

runs = pd.read_csv(r3.OUT / "rq4" / "capture_by_run.csv")
target = runs[runs.applied.fillna("").str.contains("large_qty:drop", regex=False)]
assert len(target) == 28
items = pd.read_csv(x30.SRC, dtype=str).fillna("")
ev, rows = x30.Evaluator(), x30.train_rows()
Y = ev.Y
top10 = list(Y.sort_values(ascending=False).index[:10])
WATCH = [17450, 12415]


def evaluate(cd):
    ids = pd.Index(sorted(set(cd.customer_id) | set(ev.U)))
    H = pd.Series([x30.tie_hash(c) if c >= 0 else 0 for c in ids], index=ids)
    feat = x30.features(cd, ids)
    sc, f = x30.score_fn(feat, H, ev.cache)
    res, sel = {}, {}
    for m in x30.METHODS:
        s = x30.select_fn(sc, H, m, ids, rc.K_TARGET)
        inU = [c for c in s if c in ev.U]
        res[m] = float(Y.reindex(inU).sum() / Y.sum())
        sel[m] = set(inU)
    return res, sel


out = []
for rid in target.run_id:
    g = items[items.run_id == rid].copy()
    g["step"] = pd.to_numeric(g["step"], errors="coerce").fillna(99)
    base = [(r.step, r.defect, r.treatment if str(r.implementable).strip() == "yes" else "none", x30.parse(r.param)) for r in g.itertuples()]
    abl = [(s, d, "none" if d == "large_qty" else t, p) for s, d, t, p in base]
    cd0, ap0, _, _ = x30.run_pipeline(rows, base)
    cd1, ap1, _, _ = x30.run_pipeline(rows, abl)
    c0, s0 = evaluate(cd0)
    c1, s1 = evaluate(cd1)
    o = target[target.run_id == rid].iloc[0]
    for m in x30.METHODS:
        assert abs(c0[m] - o[f"capture_{m}"]) < 1e-12, (rid, m)
        out.append(dict(run_id=rid, level=o.level, method=m, applied_ablated=";".join(ap1),
                        capture_orig=c0[m], capture_ablated=c1[m], delta_orig_pp=100 * (c0[m] - ev.base[m]),
                        delta_ablated_pp=100 * (c1[m] - ev.base[m]), recovered_pp=100 * (c1[m] - c0[m]),
                        restored_customers=len(s1[m] - s0[m]), removed_customers=len(s0[m] - s1[m]),
                        **{f"in_orig_{w}": w in s0[m] for w in WATCH}, **{f"in_abl_{w}": w in s1[m] for w in WATCH},
                        top10_orig=sum(t in s0[m] for t in top10), top10_abl=sum(t in s1[m] for t in top10),
                        base_has_17450=17450 in ev.base_top[m], base_has_12415=12415 in ev.base_top[m]))
    print(rid, "완료", flush=True)
A = pd.DataFrame(out)
r3.R3.mkdir(parents=True, exist_ok=True)
A.to_csv(r3.R3 / "rq4_bulk_ablation.csv", index=False)
runmin = A.groupby("run_id").agg(min_orig=("delta_orig_pp", "min"), min_abl=("delta_ablated_pp", "min"))
big = runmin[runmin.min_orig < -1]
lost = A[A.delta_orig_pp < -1]
L = ["# RQ4 대량 주문 삭제만 되돌리기 (결과 산출 뒤 추가, 탐색적, API 호출 없음)", "",
     "- 정의: etc/review3_analyses_definitions.md 7절 (커밋 9671194). 원래 설정 28회 포착률이 capture_by_run.csv와 같음 확인.",
     f"- 1%p 넘는 하락이 있던 실행 {len(big)}회 → 대량 주문 삭제만 되돌리면 1%p 넘는 하락이 남는 실행 {int((big.min_abl < -1).sum())}회 "
     f"(최저 하락 원래 {big.min_orig.min():.2f}%p → 되돌림 {runmin.loc[big.index, 'min_abl'].min():.2f}%p).",
     f"- 1%p 넘게 떨어진 실행×방법 {len(lost)}개: 회복 폭 중앙값 {lost.recovered_pp.median():.2f}%p (범위 {lost.recovered_pp.min():.2f}~{lost.recovered_pp.max():.2f}).",
     f"- 그 {len(lost)}개 중 17450이 원래 명단에서 빠졌다가 되돌림으로 돌아온 경우 {int((~lost.in_orig_17450 & lost.in_abl_17450).sum())}개, "
     f"12415 {int((~lost.in_orig_12415 & lost.in_abl_12415).sum())}개 (기준 명단에 그 고객이 있던 방법 기준: 17450 {int(lost.base_has_17450.sum())}개, 12415 {int(lost.base_has_12415.sum())}개).",
     f"- 평가 매출 상위 10명 중 명단 포함 수(1%p 넘게 떨어진 실행×방법 평균): 원래 {lost.top10_orig.mean():.2f} → 되돌림 {lost.top10_abl.mean():.2f}.", ""]
cols = ["run_id", "method", "delta_orig_pp", "delta_ablated_pp", "recovered_pp", "restored_customers",
        "in_orig_17450", "in_abl_17450", "in_orig_12415", "in_abl_12415", "top10_orig", "top10_abl"]
L += r3.md(lost[cols].sort_values("delta_orig_pp")) + [""]
(r3.R3 / "report_50.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L))
