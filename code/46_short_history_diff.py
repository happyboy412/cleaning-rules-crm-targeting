"""이력 짧은 고객: 초기·후기 고객 두 집단의 규칙 효과 차이 구간 (지도교수 답 Q3, 결과 산출 뒤 추가한 탐색적 분석, D45, 원고 미반영)
정의·판정 기준은 적용 전에 etc/risk_audit_definitions.md 5절로 고정(커밋 214dd33).

집단: 후기 = 29(10)의 U_late(학습기간 첫 기록 ≥ 2010-03-01, N = 2,534), 초기 = U − U_late(N = 1,800). 집단마다 따로 선정(k = ⌈0.1·N⌉).
차이 = 후기 효과 − 초기 효과. 두 집단을 각각 고객 복원 추출(층별) B회, 백분위 95% 구간. 미수렴 복제(어느 집단이든) 제외.
시드: 후기 = 29와 같음([TIE_SEED, 100000+b]) → b < 200의 후기 구간이 29(output/short_history.csv)와 같은지 확인, 초기 = [TIE_SEED, 300000+b].
실행: python code/46_short_history_diff.py [B, 기본 1000]   (먼저 05, 07, 10 실행. 29의 자료 준비 부분을 그대로 불러 씀)
결과: output/reviewer_checks/short_history_diff/{diff.csv, reps.csv, report.md}
"""
import math
import os
import runpy
import sys
import time

for _v in ["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"]:
    os.environ.setdefault(_v, "1")
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
B = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
argv0 = sys.argv[:]
sys.argv = sys.argv[:1] + ["0"]
N29 = runpy.run_path(str(HERE / "29_short_history.py"), run_name="x29")  # __main__ 부분은 실행 안 됨
sys.argv = argv0
rc, features, tie_hash = N29["rc"], N29["features"], N29["tie_hash"]
run, resample, eff = N29["run"], N29["resample"], N29["effects_from_cap"]
LV, ORDER, parse, U, U_late, ydf = N29["LV"], N29["ORDER"], N29["parse"], N29["U"], N29["U_late"], N29["ydf"]
F_LATE, Y_LATE, K_LATE = N29["F_LATE"], N29["Y_LATE"], N29["K_LATE"]

OUT = HERE.parent / "output"
AD = OUT / "reviewer_checks" / "short_history_diff"
U_early = U.difference(U_late)
cd = pd.read_parquet(OUT / "scenarios" / "customer_days.parquet")
F_EARLY = {parse(sid): features(d, U).loc[U_early] for sid, d in cd.groupby("scenario")}
del cd
Y_EARLY = ydf["Y"].loc[U_early]
K_EARLY = math.ceil(0.1 * len(U_early))
PRIMARY = ("rfm", "S1 delete→match")


def rep(b):
    fl, pl, hl, yl = resample(F_LATE, U_late, Y_LATE, [rc.TIE_SEED, 100000 + b])
    cl, okl = run(fl, pl, K_LATE, hl, yl)
    fe, pe, he, ye = resample(F_EARLY, U_early, Y_EARLY, [rc.TIE_SEED, 300000 + b])
    ce, oke = run(fe, pe, K_EARLY, he, ye)
    return b, eff(cl, LV, ORDER), okl, eff(ce, LV, ORDER), oke


if __name__ == "__main__":
    t0 = time.time()
    AD.mkdir(parents=True, exist_ok=True)
    assert len(U_late) == 2534 and len(U_early) == 1800 and U_late.intersection(U_early).empty
    el = eff(run(F_LATE, U_late, K_LATE, pd.Series([tie_hash(c) for c in U_late], index=U_late), Y_LATE)[0], LV, ORDER)
    ee = eff(run(F_EARLY, U_early, K_EARLY, pd.Series([tie_hash(c) for c in U_early], index=U_early), Y_EARLY)[0], LV, ORDER)
    with Pool(int(os.environ.get("NPROC", "4"))) as pool:
        res = pool.map(rep, range(B), chunksize=4)
    reps = pd.DataFrame([dict(b=b, method=k[0], rule=k[1], late=l[k], early=e[k], ok_late=okl, ok_early=oke)
                         for b, l, okl, e, oke in res for k in l])
    reps.to_csv(AD / "reps.csv", index=False)
    # 29 재현 확인(후기, b < 200)
    s29 = pd.read_csv(OUT / "short_history.csv").query("dataset == 'OnlineRetailII'").set_index(["method", "rule"])
    r200 = reps[(reps.b < 200) & reps.ok_late]
    q = r200.groupby(["method", "rule"])["late"].quantile([0.025, 0.975]).unstack()
    chk = max(abs(q.loc[i, 0.025] - s29.loc[i, "lo95"]) + abs(q.loc[i, 0.975] - s29.loc[i, "hi95"]) for i in s29.index)
    assert chk < 1e-12, chk
    ok = reps[reps.ok_late & reps.ok_early].copy()
    ok["diff"] = ok["late"] - ok["early"]
    n_ok = ok.b.nunique()
    rows = []
    for (m, r), g in ok.groupby(["method", "rule"], sort=False):
        lo, hi = np.quantile(g["diff"], [0.025, 0.975])
        rows.append(dict(method=m, rule=r, late=100 * el[(m, r)], early=100 * ee[(m, r)], diff=100 * (el[(m, r)] - ee[(m, r)]),
                         lo95=100 * lo, hi95=100 * hi, excl0=bool(lo > 0 or hi < 0), reps=len(g)))
    D = pd.DataFrame(rows)
    D.to_csv(AD / "diff.csv", index=False)
    p = D.set_index(["method", "rule"]).loc[PRIMARY]
    verdict = "두 집단 효과가 다름" if p.excl0 else "차이를 확인하지 못함"
    L = ["# 이력 짧은 고객: 초기·후기 고객 규칙 효과 차이 구간 (결과 산출 뒤 추가, 탐색적)", "",
         "- 정의·판정 기준: etc/risk_audit_definitions.md 5절 (적용 전 커밋 214dd33).",
         f"- 후기 N = {len(U_late):,}(k = {K_LATE}), 초기 N = {len(U_early):,}(k = {K_EARLY}). 층별 부트스트랩 {B}회 중 두 집단 모두 수렴 {n_ok}회.",
         f"- 29 재현 확인: 후기 집단 b < 200 구간이 output/short_history.csv와 같음(차이 {chk:.1e}).",
         f"- 주 효과 RFM S1 delete→match: 후기 {p.late:+.2f}%p, 초기 {p.early:+.2f}%p, 차이 {p['diff']:+.2f}%p "
         f"(95% 구간 {p.lo95:+.2f} ~ {p.hi95:+.2f}) → {verdict}",
         f"- 30개 중 차이 구간이 0 밖인 효과 {int(D.excl0.sum())}개(다중 비교 보정 없음, 기술).", "",
         "| 방법 | 규칙 | 후기(%p) | 초기(%p) | 차이(%p) | 95% 구간 | 0 밖 |", "|---|---|---|---|---|---|---|"]
    L += [f"| {r.method} | {r.rule} | {r.late:+.2f} | {r.early:+.2f} | {r.diff:+.2f} | [{r.lo95:+.2f}, {r.hi95:+.2f}] | {'예' if r.excl0 else ''} |"
          for r in D.itertuples()]
    L += ["", f"실행 {time.time() - t0:.0f}초"]
    (AD / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L[:8]))
