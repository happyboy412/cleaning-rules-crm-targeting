"""27. 원고 명세만으로 원본 엑셀에서 다시 계산하는 독립 검증 (2026-12-01, 수정 기록 D23)

파이프라인 코드(cleaning.py, targeting.py, bgnbd.py, DuckDB)를 쓰지 않고 원고 3장 명세대로 pandas로 새로 구현:
0단계 → 학습·평가 분할 → 취소 매칭(3단계) → 평가 실적 Y → 5개 방법 선정(BG/NBD는 lifetimes) → 포착률.
대상: 취소 3수준 × 비상품 2수준(수량 상한 미적용, 중복 유지) = 6개 시나리오 × 5개 방법 = 30개 포착률.
실행: python code/27_verify_from_excel.py input_data/online_retail_II.xlsx output/verification/verify_from_excel.csv
비교 기준: output/metrics.csv (population = U)의 capture, capture_R3_signed. 2026-12-01 실행: 30개 모두 차이 0.
"""
import hashlib, sys, math
import numpy as np, pandas as pd

XLSX = sys.argv[1]
NONP = {"POST", "DOT", "C2", "C3", "M", "m", "D", "S", "B", "BANK CHARGES", "AMAZONFEE", "CRUK",
        "ADJUST", "ADJUST2", "TEST001", "TEST002", "GIFT"}
def nonprod(s): return s.isin(NONP) | s.str.startswith("gift_0001")

sh = pd.read_excel(XLSX, sheet_name=None, dtype={"Invoice": str, "StockCode": str})
names = list(sh)
a, b = sh[names[0]], sh[names[1]]
a = a[a["InvoiceDate"] < "2010-12-01"]
df = pd.concat([a, b], ignore_index=True)
print("rows after overlap removal", len(df))
df["StockCode"] = df["StockCode"].astype(str).str.strip()
df["Invoice"] = df["Invoice"].astype(str)
isC = df["Invoice"].str.startswith("C")
keep = df["Customer ID"].notna() & (df["Price"] > 0) & ~df["Invoice"].str.startswith("A") & ~(~isC & (df["Quantity"] < 0))
df = df[keep].copy()
df["cid"] = df["Customer ID"].astype(int)
df["isC"] = df["Invoice"].str.startswith("C")
df["date"] = df["InvoiceDate"].dt.normalize()
df["line"] = np.arange(len(df))
tr = df[(df.InvoiceDate >= "2009-12-01") & (df.InvoiceDate < "2010-12-01")].copy()
ev = df[(df.InvoiceDate >= "2010-12-01") & (df.InvoiceDate < "2011-12-01")].copy()
U = np.sort(tr["cid"].unique())
print("U", len(U), "train rows", len(tr), "cancel-only", len(set(U) - set(tr.loc[~tr.isC, "cid"])))
K = math.ceil(0.1 * len(U)); print("k", K)

def match(d):
    """취소를 원구매에 매칭해 남은 수량을 돌려줌 (명세 3.3)."""
    d = d.sort_values(["InvoiceDate", "line"])
    rem = {}
    byk = {}
    for r in d.itertuples():
        if not r.isC:
            rem[r.line] = r.Quantity
            byk.setdefault((r.cid, r.StockCode), []).append((r.InvoiceDate, r.line, r.Price))
    canc_q = 0; unm_q = 0; canc_amt = 0; unm_amt = 0
    for r in d[d.isC].itertuples():
        q = -r.Quantity; canc_q += q; canc_amt += q * r.Price
        cands = [c for c in byk.get((r.cid, r.StockCode), []) if c[0] <= r.InvoiceDate]
        s1 = [c for c in cands if c[2] == r.Price and rem[c[1]] == q]
        if s1:
            c = max(s1, key=lambda c: (c[0], c[1])); rem[c[1]] = 0; continue
        left = q
        for c in sorted(cands, key=lambda c: (c[0], c[1]), reverse=True):
            t = min(left, rem[c[1]]); rem[c[1]] -= t; left -= t
            if left == 0: break
        unm_q += left; unm_amt += left * r.Price
    out = d[~d.isC].copy(); out["q2"] = out["line"].map(rem)
    return out[out.q2 > 0], canc_q, unm_q, canc_amt, unm_amt

# 평가 Y: 비상품 제외, 상한 없음, 중복 유지, 평가기간 안에서 매칭된 취소만 차감
evp = ev[~nonprod(ev.StockCode)]
evm, *_ = match(evp)
Y = (evm.q2 * evm.Price).groupby(evm.cid).sum().reindex(U).fillna(0)
Y_R3 = (evp.Quantity * evp.Price).groupby(evp.cid).sum().reindex(U).fillna(0)
print("U total Y", round(Y.sum(), 3), " Y_R3 total", round(Y_R3.sum(), 3))

H = pd.Series({c: int(hashlib.sha256(f"20261125:{c}".encode()).hexdigest()[:15], 16) for c in U})
REF = pd.Timestamp("2010-11-30")

def scen(S1, S2):
    d = tr if S2 == "include" else tr[~nonprod(tr.StockCode)]
    if S1 == "match":
        p, cq, uq, ca, ua = match(d)
        if S2 == "exclude": print(f"  match: cancel qty matched {(1-uq/cq):.4f}, unmatched amt share {ua/ca:.4f}")
        amt = (p.q2 * p.Price).groupby(p.cid).sum()
        days = p.groupby("cid")["date"].agg(["min", "max", "nunique"])
    else:
        p = d[~d.isC]
        days = p[p.Quantity > 0].groupby("cid")["date"].agg(["min", "max", "nunique"])
        src = d if S1 == "signed" else p
        amt = (src.Quantity * src.Price).groupby(src.cid).sum()
    f = pd.DataFrame(index=U)
    f["F"] = days["nunique"].reindex(U).fillna(0)
    f["M"] = amt.reindex(U).fillna(0)
    f["act"] = f.F > 0
    f["rec"] = (REF - days["max"]).dt.days.reindex(U)
    f["x"] = f.F - 1; f["tx"] = ((days["max"] - days["min"]).dt.days / 7).reindex(U); f["T"] = ((REF - days["min"]).dt.days / 7).reindex(U)
    return f

def quint(v):
    o = pd.DataFrame({"v": v, "h": H.reindex(v.index)}).sort_values(["v", "h"]).index
    n = len(o); return pd.Series(np.floor(5 * np.arange(n) / n) + 1, index=o).reindex(v.index)

def pick(f, score):
    o = pd.DataFrame({"act": f.act.astype(int), "v": score.fillna(-np.inf), "h": H})
    return list(o.sort_values(["act", "v", "h"], ascending=[False, False, True]).index[:K])

from lifetimes import BetaGeoFitter
res = {}
for S1 in ["match", "signed", "delete"]:
    for S2 in ["exclude", "include"]:
        f = scen(S1, S2); a = f[f.act]
        sc = {"past_sales": f.M, "purchase_days": f.F}
        mq = quint(a.M); mq[a.M < 0] = 1
        sc["rfm"] = (quint(-a.rec) + quint(a.F) + mq).reindex(U)
        bg = BetaGeoFitter(penalizer_coef=0.0); bg.fit(a.x, a.tx, a["T"])
        E = pd.Series(bg.conditional_expected_number_of_purchases_up_to_time(52, a.x, a.tx, a["T"]).values, index=a.index).reindex(U).fillna(0)
        sc["bgnbd"] = E; sc["bgnbd_spend"] = E * (f.M / f.F.where(f.act))
        for m, s in sc.items():
            s = s.where(f.act)
            L = pick(f, s)
            res[(S1, S2, m)] = (Y[L].sum() / Y.sum(), Y_R3[L].sum() / Y_R3.sum(), set(L))
        print(S1, S2, {m: round(100 * res[(S1, S2, m)][0], 2) for m in sc}, "params", np.round(bg.params_.values, 4))
out = pd.DataFrame([(k[0], k[1], k[2], v[0], v[1]) for k, v in res.items()], columns=["S1", "S2", "method", "capture", "capture_R3"])
out.to_csv(sys.argv[2], index=False)
for m in ["past_sales", "purchase_days", "rfm", "bgnbd", "bgnbd_spend"]:
    b = res[("match", "exclude", m)][2]
    print(m, "jaccard base vs signed/exclude", round(len(b & res[("signed", "exclude", m)][2]) / len(b | res[("signed", "exclude", m)][2]), 4),
          " S2 effect at match (pp)", round(100 * (res[("match", "exclude", m)][0] - res[("match", "include", m)][0]), 3))
