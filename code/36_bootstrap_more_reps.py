"""부트스트랩 반복 수 확대 점검: 200회 → B회 (기본 2,000회), 결과 산출 뒤 추가(탐색적 점검)

실행: python code/36_bootstrap_more_reps.py [B, 기본 2000]
      (먼저 05·07·08·24 실행. 기존 결과 파일은 덮어쓰지 않음)
입력: output/scenarios/customer_days.parquet, output/eval/eval_y.parquet, output/rule_effects.csv,
      output/equivalence.csv
결과:
  output/bootstrap_more/boot_capture_B{B}.parquet  복제 × 시나리오 × 방법 포착률 (git 제외)
  output/bootstrap_more/rule_effects_B{B}.csv      규칙 효과 30개: 95%·90% 구간, ±0.5·±1·±2%p 동등 판정, 200회 결과와 비교
  output/bootstrap_more/scenario_ci_B{B}.csv       시나리오 × 방법 기준 대비 차이 95% 구간
  output/bootstrap_more/report_B{B}.md             요약

방법은 08과 같음: 고객 단위 대응 부트스트랩, 복제 b의 난수 = default_rng([TIE_SEED, b]).
따라서 복제 0~199는 08의 200회와 같은 표본이고, 200~B−1이 새로 추가됨(처음 200회를 다시 계산해 08과 일치 확인).
동등 판정은 24와 같음: TOST α = 0.05 ⇔ 90% 구간(5~95 백분위)이 ±마진 안.
"""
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
MORE = OUT / "bootstrap_more"; MORE.mkdir(exist_ok=True)
B = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
SW = ["S1", "S2", "S3", "S4"]
COMPS = [("S2", "include", "exclude"), ("S3", "none", "cap"), ("S4", "keep", "drop"),
         ("S1", "delete", "match"), ("S1", "signed", "match"), ("S1", "delete", "signed")]

Y = pd.read_parquet(OUT / "eval" / "eval_y.parquet").set_index("customer_id")["Y"]
U = pd.Index(Y.index)


def parse(sid):
    p = sid.split("_")
    return {"S1": p[1][3:], "S2": p[2][3:], "S3": p[3][3:], "S4": p[4][3:]}


cd = pd.read_parquet(OUT / "scenarios" / "customer_days.parquet")
FEATS = {sid: features(d, U) for sid, d in cd.groupby("scenario")}
del cd
SIDS = sorted(FEATS)
BASE = [s for s in SIDS if parse(s) == rc.BASELINE][0]


def one_rep(b):
    rng = np.random.default_rng([rc.TIE_SEED, b])
    idx = rng.integers(0, len(U), len(U))
    orig = U.values[idx]
    copy = pd.Series(orig).groupby(orig).cumcount().values
    pid = pd.RangeIndex(len(U))
    Hb = pd.Series([tie_hash(c, int(j)) for c, j in zip(orig, copy)], index=pid)
    Yb = pd.Series(Y.values[idx], index=pid)
    tot = Yb.sum()
    cache, rows, ok = {}, [], True
    for sid, feat in FEATS.items():
        f = feat.iloc[idx].copy()
        f.index = pid
        sc, fit = scores(f, Hb, cache)
        ok &= fit["converged"]
        for m in METHODS:
            A = select(sc, Hb, m, pid, rc.K_TARGET)
            rows.append({"rep": b, "scenario": sid, "method": m, **parse(sid), "capture": Yb.loc[A].sum() / tot})
    return pd.DataFrame(rows), ok


def rule_effects(met):
    rows = []
    for m, mm in met.groupby("method"):
        key = mm.set_index(SW)["capture"]
        for sw, lo, hi in COMPS:
            j = SW.index(sw)
            dif = [key[tuple(hi if i == j else x for i, x in enumerate(idx))] - v
                   for idx, v in key.items() if idx[j] == lo]
            rows.append({"method": m, "rule": f"{sw} {lo}→{hi}", "mean_diff": float(np.mean(dif))})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    t0 = time.time()
    res = []
    with Pool(4) as pool:
        for i, r_ in enumerate(pool.imap(one_rep, range(B), chunksize=10), start=1):
            res.append(r_)
            if i % 200 == 0:
                print(f"  {i}/{B}회 ({time.time() - t0:.0f}초)", flush=True)
    failed = [int(r[0]["rep"].iloc[0]) for r in res if not r[1]]
    boot = pd.concat([r[0] for r in res if r[1]], ignore_index=True)
    boot.to_parquet(MORE / f"boot_capture_B{B}.parquet", index=False)

    # 처음 200회가 08 결과와 같은지
    b8 = pd.read_parquet(OUT / "bootstrap" / "boot_capture.parquet")[["rep", "scenario", "method", "capture"]]
    chk = b8.merge(boot[boot["rep"] < 200][["rep", "scenario", "method", "capture"]], on=["rep", "scenario", "method"])
    same200 = len(chk) == len(b8[b8["rep"] < B]) and bool(np.allclose(chk["capture_x"], chk["capture_y"]))

    eff_boot = pd.concat([rule_effects(g).assign(rep=r) for r, g in boot.groupby("rep")])
    point = pd.read_csv(OUT / "rule_effects.csv").query("analysis == 'main'")[["method", "rule", "mean_diff"]]
    eq200 = pd.read_csv(OUT / "equivalence.csv")

    def summarise(e, tag):
        g = e.groupby(["method", "rule"])["mean_diff"]
        s = pd.DataFrame({f"lo95_{tag}": g.quantile(0.025), f"hi95_{tag}": g.quantile(0.975),
                          f"lo90_{tag}": g.quantile(0.05), f"hi90_{tag}": g.quantile(0.95)}).reset_index()
        for mg in (0.005, 0.01, 0.02):
            s[f"eq{mg*100:g}_{tag}"] = (s[f"lo90_{tag}"] > -mg) & (s[f"hi90_{tag}"] < mg)
        s[f"excl0_{tag}"] = (s[f"lo95_{tag}"] > 1e-12) | (s[f"hi95_{tag}"] < -1e-12)
        return s

    out = point.merge(summarise(eff_boot[eff_boot["rep"] < 200], "B200"), on=["method", "rule"]) \
               .merge(summarise(eff_boot, f"B{B}"), on=["method", "rule"])
    for c in out.columns:
        if c.startswith(("lo", "hi", "mean")):
            out[c] = out[c] * 100  # %p
    out.to_csv(MORE / f"rule_effects_B{B}.csv", index=False)

    # 시나리오 수준: 기준 대비 차이 95% 구간이 0을 빼는 개수
    bb = boot.merge(boot[boot["scenario"] == BASE][["rep", "method", "capture"]].rename(columns={"capture": "b"}),
                    on=["rep", "method"])
    bb["d"] = bb["capture"] - bb["b"]
    bb = bb[bb["scenario"] != BASE]

    def scen(x):
        g = x.groupby(["scenario", "method"])["d"]
        s = pd.DataFrame({"lo": g.quantile(0.025), "hi": g.quantile(0.975)}).reset_index()
        s["excl0"] = (s["lo"] > 1e-12) | (s["hi"] < -1e-12)
        return s

    sc200, scB = scen(bb[bb["rep"] < 200]), scen(bb)
    scB.to_csv(MORE / f"scenario_ci_B{B}.csv", index=False)

    n = len(out)
    L = [f"# 부트스트랩 반복 수 확대 점검 (200회 → {B}회)", "",
         f"- 사용 복제 {boot['rep'].nunique()}회(BG/NBD 수렴 실패 제외 {len(failed)}회), 소요 {time.time() - t0:.0f}초",
         f"- 처음 200회가 08(boot_capture.parquet)과 같음: {same200}",
         f"- 200회 재계산의 ±1%p 동등 개수가 24(equivalence.csv)와 같음: "
         f"{int(out['eq1_B200'].sum()) == int(eq200.query('dataset == \"OnlineRetailII\"')['tost_1pp'].sum())}",
         "", "| 지표 | 200회 | " + f"{B}회 |", "|---|---|---|",
         f"| 95% 구간이 0을 뺀 규칙 효과 | {int(out['excl0_B200'].sum())}/{n} | {int(out[f'excl0_B{B}'].sum())}/{n} |"]
    for mg in ("0.5", "1", "2"):
        L.append(f"| ±{mg}%p 동등 | {int(out[f'eq{mg}_B200'].sum())}/{n} | {int(out[f'eq{mg}_B{B}'].sum())}/{n} |")
    L.append(f"| 시나리오 수준 기준 대비 차이 95% 구간이 0을 뺀 개수 | {int(sc200['excl0'].sum())}/{len(sc200)} | "
             f"{int(scB['excl0'].sum())}/{len(scB)} |")
    ch = out[(out["eq1_B200"] != out[f"eq1_B{B}"]) | (out["excl0_B200"] != out[f"excl0_B{B}"])]
    L += ["", "## 판정이 바뀐 효과(±1%p 동등 또는 0 제외)", ""]
    if len(ch):
        L.append("| 방법 | 규칙 | 점추정 | 95% (200) | 95% (B) | 90% (B) | 동등 200→B | 0 제외 200→B |")
        L.append("|---|---|---|---|---|---|---|---|")
        for _, r in ch.iterrows():
            L.append(f"| {r['method']} | {r['rule']} | {r['mean_diff']:+.2f} | [{r['lo95_B200']:+.2f}, {r['hi95_B200']:+.2f}] | "
                     f"[{r[f'lo95_B{B}']:+.2f}, {r[f'hi95_B{B}']:+.2f}] | [{r[f'lo90_B{B}']:+.2f}, {r[f'hi90_B{B}']:+.2f}] | "
                     f"{r['eq1_B200']}→{r[f'eq1_B{B}']} | {r['excl0_B200']}→{r[f'excl0_B{B}']} |")
    else:
        L.append("없음")
    L += ["", "## 비동등(±1%p) 효과의 구간", "", "| 방법 | 규칙 | 점추정 | 95% (200) | 95% (B) | 90% (B) |", "|---|---|---|---|---|---|"]
    for _, r in out[~out[f"eq1_B{B}"] | ~out["eq1_B200"]].iterrows():
        L.append(f"| {r['method']} | {r['rule']} | {r['mean_diff']:+.2f} | [{r['lo95_B200']:+.2f}, {r['hi95_B200']:+.2f}] | "
                 f"[{r[f'lo95_B{B}']:+.2f}, {r[f'hi95_B{B}']:+.2f}] | [{r[f'lo90_B{B}']:+.2f}, {r[f'hi90_B{B}']:+.2f}] |")
    (MORE / f"report_B{B}.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
