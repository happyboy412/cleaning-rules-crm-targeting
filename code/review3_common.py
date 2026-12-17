"""외부 심사 3차 추가 분석(code/47~50) 공통 함수. 정의: etc/review3_analyses_definitions.md (커밋 9671194, 적용 전 고정)."""
import hashlib
import importlib.util
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bgnbd  # noqa: E402
import rules_config as rc  # noqa: E402
import targeting  # noqa: E402
from targeting import METHODS, features, quintile, scores, tie_hash  # noqa: E402

ROOT = HERE.parent
OUT = ROOT / "output"
RC = OUT / "reviewer_checks"
R3 = RC / "review3"
RULES = ["cancellation", "non_product", "cap", "duplicates"]


def hash_with_seed(ids, seed):
    return pd.Series([int(hashlib.sha256(f"{seed}:{int(c)}".encode()).hexdigest()[:15], 16) for c in ids], index=ids)


def load_main():
    """주 기간: U, Y, H, 시나리오별 특징(키 = 규칙 라벨 튜플), t_weeks, ref."""
    y = pd.read_parquet(OUT / "eval" / "eval_y.parquet").set_index("customer_id")
    U = pd.Index(y.index)
    cd = pd.read_parquet(OUT / "scenarios" / "customer_days.parquet")
    feats = {}
    for sid, d in cd.groupby("scenario"):
        p = sid.split("_")
        feats[(p[1][3:], p[2][3:], p[3][3:], p[4][3:])] = features(d, U)
    return dict(name="main", U=U, Y=y["Y"], H=pd.Series([tie_hash(c) for c in U], index=U), feats=feats,
                t_weeks=rc.EVAL_WEEKS, ref=pd.Timestamp(rc.REF_DATE), k=rc.K_TARGET)


_X22 = None


def load_olist():
    global _X22
    if _X22 is None:
        spec = importlib.util.spec_from_file_location("x22", HERE / "22_external_bootstrap.py")
        _X22 = importlib.util.module_from_spec(spec)
        argv0 = sys.argv[:]
        sys.argv = sys.argv[:1] + ["0"]
        spec.loader.exec_module(_X22)
        sys.argv = argv0
        _X22.NS["run_olist"]()
    c, U, feats = _X22.setup("Olist")
    return dict(name="Olist", U=U, Y=c["Y"].reindex(U).fillna(0.0).clip(lower=0), H=pd.Series([tie_hash(x) for x in U], index=U),
                feats=feats, t_weeks=c["t_weeks"], ref=pd.Timestamp(c["ref"]), k=math.ceil(0.1 * len(U)), raw=_X22)


def order(sc, H, method, pop):
    """select()와 같은 정렬. 반환: 고객 → 순위(1부터)."""
    s = sc.loc[pop]
    o = pd.DataFrame({"act": s["active"].astype(int).values, "v": s[method].fillna(-np.inf).values,
                      "h": H.reindex(pop).values}, index=pop).sort_values(["act", "v", "h"], ascending=[False, False, True])
    return pd.Series(np.arange(1, len(o) + 1), index=o.index)


def scores_fixed(feat, H, params, t_weeks):
    """scores()와 같되 BG/NBD 모수를 주어진 값으로 고정."""
    act = feat["act"]
    a = feat[act]
    E = pd.Series(0.0, index=feat.index)
    E[act] = bgnbd.expected(params, t_weeks, a["x"].values, a["tx"].values, a["T"].values)
    sc = pd.DataFrame(index=feat.index)
    sc["past_sales"] = feat["M"]
    sc["purchase_days"] = feat["F"].astype(float)
    rq, fq, mq = quintile(-a["recency_days"], H), quintile(a["F"].astype(float), H), quintile(a["M"], H)
    mq[a["M"] < 0] = 1
    sc["rfm"] = (rq + fq + mq).reindex(feat.index).astype(float)
    sc["bgnbd"] = E
    sc["bgnbd_spend"] = E * (feat["M"] / feat["F"].where(act))
    sc.loc[~act, METHODS] = np.nan
    sc["active"] = act
    return sc


def all_scores(D, H=None):
    targeting.REF = D["ref"]
    H = D["H"] if H is None else H
    cache, out, fits = {}, {}, {}
    for key, f in D["feats"].items():
        sc, fit = scores(f, H, cache, t_weeks=D["t_weeks"])
        out[key], fits[key] = sc, fit
    return out, fits


def read_unit(d):
    p = pd.read_csv(d / "run" / "pairs.csv", encoding="utf-8-sig")
    c = pd.read_csv(d / "input" / "customers.csv", dtype={"customer_id": str})
    l = pd.read_csv(d / "input" / "lists.csv", dtype=str)
    return p, c, l


def units():
    u = [("main", RC / "audit")] + [(f"w{d.name[1:]}", d) for d in sorted((RC / "audit_windows").glob("w*")) if d.is_dir()]
    return u + [("Olist", RC / "audit_olist")]


def md(df, nd=2):
    out = ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * df.shape[1]]
    for _, r in df.iterrows():
        out.append("| " + " | ".join(f"{v:.{nd}f}" if isinstance(v, (float, np.floating)) else str(v) for v in r) + " |")
    return out
