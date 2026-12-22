"""외부 심사 5차 R5-2: BG/NBD 구현별 핵심 고객 순위와 Olist 초기값 민감도 (결과 산출 뒤 추가, D52)
정의: etc/review5_definitions.md (적용 전 커밋 c4afac6).
- 영국: 12/05 R 교차 검증 로그의 모수(Python, base R optim, BTYD, CLVTools)로 s01·s05·s17·s21 점수를 다시 만들어
  17450(s05↔s21)·12415(s17↔s21)의 순위·선정 여부·434번째 점수와의 거리·두 명단의 교체 인원·D를 비교.
- Olist: 95535(bgnbd_spend, all → delivered) 두 시나리오를 초기값 12개로 다시 적합.
실행: python code/56_review5_bgnbd_impl.py   결과: output/reviewer_checks/review5/bgnbd_impl_*.csv, report_56.md
"""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import gammaln  # noqa: F401

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bgnbd  # noqa: E402
import review3_common as r3  # noqa: E402

R5 = r3.RC / "review5"
R5.mkdir(parents=True, exist_ok=True)
LOG = r3.OUT / "verification" / "r_crosscheck_log_20261205.txt"
L = ["# 외부 심사 5차 R5-2: BG/NBD 구현별 핵심 고객 (결과 산출 뒤 추가, 기술 분석)", "",
     "- 정의: etc/review5_definitions.md (적용 전 커밋 c4afac6). 모수 출처: output/verification/r_crosscheck_log_20261205.txt(12/05 준형 PC, R 4.6.0, CLVTools 0.12.1, BTYD 2.4.3).", ""]

# ---------------- 로그에서 모수 읽기 ----------------
txt = LOG.read_text(encoding="utf-8")
blk = txt.split("비교 요약 (Python 대비)")[1]
ra = re.findall(r"^\s*(s\d\d)\s+(Python \(code/bgnbd\.py\)|base R optim|BTYD|CLVTools)\s+([\d.eE+-]+)\s+([\d.eE+-]+)\s*$", blk, re.M)
ab = re.findall(r"^\s*([\d.]+e[+-]\d+)\s+([\d.]+e[+-]\d+)\s+(-[\d.]+)\s+([\d.]+e[+-]\d+)\s*$", blk, re.M)
assert len(ra) == 16 and len(ab) == 16, (len(ra), len(ab))
TOOL = {"Python (code/bgnbd.py)": "Python", "base R optim": "base R", "BTYD": "BTYD", "CLVTools": "CLVTools"}
PAR = {}
for (sc, tool, r_, al), (a_, b_, ll, _) in zip(ra, ab):
    PAR[(sc, TOOL[tool])] = dict(r=float(r_), alpha=float(al), a=float(a_), b=float(b_), ll=float(ll))
SCN = {"s01": ("delete", "include", "none", "keep"), "s05": ("delete", "exclude", "none", "keep"),
       "s17": ("match", "include", "none", "keep"), "s21": ("match", "exclude", "none", "keep")}
D = r3.load_main()
U, H, k, t = D["U"], D["H"], D["k"], D["t_weeks"]
y = D["Y"].reindex(U).astype(float)
T = y.sum()


def expected_safe(p, feat):
    """bgnbd.expected; 경계 해(a ≈ 0)에서 값이 유한하지 않으면 극한 E = (r+x)·t/(alpha+T) 사용."""
    act = feat["act"]
    a = feat[act]
    pr = np.array([p["r"], p["alpha"], p["a"], p["b"]])
    with np.errstate(all="ignore"):
        e = bgnbd.expected(pr, t, a["x"].values, a["tx"].values, a["T"].values)
    lim = (p["r"] + a["x"].values) * t / (p["alpha"] + a["T"].values)
    used_lim = (~np.isfinite(e)) | (p["a"] < 1e-6)
    e = np.where(used_lim, lim, e)
    return pd.Series(e, index=a.index), int(used_lim.sum())


def scores_with(p, feat):
    E, nlim = expected_safe(p, feat)
    sc = pd.DataFrame(index=feat.index)
    sc["bgnbd"] = np.nan
    sc.loc[E.index, "bgnbd"] = E
    sc["active"] = feat["act"]
    return sc, nlim


rows, lists = [], {}
for sc_id, key in SCN.items():
    feat = D["feats"][key]
    for tool in ("Python", "base R", "BTYD", "CLVTools"):
        p = PAR[(sc_id, tool)]
        sc, nlim = scores_with(p, feat)
        rk = r3.order(sc, H, "bgnbd", U)
        sel = set(rk.index[rk <= k])
        lists[(sc_id, tool)] = sel
        cut = sc.loc[rk.index[rk == k][0], "bgnbd"]
        rec = dict(scenario=sc_id, rules="/".join(key), tool=tool, r=p["r"], alpha=p["alpha"], a=p["a"], b=p["b"], loglik=p["ll"],
                   limit_formula_rows=nlim, score_434th=cut)
        for cid in (17450, 12415):
            rec[f"rank_{cid}"] = int(rk[cid])
            rec[f"selected_{cid}"] = bool(rk[cid] <= k)
            rec[f"score_ratio_{cid}"] = float(sc.loc[cid, "bgnbd"] / cut)
        rows.append(rec)
IM = pd.DataFrame(rows)
# 같은 구현 안에서 Python 명단과의 겹침
IM["overlap_with_python"] = [len(lists[(r.scenario, r.tool)] & lists[(r.scenario, "Python")]) / k for r in IM.itertuples()]
IM.to_csv(R5 / "bgnbd_impl_ranks.csv", index=False)

pairs = []
for cid, sa, sb in ((17450, "s05", "s21"), (12415, "s17", "s21")):
    for tool in ("Python", "base R", "BTYD", "CLVTools"):
        A, Bs = lists[(sa, tool)], lists[(sb, tool)]
        E_, Lv = Bs - A, A - Bs
        Dv = 100 * (y.loc[list(E_)].sum() - y.loc[list(Lv)].sum()) / T
        ids = list(E_ | Lv)
        if ids:
            yy = y.loc[ids]
            j = yy.idxmax()
            Rv = Dv - 100 * (1 if j in E_ else -1) * yy[j] / T
        else:
            j, Rv = None, 0.0
        pairs.append(dict(customer=cid, a=sa, b=sb, tool=tool, replacements=len(E_), key_in_A=cid in A, key_in_B=cid in Bs,
                          key_swapped=cid in (E_ | Lv), D_pp=Dv, abs_D_gt1=abs(Dv) > 1, largest_swapped=j, R_pp=Rv))
PR = pd.DataFrame(pairs)
PR.to_csv(R5 / "bgnbd_impl_pairs.csv", index=False)
L += ["## 영국: 구현별 핵심 고객 순위 (k = 434)", "",
      "score_ratio = 고객 점수 / 434번째 점수(1보다 크면 선정선 안). limit_formula_rows = CLVTools 경계 해(a→0)에서 극한식을 쓴 고객 수.", ""]
L += r3.md(IM[["scenario", "rules", "tool", "a", "b", "loglik", "limit_formula_rows", "rank_17450", "selected_17450", "score_ratio_17450",
               "rank_12415", "selected_12415", "score_ratio_12415", "overlap_with_python"]], 3) + [""]
L += ["## 영국: 핵심 비교 두 개의 구현별 결과", "", "D = 100·(진입 Y − 이탈 Y)/T, R = 최대 교체 고객 기여를 뺀 잔차.", ""]
L += r3.md(PR, 3) + [""]
print("영국 완료", flush=True)

# ---------------- Olist 초기값 민감도 ----------------
O = r3.load_olist()
Uo, Ho, ko, to = O["U"], O["H"], O["k"], O["t_weeks"]
rng = np.random.default_rng(20261222)
starts = [bgnbd.START, bgnbd.RETRY_START] + [np.exp(rng.uniform(-2, 3, 4)) for _ in range(10)]
orow = []
for sc_name, key in (("a_all", ("all", "exclude", "none", "keep")), ("b_delivered", ("delivered", "exclude", "none", "keep"))):
    feat = O["feats"][key]
    a = feat[feat["act"]]
    x, tx, TT = (a[c].values.astype(float) for c in ("x", "tx", "T"))
    nll = lambda lp: -bgnbd.loglik(np.exp(lp), x, tx, TT).sum()  # noqa: E731
    for si, st in enumerate(starts):
        r1 = minimize(nll, np.log(st), method="L-BFGS-B", options={"maxiter": 50000, "ftol": 1e-14, "gtol": 1e-10})
        r2 = minimize(nll, r1.x, method="Nelder-Mead", options={"maxiter": 4000, "xatol": 1e-6, "fatol": 1e-6, "adaptive": True})
        res = r2 if r2.fun <= r1.fun else r1
        pv = np.exp(res.x)
        sc = r3.scores_fixed(feat, Ho, pv, to)
        rk = r3.order(sc, Ho, "bgnbd_spend", Uo)
        orow.append(dict(scenario=sc_name, start=si, start_params=np.round(st, 3).tolist(), r=pv[0], alpha=pv[1], a=pv[2], b=pv[3],
                         loglik=-res.fun, rank_95535=int(rk[95535]), selected_95535=bool(rk[95535] <= ko)))
OR = pd.DataFrame(orow)
OR["ll_gap"] = OR.groupby("scenario").loglik.transform("max") - OR.loglik
OR["same_optimum"] = OR.ll_gap < 0.1
OR.to_csv(R5 / "bgnbd_impl_olist_starts.csv", index=False)
fx = r3.all_scores(O)[1]
L += [f"## Olist: 초기값 12개 (k = {ko})", "",
      "주 분석 적합 모수: " + "; ".join(f"{'/'.join(kk)} {np.round(fx[kk]['params'], 4).tolist()}" for kk in
                                   (("all", "exclude", "none", "keep"), ("delivered", "exclude", "none", "keep"))), ""]
L += r3.md(OR, 4) + [""]
for s_, g in OR.groupby("scenario"):
    gg = g[g.same_optimum]
    L.append(f"- {s_}: 같은 최적점 {len(gg)}/{len(g)}, 그 안에서 95535 순위 {gg.rank_95535.min()}–{gg.rank_95535.max()}, "
             f"선정 {int(gg.selected_95535.sum())}/{len(gg)}")
(R5 / "report_56.md").write_text("\n".join(L), encoding="utf-8")
print("완료")
