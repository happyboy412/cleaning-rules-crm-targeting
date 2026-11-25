"""타깃 선정 공통 함수 (프로포절 4.3, 수정 기록 D5·D8). 07(주 분석)과 08(부트스트랩·민감도)이 같이 씀."""
import hashlib

import numpy as np
import pandas as pd

import bgnbd
import rules_config as rc

METHODS = ["past_sales", "purchase_days", "rfm", "bgnbd", "bgnbd_spend"]
REF = pd.Timestamp(rc.REF_DATE)


def tie_hash(cid, copy: int = 0) -> int:
    """동점 처리 해시. 부트스트랩에서 같은 고객이 여러 번 뽑히면 copy(1, 2, ...)로 다른 값을 줌."""
    key = f"{rc.TIE_SEED}:{int(cid)}" if copy == 0 else f"{rc.TIE_SEED}:{int(cid)}:{copy}"
    return int(hashlib.sha256(key.encode()).hexdigest()[:15], 16)


def features(d: pd.DataFrame, U: pd.Index) -> pd.DataFrame:
    """한 시나리오의 customer_days 행 → 고객별 F, M, recency_days, x, tx, T, act."""
    pdays = d[d["is_purchase_day"]]
    g = pdays.groupby("customer_id")["purchase_date"].agg(["min", "max", "count"])
    feat = pd.DataFrame(index=U)
    feat["F"] = g["count"].reindex(U).fillna(0).astype(int)
    feat["M"] = d.groupby("customer_id")["net_amount"].sum().reindex(U).fillna(0.0)
    act = feat["F"] > 0
    for c in ["recency_days", "x", "tx", "T"]:
        feat[c] = np.nan
    feat.loc[act, "recency_days"] = (REF - g["max"]).dt.days.reindex(U[act]).values
    feat.loc[act, "x"] = feat.loc[act, "F"] - 1
    feat.loc[act, "tx"] = ((g["max"] - g["min"]).dt.days / 7).reindex(U[act]).values
    feat.loc[act, "T"] = ((REF - g["min"]).dt.days / 7).reindex(U[act]).values
    feat["act"] = act
    return feat


def quintile(values: pd.Series, H: pd.Series) -> pd.Series:
    """D5: (값, ID 해시) 오름차순 정렬 뒤 순위로 5등분 → 1~5 (값이 클수록 높은 점수)."""
    order = pd.DataFrame({"v": values.values, "h": H.reindex(values.index).values}, index=values.index) \
        .sort_values(["v", "h"]).index
    n = len(order)
    return pd.Series(np.floor(5 * np.arange(n) / n).astype(int) + 1, index=order).reindex(values.index)


def fit_key(feat: pd.DataFrame) -> str:
    a = feat[feat["act"]]
    return hashlib.sha256(pd.util.hash_pandas_object(a[["x", "tx", "T"]]).values.tobytes()
                          + a.index.values.astype("int64").tobytes()).hexdigest()[:16]


def scores(feat: pd.DataFrame, H: pd.Series, fit_cache: dict, t_weeks: float = rc.EVAL_WEEKS):
    """5개 방법 점수 (유효 구매일이 없는 고객은 NaN = 최하위). 반환: (점수 DataFrame, 적합 결과)."""
    act = feat["act"]
    a = feat[act]
    key = fit_key(feat)
    if key not in fit_cache:
        fit_cache[key] = bgnbd.fit(a["x"].values, a["tx"].values, a["T"].values)
    f = fit_cache[key]
    E = pd.Series(0.0, index=feat.index)
    if f["converged"]:
        E[act] = bgnbd.expected(f["params"], t_weeks, a["x"].values, a["tx"].values, a["T"].values)
    sc = pd.DataFrame(index=feat.index)
    sc["past_sales"] = feat["M"]
    sc["purchase_days"] = feat["F"].astype(float)
    rq = quintile(-a["recency_days"], H)
    fq = quintile(a["F"].astype(float), H)
    mq = quintile(a["M"], H)
    mq[a["M"] < 0] = 1  # 순매출 음수 고객은 M 최하위 분위
    sc["rfm"] = (rq + fq + mq).reindex(feat.index).astype(float)
    sc["bgnbd"] = E
    sc["bgnbd_spend"] = E * (feat["M"] / feat["F"].where(act))
    sc.loc[~act, METHODS] = np.nan
    sc["active"] = act
    return sc, dict(f, key=key)


def select(sc: pd.DataFrame, H: pd.Series, method: str, pop: pd.Index, k: int) -> list:
    """(유효 구매일 있음, 점수) 내림차순, 동점은 해시 오름차순으로 상위 k명."""
    s = sc.loc[pop]
    o = pd.DataFrame({"act": s["active"].astype(int).values, "v": s[method].fillna(-np.inf).values,
                      "h": H.reindex(pop).values}, index=pop)
    o = o.sort_values(["act", "v", "h"], ascending=[False, False, True])
    return list(o.index[:k])
