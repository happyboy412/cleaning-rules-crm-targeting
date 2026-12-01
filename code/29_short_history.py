"""29. 이력이 짧은 고객에서 규칙 효과: 부트스트랩 구간·동등성, 독립 자료 같은 방향 확인 (탐색적, 수정 기록 D24)

계기: 지도교수 피드백(2026-12-01). 10의 '자료상 첫 관측이 2010-03-01 이후인 고객' 분석(프로포절 prereg-v1의 '여유가 있으면'
민감도 항목, 원래 목적 = 자료 시작 전 이력 미관측 점검)을 '이력이 짧은 고객'의 결과로 앞에 내세우는 해석은 결과를 본 뒤
정한 것이므로 탐색적이다. 10은 점추정만 냈으므로 여기서 구간을 붙이고, 독립 자료에서 같은 방향인지 본다.

(1) Online Retail II: 10과 같은 U_late(0단계 뒤 학습기간 첫 기록(취소 포함) ≥ 2010-03-01, N = 2,534, k = 254).
    부분집단 안에서 고객 복원 추출 200회(08과 같은 방식: RFM 분위·BG/NBD 적합·선정 재실행, 시드 = rc.TIE_SEED, 복제 번호 +100000).
    검증: 원표본 규칙 효과가 output/extra_late_customers.csv(10)에서 계산한 값과 같은지 먼저 확인.
(2) 독립 자료(18의 자료 준비를 22와 같은 방식으로 실행): '이력이 짧은 고객' = 기준 시나리오에서 첫 구매일이 학습 시작 + 13주
    이후인 고객(T ≤ 최대 T − 13주; 주 자료의 2009-12-01 → 2010-03-01과 같은 길이). 부분집단 안 부트스트랩 200회(시드 20261201 + 7).
    CDNOW는 1997년 1분기 첫 구매 고객 한 집단이라 해당 고객이 거의 없음 → 결과를 내지 않고 그 이유를 적는다.
    정의 차이: 독립 자료는 구매일 기준 첫 구매, 주 자료는 취소를 포함한 첫 기록.

실행: python code/29_short_history.py [복제 수, 기본 200]   (먼저 05, 07, 10, 17 실행)
결과: output/short_history.csv, output/short_history.md
"""
import importlib.util
import itertools
import math
import os
import sys

for _v in ["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"]:
    os.environ.setdefault(_v, "1")
import time
from multiprocessing import Pool
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rules_config as rc  # noqa: E402
import targeting  # noqa: E402
from targeting import METHODS, features, scores, select, tie_hash  # noqa: E402

ROOT = HERE.parent
OUT = ROOT / "output"
B = int(sys.argv[1]) if len(sys.argv) > 1 else 200
LATE_WEEKS = 13
MARGIN = 0.01


# ---------------- 공통 ----------------
def effects_from_cap(cap, levels, order):
    """cap: {(수준 튜플, method): 포착률} → {(method, rule): 한 규칙만 다른 쌍의 평균 차이}."""
    out = {}
    keys = sorted({k for k, _ in cap})
    for m in METHODS:
        for i, s in enumerate(levels):
            for a, b in itertools.combinations(order[s], 2):
                d = [cap[(tuple(b if j == i else v for j, v in enumerate(k1)), m)] - cap[(k1, m)]
                     for k1 in keys if k1[i] == a and (tuple(b if j == i else v for j, v in enumerate(k1)), m) in cap]
                if d:
                    out[(m, f"{s} {a}→{b}")] = float(np.mean(d))
    return out


def run(feats, pop, k, H, Y, t_weeks=None):
    cache, cap, ok = {}, {}, True
    tot = Y.loc[pop].sum()
    for key, f in feats.items():
        sc, fit = scores(f, H, cache, t_weeks=t_weeks) if t_weeks is not None else scores(f, H, cache)
        ok &= bool(fit["converged"])
        for m in METHODS:
            cap[(key, m)] = Y.loc[select(sc, H, m, pop, k)].sum() / tot
    return cap, ok


def resample(feats, U, Y, seed_parts):
    rng = np.random.default_rng(seed_parts)
    idx = rng.integers(0, len(U), len(U))
    orig = U.values[idx]
    copy = pd.Series(orig).groupby(orig).cumcount().values
    pid = pd.RangeIndex(len(U))
    Hb = pd.Series([tie_hash(c, int(j)) for c, j in zip(orig, copy)], index=pid)
    Yb = pd.Series(Y.values[idx], index=pid)
    fb = {}
    for key, f in feats.items():
        g = f.iloc[idx].copy()
        g.index = pid
        fb[key] = g
    return fb, pid, Hb, Yb


# ---------------- (1) Online Retail II ----------------
LV = ["S1", "S2", "S3", "S4"]
ORDER = {"S1": ["delete", "signed", "match"], "S2": ["include", "exclude"], "S3": ["none", "cap"], "S4": ["keep", "drop"]}


def parse(sid):
    p = sid.split("_")
    return (p[1][3:], p[2][3:], p[3][3:], p[4][3:])


ydf = pd.read_parquet(OUT / "eval" / "eval_y.parquet").set_index("customer_id")
U = pd.Index(ydf.index)
con = duckdb.connect()
con.execute(f"CREATE VIEW raw AS SELECT * FROM read_parquet('{(OUT / 'raw.parquet').as_posix()}')")
first_sheet = con.execute("SELECT sheet FROM raw GROUP BY sheet ORDER BY MIN(invoice_date) LIMIT 1").fetchone()[0]
first_obs = con.execute(f"""SELECT customer_id, MIN(invoice_date) AS f FROM raw
    WHERE NOT (sheet = '{first_sheet}' AND invoice_date >= '2010-12-01') AND {rc.COMMON_FILTER}
      AND invoice_date >= '{rc.TRAIN_START}' AND invoice_date < '{rc.TRAIN_END}' GROUP BY customer_id""").df() \
    .set_index("customer_id")["f"]
U_late = pd.Index(sorted(first_obs.index[first_obs >= pd.Timestamp("2010-03-01")])).intersection(U)
cd = pd.read_parquet(OUT / "scenarios" / "customer_days.parquet")
F_LATE = {parse(sid): features(d, U).loc[U_late] for sid, d in cd.groupby("scenario")}
del cd
Y_LATE = ydf["Y"].loc[U_late]
K_LATE = math.ceil(0.1 * len(U_late))


def rep_main(b):
    fb, pid, Hb, Yb = resample(F_LATE, U_late, Y_LATE, [rc.TIE_SEED, 100000 + b])
    cap, ok = run(fb, pid, K_LATE, Hb, Yb)
    return b, effects_from_cap(cap, LV, ORDER), ok


# ---------------- (2) 독립 자료 ----------------
spec = importlib.util.spec_from_file_location("x22", HERE / "22_external_bootstrap.py")
x22 = importlib.util.module_from_spec(spec)
sys.argv = sys.argv[:1] + ["0"]
spec.loader.exec_module(x22)
EXT = {}


def rep_ext(args):
    name, b = args
    e = EXT[name]
    targeting.REF = pd.Timestamp(e["ref"])
    fb, pid, Hb, Yb = resample(e["feats"], e["U"], e["Y"], [20261201 + 7, {"CDNOW": 1, "Olist": 2, "CompleteJourney": 3}[name], b])
    cap, ok = run(fb, pid, e["k"], Hb, Yb, e["t_weeks"])
    return name, b, effects_from_cap(cap, e["levels"], e["order"]), ok


def summarize(dataset, est, reps, n, k):
    rows = []
    for key, v in est.items():
        vals = np.array([r[key] for r in reps])
        lo90, hi90, lo95, hi95 = np.quantile(vals, [0.05, 0.95, 0.025, 0.975])
        rows.append(dict(dataset=dataset, method=key[0], rule=key[1], N=n, k=k, reps=len(vals), estimate=v,
                         lo95=lo95, hi95=hi95, lo90=lo90, hi90=hi90,
                         excl0_95=bool(lo95 > 0 or hi95 < 0), tost_1pp=bool(lo90 > -MARGIN and hi90 < MARGIN)))
    return rows


if __name__ == "__main__":
    t0 = time.time()
    rows, notes = [], []
    # (1) 주 자료
    H = pd.Series([tie_hash(c) for c in U_late], index=U_late)
    cap0, _ = run(F_LATE, U_late, K_LATE, H, Y_LATE)
    est0 = effects_from_cap(cap0, LV, ORDER)
    late10 = pd.read_csv(OUT / "extra_late_customers.csv")
    cap10 = {((r.S1, r.S2, r.S3, r.S4), r.method): r.capture for r in late10.itertuples()}
    e10 = effects_from_cap(cap10, LV, ORDER)
    dev = max(abs(est0[k_] - e10[k_]) for k_ in e10)
    print(f"[검증] 주 자료 이력 짧은 고객 N = {len(U_late):,}, k = {K_LATE}, 10 대비 규칙 효과 최대 차이 {dev:.2e}", flush=True)
    assert len(U_late) == 2534 and dev < 1e-12
    with Pool(4) as pool:
        res = pool.map(rep_main, range(B), chunksize=5)
    ok_reps = [r[1] for r in res if r[2]]
    rows += summarize("OnlineRetailII", est0, ok_reps, len(U_late), K_LATE)
    print(f"주 자료 {len(ok_reps)}/{B}회 수렴 ({time.time() - t0:.0f}초)", flush=True)

    # (2) 독립 자료
    x22.NS["run_cj"](); x22.NS["run_cdnow"](); x22.NS["run_olist"]()
    for name in ["CDNOW", "Olist", "CompleteJourney"]:
        c, Ux, feats = x22.setup(name)
        base = feats[c["baseline"]]
        Tmax = base.loc[base["act"], "T"].max()
        late = pd.Index(base.index[base["act"] & (base["T"] <= Tmax - LATE_WEEKS)])
        share = len(late) / len(Ux)
        if len(late) < 200:
            notes.append(f"- {name}: 학습 시작 13주 뒤 첫 구매 고객 {len(late)}명({share:.1%}) → 분석하지 않음"
                         + (" (1997년 1분기 첫 구매 고객 한 집단)" if name == "CDNOW" else ""))
            continue
        fl = {key: f.loc[late] for key, f in feats.items()}
        Yl = c["Y"].loc[late]
        kl = math.ceil(0.1 * len(late))
        targeting.REF = pd.Timestamp(c["ref"])
        Hl = pd.Series([tie_hash(x) for x in late], index=late)
        capl, _ = run(fl, late, kl, Hl, Yl, c["t_weeks"])
        estl = effects_from_cap(capl, c["levels"], c["order"])
        EXT[name] = dict(feats=fl, U=late, Y=Yl, k=kl, ref=c["ref"], t_weeks=c["t_weeks"], levels=c["levels"], order=c["order"])
        with Pool(4) as pool:
            res = pool.map(rep_ext, [(name, b) for b in range(B)], chunksize=5)
        okr = [r[2] for r in res if r[3]]
        rows += summarize(name, estl, okr, len(late), kl)
        notes.append(f"- {name}: 이력 짧은 고객 {len(late):,}명({share:.1%}), k = {kl}, 수렴 {len(okr)}/{B}")
        print(notes[-1], f"({time.time() - t0:.0f}초)", flush=True)

    df = pd.DataFrame(rows)
    df.to_csv(OUT / "short_history.csv", index=False)
    full = pd.read_csv(OUT / "rule_effects.csv").query("analysis == 'main'").set_index(["method", "rule"])["mean_diff"]
    xfull = pd.read_csv(OUT / "external" / "external_bootstrap_ci.csv").query("stat == 'rule_effect'") \
        .set_index(["dataset", "method", "rule"])["estimate"]
    L = ["# 이력이 짧은 고객의 규칙 효과 (D24, 탐색적)", "",
         f"부분집단 안 부트스트랩 {B}회(선정 재적합). 전체 = 같은 자료 전체 고객의 규칙 효과. TOST = 90% 구간이 ±1%p 안.", ""] + notes + ["",
         "| 자료 | 방법 | 규칙 | 전체(%p) | 이력 짧은 고객(%p) | 95% 구간 | 0 밖 | ±1%p 동등 |", "|---|---|---|---|---|---|---|---|"]
    for r in df.itertuples():
        fv = full.get((r.method, r.rule), np.nan) if r.dataset == "OnlineRetailII" else xfull.get((r.dataset, r.method, r.rule), np.nan)
        if abs(r.estimate) < 0.005 and abs(fv) < 0.005 and r.tost_1pp:
            continue
        L.append(f"| {r.dataset} | {r.method} | {r.rule} | {fv * 100:+.2f} | {r.estimate * 100:+.2f} | "
                 f"[{r.lo95 * 100:+.2f}, {r.hi95 * 100:+.2f}] | {'예' if r.excl0_95 else ''} | {'예' if r.tost_1pp else '아니오'} |")
    L += ["", "(두 값 모두 ±0.5%p 안이고 동등으로 판정된 효과는 표에서 뺐음. 전체 목록은 output/short_history.csv)", "", f"실행 {time.time() - t0:.0f}초"]
    (OUT / "short_history.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
