"""25. 타깃 비율 5%·20%에서 규칙 효과 부트스트랩 구간과 동등성 (탐색적, 사후 추가, 수정 기록 D22)

계기: 심사 대비 민감도. 08은 타깃 5%·20%의 규칙 효과를 점추정만 냈다(output/rule_effects.csv의 target_5pct·20pct).
여기서는 08과 같은 부트스트랩(같은 시드·같은 복제 표본, 복제마다 RFM 분위·BG/NBD 적합·선정 재실행)을 다시 돌려
한 복제 안에서 타깃 비율 5%·10%·20% 명단을 함께 뽑고, 규칙 효과의 구간과 24의 동등성 판정(Δ = 0.5·1·2%p)을 낸다.
10%는 08이 저장한 복제별 포착률과 같은지 확인하는 용도(같아야 함).

실행: python code/25_sensitivity_equivalence.py [복제 수, 기본 200]   (먼저 05, 07, 08 실행)
입력: output/scenarios/customer_days.parquet, output/eval/eval_y.parquet, output/bootstrap/boot_capture.parquet(검증용)
결과: output/sensitivity_equivalence.csv, output/sensitivity_equivalence.md
"""
import itertools
import math
import os
import sys

for _v in ["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"]:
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
B = int(sys.argv[1]) if len(sys.argv) > 1 else 200
PCTS = [0.05, 0.10, 0.20]
MARGINS = [0.005, 0.01, 0.02]
LEVELS = {"S1": ["delete", "signed", "match"], "S2": ["include", "exclude"], "S3": ["none", "cap"], "S4": ["keep", "drop"]}
S1_DIR = {("delete", "match"), ("signed", "match"), ("delete", "signed")}

ydf = pd.read_parquet(OUT / "eval" / "eval_y.parquet").set_index("customer_id")
U = pd.Index(ydf.index)
Y = ydf["Y"]


def parse(sid):
    p = sid.split("_")
    return {"S1": p[1][3:], "S2": p[2][3:], "S3": p[3][3:], "S4": p[4][3:]}


cd = pd.read_parquet(OUT / "scenarios" / "customer_days.parquet")
FEATS = {sid: features(d, U) for sid, d in cd.groupby("scenario")}
del cd
KS = {p: math.ceil(p * len(U)) for p in PCTS}
assert KS[0.10] == rc.K_TARGET


def run_population(feats, pop, Hs, Ys):
    cache, rows, ok = {}, [], True
    tot = Ys.loc[pop].sum()
    for sid, f in feats.items():
        sc, fit = scores(f, Hs, cache)
        ok &= fit["converged"]
        for m in METHODS:
            for p, k in KS.items():
                A = select(sc, Hs, m, pop, k)
                rows.append({"scenario": sid, "method": m, "pct": p, **parse(sid), "capture": Ys.loc[A].sum() / tot})
    return pd.DataFrame(rows), ok


def one_rep(b):  # 08의 one_rep과 같은 표본 추출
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
    met, ok = run_population(fb, pid, Hb, Yb)
    met["rep"] = b
    return met, ok


def effects(df, by):
    """한 규칙만 다른 쌍의 차이 평균(08·24와 같은 정의)."""
    out = []
    sw = list(LEVELS)
    for s in sw:
        others = [o for o in sw if o != s]
        for a, b in itertools.combinations(LEVELS[s], 2):
            if s == "S1" and (a, b) not in S1_DIR:
                a, b = b, a
            A = df[df[s] == a].set_index(by + others)["capture"]
            Bv = df[df[s] == b].set_index(by + others)["capture"]
            d = (Bv - A.reindex(Bv.index)).groupby(level=by).mean().rename("value").reset_index()
            d["rule"] = f"{s} {a}→{b}"
            out.append(d)
    return pd.concat(out, ignore_index=True)


if __name__ == "__main__":
    t0 = time.time()
    H = pd.Series([tie_hash(c) for c in U], index=U)
    point, _ = run_population(FEATS, U, H, Y)
    est = effects(point, ["pct", "method"])
    # 검증 1: 점추정이 08의 민감도 규칙 효과(5%·20%)·주 분석(10%)과 같은지
    re8 = pd.read_csv(OUT / "rule_effects.csv")
    name = {0.05: "target_5pct", 0.10: "main", 0.20: "target_20pct"}
    dev = 0.0
    for p, a in name.items():
        r = re8.query("analysis == @a").set_index(["method", "rule"])["mean_diff"]
        e = est[est.pct == p].set_index(["method", "rule"])["value"]
        dev = max(dev, (r - e.reindex(r.index)).abs().max())
    print(f"[검증] 점추정 규칙 효과 08 대비 최대 차이 {dev:.2e}", flush=True)
    assert dev < 1e-12

    res = []
    with Pool(4) as pool:
        for i, r_ in enumerate(pool.imap(one_rep, range(B), chunksize=5), start=1):
            res.append(r_)
            if i % 20 == 0:
                print(f"  {i}/{B}회 ({time.time() - t0:.0f}초)", flush=True)
    boot = pd.concat([r[0] for r in res if r[1]], ignore_index=True)
    n_ok = boot["rep"].nunique()
    # 검증 2: 10% 복제별 포착률이 08 저장값과 같은지
    b8 = pd.read_parquet(OUT / "bootstrap" / "boot_capture.parquet")[["rep", "scenario", "method", "capture"]]
    m = boot[boot.pct == 0.10].merge(b8, on=["rep", "scenario", "method"], suffixes=("", "_08"))
    dev2 = (m["capture"] - m["capture_08"]).abs().max()
    print(f"[검증] 10% 복제별 포착률 08 대비 최대 차이 {dev2:.2e} ({len(m)}행, 복제 {n_ok})", flush=True)
    assert len(m) == len(b8) and dev2 < 1e-12

    eb = effects(boot, ["rep", "pct", "method"])
    g = eb.groupby(["pct", "method", "rule"])["value"]
    out = pd.DataFrame({"lo90": g.quantile(0.05), "hi90": g.quantile(0.95), "lo95": g.quantile(0.025),
                        "hi95": g.quantile(0.975), "reps": g.size()}).reset_index()
    out = out.merge(est.rename(columns={"value": "estimate"}), on=["pct", "method", "rule"])
    out["k"] = out["pct"].map(KS)
    for d in MARGINS:
        tag = f"{d * 100:g}pp"
        out[f"tost_{tag}"] = (out["lo90"] > -d) & (out["hi90"] < d)
        out[f"ci95_{tag}"] = (out["lo95"] > -d) & (out["hi95"] < d)
    out["excl0_95"] = (out["lo95"] > 0) | (out["hi95"] < 0)
    out.to_csv(OUT / "sensitivity_equivalence.csv", index=False)

    L = ["# 타깃 비율별 규칙 효과 동등성 (D22, 탐색적·사후)", "",
         f"부트스트랩 {n_ok}회(08과 같은 복제 표본). TOST = 90% 구간이 ±Δ 안. 10% 결과는 24(equivalence.csv)와 같아야 함.", "",
         "| 타깃 비율 | k | 효과 수 | 0을 포함하지 않음(95%) | TOST Δ=0.5 | Δ=1 | Δ=2 | 95% 구간 동등 Δ=1 |", "|---|---|---|---|---|---|---|---|"]
    for p, gg in out.groupby("pct"):
        L.append(f"| {p * 100:g}% | {KS[p]} | {len(gg)} | {gg['excl0_95'].sum()} | {gg['tost_0.5pp'].sum()} | "
                 f"{gg['tost_1pp'].sum()} | {gg['tost_2pp'].sum()} | {gg['ci95_1pp'].sum()} |")
    L += ["", "## Δ = 1%p에서 동등이 아닌 효과", "", "| 타깃 비율 | 방법 | 규칙 | 추정(%p) | 90% 구간 | 95% 구간 |", "|---|---|---|---|---|---|"]
    for r in out[~out["tost_1pp"]].itertuples():
        L.append(f"| {r.pct * 100:g}% | {r.method} | {r.rule} | {r.estimate * 100:+.2f} | [{r.lo90 * 100:+.2f}, {r.hi90 * 100:+.2f}] | "
                 f"[{r.lo95 * 100:+.2f}, {r.hi95 * 100:+.2f}] |")
    L += ["", f"실행 {time.time() - t0:.0f}초"]
    (OUT / "sensitivity_equivalence.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
