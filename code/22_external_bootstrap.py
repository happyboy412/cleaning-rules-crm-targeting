"""22. 독립 자료 전체 파이프라인 부트스트랩: Complete Journey(주 재현), CDNOW·Olist(부록) (수정 기록 D19, 탐색적)

18은 평가 표본 변동만 봤다(기준 명단 고정, 선정 재적합 없음). 여기서는 주 분석 08과 같은 방식으로
복제마다 고객 U에서 N명을 복원 추출하고(중복 추출은 별개 ID, 동점 해시도 copy 번호로 구분),
같은 표본을 모든 시나리오에 적용해 RFM 분위 경계·BG/NBD 적합·선정을 다시 한 뒤 포착률과 규칙 효과를 계산한다.

실행: python code/22_external_bootstrap.py [부트스트랩 횟수, 기본 200]   (먼저 17로 자료를 받음)
입력: 18과 같음(18의 자료 준비 함수를 그대로 실행해 시나리오를 만든다)
결과: output/external/external_bootstrap_ci.csv  (자료 × 방법: 기준 포착률 95% 구간, 규칙 효과 95% 구간)
      output/external/external_bootstrap.md
      output/external/external_bootstrap_reps.csv  (복제별 기준 포착률·규칙 효과, 동등성 검정 code/24 입력; 2026-12-01 추가, D20)
검증: 복제 0 대신 원표본(부트스트랩 없음)으로 계산한 포착률·규칙 효과가 18의 결과 CSV와 같은지 먼저 확인한다.
"""
import os
import sys

for _v in ["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"]:
    os.environ.setdefault(_v, "1")
import itertools
import math
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import targeting  # noqa: E402
from targeting import METHODS, features, scores, select, tie_hash  # noqa: E402

B = int(sys.argv[1]) if len(sys.argv) > 1 else 200
SEED = 20261201
ROOT = HERE.parent
OUT = ROOT / "output" / "external"

# 18의 자료 준비 코드를 그대로 실행하되, evaluate를 '인자 기록'으로 바꿔 시나리오만 받는다(마지막 실행부 제외).
src = (HERE / "18_external_replication.py").read_text(encoding="utf-8")
src = src.split('lines = ["# 독립 데이터 재현 분석')[0]
NS = {"__file__": str(HERE / "18_external_replication.py"), "__name__": "ext18"}
exec(compile(src, "18_external_replication.py", "exec"), NS)
CAPTURED = {}


def _capture(name, scen, U, Y, ref, t_weeks, baseline, levels, order):
    CAPTURED[name] = dict(scen=scen, U=U, Y=Y.reindex(U).fillna(0.0), ref=ref, t_weeks=t_weeks,
                          baseline=baseline, levels=levels, order=order)
    return pd.DataFrame(), pd.DataFrame(), {}


NS["evaluate"] = _capture


def rule_effects(cap: dict, levels, order):
    """cap: {(수준들, method): 포착률} → {(method, rule): 평균 차이} (18과 같은 쌍 정의)."""
    out = {}
    keys = sorted({k for k, _ in cap})
    for m in METHODS:
        for i, s in enumerate(levels):
            for a, b in itertools.combinations(order[s], 2):
                d = [cap[(tuple(b if j == i else v for j, v in enumerate(k1)), m)] - cap[(k1, m)]
                     for k1 in keys if k1[i] == a]
                out[(m, f"{s} {a}→{b}")] = float(np.mean(d))
    return out


def run(feats: dict, pop, k, H, Y, t_weeks):
    cache, cap, ok = {}, {}, True
    tot = Y.sum()
    for key, f in feats.items():
        sc, fit = scores(f, H, cache, t_weeks=t_weeks)
        ok &= bool(fit["converged"])
        for m in METHODS:
            cap[(key, m)] = Y.loc[select(sc, H, m, pop, k)].sum() / tot
    return cap, ok


def setup(name):
    c = CAPTURED[name]
    targeting.REF = pd.Timestamp(c["ref"])
    U = c["U"]
    feats = {key: features(cd, U) for key, cd in c["scen"].items()}
    return c, U, feats


def one_rep(args):
    name, b = args
    c, U, feats = G[name]
    targeting.REF = pd.Timestamp(c["ref"])
    k = math.ceil(0.1 * len(U))
    rng = np.random.default_rng([SEED, b])
    idx = rng.integers(0, len(U), len(U))
    orig = U.values[idx]
    copy = pd.Series(orig).groupby(orig).cumcount().values
    pid = pd.RangeIndex(len(U))
    Hb = pd.Series([tie_hash(cid, int(j)) for cid, j in zip(orig, copy)], index=pid)
    Yb = pd.Series(c["Y"].values[idx], index=pid)
    fb = {}
    for key, f in feats.items():
        g = f.iloc[idx].copy()
        g.index = pid
        fb[key] = g
    cap, ok = run(fb, pid, k, Hb, Yb, c["t_weeks"])
    return name, b, cap, ok


G = {}
if __name__ == "__main__":
    t_all = time.time()
    NS["run_cj"]()
    NS["run_cdnow"]()
    NS["run_olist"]()
    for name, csvname in [("CompleteJourney", "completejourney"), ("CDNOW", "cdnow"), ("Olist", "olist")]:
        c, U, feats = setup(name)
        G[name] = (c, U, feats)
        # 검증: 원표본 결과가 18의 CSV와 같은지
        k = math.ceil(0.1 * len(U))
        H = pd.Series([tie_hash(x) for x in U], index=U)
        cap0, _ = run(feats, U, k, H, c["Y"], c["t_weeks"])
        m18 = pd.read_csv(OUT / f"{csvname}_metrics.csv")
        lv = list(c["levels"])
        d = max(abs(cap0[(tuple(r[l] for l in lv), r["method"])] - r["capture"]) for _, r in m18.iterrows())
        e18 = pd.read_csv(OUT / f"{csvname}_rule_effects.csv")
        e0 = rule_effects(cap0, c["levels"], c["order"])
        de = max(abs(e0[(r["method"], r["rule"])] - r["mean_diff"]) for _, r in e18.iterrows())
        print(f"[검증] {name}: 18 대비 포착률 최대 차이 {d:.2e}, 규칙 효과 최대 차이 {de:.2e}", flush=True)
        assert d < 1e-9 and de < 1e-9, "18 결과와 다름"
        G[name] = (c, U, feats, cap0)

    rep_rows = []
    rows, md = [], ["# 독립 자료 전체 파이프라인 부트스트랩 (D19, 탐색적)", "",
                    f"복제 {B}회, 시드 {SEED}. 복제마다 고객 복원 추출 → RFM 분위·BG/NBD 적합·선정 재실행(주 분석 08과 같은 방식).",
                    "구간 = 2.5~97.5 백분위. 규칙 효과 = 한 규칙만 다른 쌍의 포착률 차이 평균.", ""]
    for name in ["CompleteJourney", "CDNOW", "Olist"]:
        c, U, feats, cap0 = G[name]
        G[name] = (c, U, feats)
        t0 = time.time()
        with Pool(4) as pool:
            res = pool.map(one_rep, [(name, b) for b in range(B)], chunksize=5)
        ok = [r for r in res if r[3]]
        print(f"{name}: {len(ok)}/{B}회 수렴, {time.time() - t0:.0f}초", flush=True)
        base = c["baseline"]
        eff0 = rule_effects(cap0, c["levels"], c["order"])
        caps = pd.DataFrame([{"rep": b, "method": m, "cap": cap[(base, m)]} for _, b, cap, _ in ok for m in METHODS])
        effs = pd.DataFrame([{"rep": b, "method": m, "rule": r, "eff": v}
                             for _, b, cap, _ in ok for (m, r), v in rule_effects(cap, c["levels"], c["order"]).items()])
        rep_rows.append(caps.assign(dataset=name, stat="baseline_capture", rule="").rename(columns={"cap": "value"}))
        rep_rows.append(effs.assign(dataset=name, stat="rule_effect").rename(columns={"eff": "value"}))
        q = lambda s: (np.percentile(s, 2.5), np.percentile(s, 97.5))  # noqa: E731
        md += [f"## {name} (N = {len(U):,}, 수렴 {len(ok)}/{B})", "",
               "| 방법 | 기준 포착률(%) [95% 구간] | " + " | ".join(f"{r} (%p)" for r in sorted(effs['rule'].unique())) + " |",
               "|---|---|" + "---|" * effs["rule"].nunique()]
        for m in METHODS:
            lo, hi = q(caps.loc[caps["method"] == m, "cap"])
            rows.append({"dataset": name, "method": m, "stat": "baseline_capture", "rule": "",
                         "estimate": cap0[(base, m)], "ci_lo": lo, "ci_hi": hi, "reps": len(ok)})
            cells = []
            for r in sorted(effs["rule"].unique()):
                elo, ehi = q(effs.loc[(effs["method"] == m) & (effs["rule"] == r), "eff"])
                rows.append({"dataset": name, "method": m, "stat": "rule_effect", "rule": r,
                             "estimate": eff0[(m, r)], "ci_lo": elo, "ci_hi": ehi, "reps": len(ok)})
                cells.append(f"{eff0[(m, r)] * 100:+.2f} [{elo * 100:+.2f}, {ehi * 100:+.2f}]")
            md.append(f"| {NS['LABEL'][m]} | {cap0[(base, m)] * 100:.2f} [{lo * 100:.2f}, {hi * 100:.2f}] | " + " | ".join(cells) + " |")
        md.append("")
    pd.DataFrame(rows).to_csv(OUT / "external_bootstrap_ci.csv", index=False)
    pd.concat(rep_rows, ignore_index=True)[["dataset", "stat", "method", "rule", "rep", "value"]].to_csv(
        OUT / "external_bootstrap_reps.csv", index=False)
    (OUT / "external_bootstrap.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))
    print(f"전체 {time.time() - t_all:.0f}초")
