"""위험 탐지 재현(44·45)에 쓰는 공통 계산: 외부 코드 결과(pairs.csv) 위에 etc/risk_audit_definitions.md 2~4절의 추가 지표와 판정을 계산.
외부 코드(code/external/targeting_audit.py)는 고치지 않음. 여기 정의를 바꾸면 정의 문서도 같이 바꾸고 기록에 남길 것.
"""
import math

import numpy as np
import pandas as pd

SCORES = ["replacements", "gross_train_pp", "max_train_pp"]
RULES = ["cancellation", "non_product", "cap", "duplicates"]
MIN_EVENTS = 3      # 단위별 판정에 필요한 큰 변화 쌍 수(4절)
PASS = 0.50         # recall 기준(4절)


def credit(score, pct):
    """외부 코드 budget()과 같은 균등 동점 credit."""
    score = pd.Series(score).reset_index(drop=True)
    slots = len(score) * pct / 100
    cut = score.sort_values(ascending=False).iloc[math.ceil(slots) - 1]
    above, tied = (score > cut).sum(), (score == cut).sum()
    return np.where(score > cut, 1.0, np.where(score == cut, (slots - above) / tied, 0.0))


def unique_pairs(p):
    """외부 코드 unique: 교체가 있는 쌍 중 transition_id마다 마지막 하나."""
    q = p[p.transition_id > 0]
    return q.groupby("transition_id", sort=False).tail(1)


def recalls(p, thr=1.0):
    rows = []
    for scope, sub in [("all", p), ("unique", unique_pairs(p))]:
        ev = (sub["abs_delta_pp"] > thr).astype(int).values
        for pct in (10, 20):
            row = {"scope": scope, "threshold_pp": thr, "budget_pct": pct, "pairs": len(sub), "events": int(ev.sum())}
            for s in SCORES:
                row[f"recall_{s}"] = float((credit(sub[s], pct) * ev).sum() / ev.sum()) if ev.sum() else np.nan
            rows.append(row)
    return rows


def decomposition(pairs, customers, lists):
    """300쌍 분해 지표 + 큰 변화 쌍의 peak 고객(2절 우리 쪽 추가)."""
    nxt = customers.set_index("customer_id")["next_revenue"].astype(float)
    sets = {k: set(g["customer_id"]) for k, g in lists.groupby(["method", *RULES])}
    ev = pairs[pairs.abs_delta_pp > 1].copy()
    peaks = []
    for r in ev.itertuples():
        a = sets[(r.method, *[getattr(r, f"{x}_a") for x in RULES])]
        b = sets[(r.method, *[getattr(r, f"{x}_b") for x in RULES])]
        moved = (a ^ b)
        peaks.append(nxt.loc[list(moved)].idxmax())
    ev["peak_customer"] = peaks
    vc = pd.Series(peaks, dtype=object).value_counts()
    return {
        "pairs": len(pairs),
        "moved_pairs": int((pairs.replacements > 0).sum()),
        "events_gt_0.5pp": int((pairs.abs_delta_pp > 0.5).sum()),
        "events_gt_1pp": len(ev),
        "events_gt_2pp": int((pairs.abs_delta_pp > 2).sum()),
        "spearman_repl_absdelta": float(pairs[["replacements", "abs_delta_pp"]].corr(method="spearman").iloc[0, 1]),
        "small_swap_gt1pp(<=4)": int(((pairs.replacements <= 4) & (pairs.abs_delta_pp > 1)).sum()),
        "big_swap_lt0.5pp(>=10)": int(((pairs.replacements >= 10) & (pairs.abs_delta_pp < 0.5)).sum()),
        "events_median_max_share_of_g": float(ev.max_share_of_g.median()) if len(ev) else np.nan,
        "events_distinct_peak_customers": int(vc.size),
        "events_share_top2_peaks": float(vc.head(2).sum() / len(ev)) if len(ev) else np.nan,
        "top2_peak_customers": ";".join(map(str, vc.head(2).index)),
    }, ev


def unit_verdict(rec_row):
    """4절: 단위 하나의 판정(주 점수 max_train_pp, 예산 20%)."""
    if rec_row["events"] < MIN_EVENTS:
        return "판정 불가"
    return "통함" if rec_row["recall_max_train_pp"] >= PASS else "안 통함"


def pooled_verdict(units):
    """units: [(events, recall_max_train_pp)] 판정 가능한 창들 → 묶음 판정."""
    units = [(e, r) for e, r in units if e >= MIN_EVENTS]
    if not units:
        return "판정 불가", np.nan, 0, 0
    pooled = sum(e * r for e, r in units) / sum(e for e, _ in units)
    n_pass = sum(r >= PASS for _, r in units)
    a, b = pooled >= PASS, n_pass > len(units) / 2
    v = "재현됨" if a and b else ("부분 재현" if a or b else "재현 안 됨")
    return v, pooled, n_pass, len(units)


def md(df, nd=2):
    out = ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * df.shape[1]]
    for _, r in df.iterrows():
        out.append("| " + " | ".join(f"{v:.{nd}f}" if isinstance(v, (float, np.floating)) else str(v) for v in r) + " |")
    return out
