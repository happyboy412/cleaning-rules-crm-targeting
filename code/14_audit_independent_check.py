"""전체 점검(2026-11-26, LLM 실험 전): 핵심 수치를 기존 코드와 다른 방식으로 다시 계산해 대조

기존 파이프라인(DuckDB·cleaning.py·targeting.py)을 쓰지 않고 pandas만으로 독립 구현해 같은 값이 나오는지 본다.
결과를 바꾸는 코드가 아니라 검증용이다.
실행: python code/14_audit_independent_check.py   (먼저 05, 07 실행)
결과: output/audit_independent_check.md

점검 항목
 A. 원본 엑셀 ↔ output/raw.parquet: 행 수, 시트별 행 수, 주요 열 내용 해시
 B. 0단계 전처리 → U = 4,334명, 학습기간 402,701행
 C. 시나리오 s21(기준)·s13(부호 합산)·s05(삭제)의 고객별 순매출·구매일 수를 pandas로 다시 계산해 customer_days와 대조
 D. 평가 실적 Y: 취소 매칭을 (고객, 상품)별 사건 순서로 다시 구현해 eval_y.parquet의 Y와 대조, Y_R3(부호 합산) 대조
 E. 기준 시나리오 과거 매출·구매일 수 상위 434명 명단과 포착률을 다시 계산해 targets.parquet·metrics.csv와 대조
 F. BG/NBD: Python lifetimes 패키지로 기준 시나리오를 다시 적합해 모수와 상위 434명 명단 대조
"""
import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rules_config as rc  # noqa: E402  (값만 가져옴: 기간, 비상품 목록, seed)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
res = []


def check(name, ok, detail=""):
    res.append((name, "PASS" if ok else "FAIL", detail))
    print(("PASS " if ok else "FAIL ") + name, detail)


# ---------------- A. 원본 ↔ raw.parquet ----------------
raw = pd.read_parquet(OUT / "raw.parquet")
xl = pd.read_excel(ROOT / "input_data" / "online_retail_II.xlsx", sheet_name=None, dtype={"Invoice": str, "StockCode": str})
xl_rows = {k: len(v) for k, v in xl.items()}
check("A1 원본 행 수 = raw.parquet 행 수", sum(xl_rows.values()) == len(raw), f"엑셀 {xl_rows}, parquet {len(raw):,}")
check("A2 시트별 행 수 일치", all((raw["sheet"] == k).sum() == n for k, n in xl_rows.items()))


def h(df, cols):
    return hashlib.sha256(pd.util.hash_pandas_object(df[cols].reset_index(drop=True), index=False).values.tobytes()).hexdigest()[:16]


ok = True
for k, v in xl.items():
    a = v.rename(columns={"Invoice": "invoice", "StockCode": "stock_code", "Quantity": "quantity", "Price": "price",
                          "Customer ID": "customer_id", "InvoiceDate": "invoice_date"})
    b = raw[raw["sheet"] == k].sort_values("row_in_sheet")
    a = a[["invoice", "stock_code", "quantity", "price", "customer_id", "invoice_date"]].copy()
    b = b[["invoice", "stock_code", "quantity", "price", "customer_id", "invoice_date"]].copy()
    for d in (a, b):
        d["invoice"] = d["invoice"].astype(str).str.strip()       # 01 코드가 적재 때 앞뒤 공백을 지움(문서화된 처리)
        d["stock_code"] = d["stock_code"].astype(str).str.strip()
        d["quantity"] = d["quantity"].astype("int64")
        d["price"] = d["price"].astype(float).round(6)
        d["customer_id"] = pd.to_numeric(d["customer_id"]).astype("Float64")
        d["invoice_date"] = pd.to_datetime(d["invoice_date"])
    ok &= h(a, list(a.columns)) == h(b, list(b.columns))
n_ws = sum(int((v["StockCode"].astype(str) != v["StockCode"].astype(str).str.strip()).sum()
               + (v["Invoice"].astype(str) != v["Invoice"].astype(str).str.strip()).sum()) for v in xl.values())
check("A3 송장·상품·수량·가격·고객·일시 내용이 엑셀과 같음 (시트별 해시, 앞뒤 공백 제거 후)", ok,
      f"엑셀에서 앞뒤 공백이 있던 송장·상품 코드 {n_ws}건은 01 코드가 공백을 지워 적재")

# ---------------- B. 0단계, U ----------------
first = raw.groupby("sheet")["invoice_date"].min().idxmin()
s0 = raw[~((raw["sheet"] == first) & (raw["invoice_date"] >= "2010-12-01"))]
s0 = s0[s0["customer_id"].notna() & (s0["price"] > 0) & ~s0["invoice"].str.startswith("A")
        & ~(~s0["invoice"].str.startswith("C") & (s0["quantity"] < 0))]
tr = s0[(s0["invoice_date"] >= rc.TRAIN_START) & (s0["invoice_date"] < rc.TRAIN_END)].copy()
U = pd.Index(sorted(tr["customer_id"].astype(int).unique()))
check("B1 U = 4,334명, 학습기간 402,701행", len(U) == 4334 and len(tr) == 402701, f"U {len(U):,}, 행 {len(tr):,}")
tr["customer_id"] = tr["customer_id"].astype(int)
tr["c"] = tr["invoice"].str.startswith("C")
tr["np"] = tr["stock_code"].isin(rc.NON_PRODUCT_CODES) | tr["stock_code"].str.startswith(tuple(rc.NON_PRODUCT_PREFIXES))
tr["d"] = tr["invoice_date"].dt.normalize()


# ---------------- 취소 매칭 독립 구현 ----------------
def match_independent(df):
    """(고객, 상품)별로 시각 순 사건을 처리. 취소 1건마다: 같은 단가·남은 수량이 취소 수량과 같은 가장 최근 구매가 있으면
    그 구매를 0으로, 없으면 최근 구매부터 차감. 반환: 행별 남은 수량(구매 행만)."""
    rem = {}
    # 같은 시각의 구매와 취소는 구매를 먼저 처리 (파이프라인 명세: 취소 시각 이전·같은 시각 구매가 후보)
    df = df.assign(_o=df["c"].astype(int)).sort_values(["invoice_date", "_o", "line_id"])
    for (cid, sc), g in df.groupby(["customer_id", "stock_code"], sort=False):
        stack = []  # [line_id, 남은 수량, 단가, 시각]
        for r in g.itertuples(index=False):
            if not r.c:
                stack.append([r.line_id, int(r.quantity), round(float(r.price), 6), r.invoice_date])
                continue
            need = -int(r.quantity)
            prior = [b for b in stack if b[3] <= r.invoice_date]
            exact = [b for b in prior if b[1] == need and b[2] == round(float(r.price), 6)]
            if need > 0 and exact:
                exact[-1][1] = 0
                continue
            for b in reversed(prior):
                if need <= 0:
                    break
                t = min(b[1], need)
                if t > 0:
                    b[1] -= t
                    need -= t
        for b in stack:
            rem[b[0]] = b[1]
    return pd.Series(rem)


# ---------------- C. 시나리오 재계산 ----------------
cd = pd.read_parquet(OUT / "scenarios" / "customer_days.parquet")
base = tr[~tr["np"]]  # S2 제외, S3 없음, S4 유지
variants = {}
# s13: signed, exclude, none, keep
sg = base.copy(); sg["amt"] = sg["quantity"] * sg["price"]
variants["s13_S1-signed_S2-exclude_S3-none_S4-keep"] = (sg.groupby("customer_id")["amt"].sum(),
                                                        sg[~sg["c"]].groupby("customer_id")["d"].nunique())
dl = base[~base["c"]].copy(); dl["amt"] = dl["quantity"] * dl["price"]
variants["s05_S1-delete_S2-exclude_S3-none_S4-keep"] = (dl.groupby("customer_id")["amt"].sum(),
                                                        dl.groupby("customer_id")["d"].nunique())
rem = match_independent(base)
mt = base[~base["c"]].copy(); mt["q"] = mt["line_id"].map(rem); mt = mt[mt["q"] > 0]; mt["amt"] = mt["q"] * mt["price"]
variants["s21_S1-match_S2-exclude_S3-none_S4-keep"] = (mt.groupby("customer_id")["amt"].sum(),
                                                       mt.groupby("customer_id")["d"].nunique())
for sid, (M, F) in variants.items():
    c = cd[cd["scenario"] == sid]
    M0 = c.groupby("customer_id")["net_amount"].sum().reindex(U).fillna(0)
    F0 = c[c["is_purchase_day"]].groupby("customer_id").size().reindex(U).fillna(0)
    M, F = M.reindex(U).fillna(0), F.reindex(U).fillna(0)
    check(f"C {sid[:3]} 고객별 순매출·구매일 수 일치", np.allclose(M, M0, atol=1e-6) and (F == F0).all(),
          f"순매출 최대 차이 {np.abs(M - M0).max():.2e}, 구매일 수 다른 고객 {(F != F0).sum()}명")

# ---------------- D. 평가 실적 Y ----------------
ev = s0[(s0["invoice_date"] >= rc.TRAIN_END) & (s0["invoice_date"] < rc.EVAL_END)].copy()
ev["customer_id"] = ev["customer_id"].astype(int)
ev["c"] = ev["invoice"].str.startswith("C")
ev = ev[~(ev["stock_code"].isin(rc.NON_PRODUCT_CODES) | ev["stock_code"].str.startswith(tuple(rc.NON_PRODUCT_PREFIXES)))]
er = match_independent(ev)
eb = ev[~ev["c"]].copy(); eb["amt"] = eb["line_id"].map(er) * eb["price"]
Y = eb.groupby("customer_id")["amt"].sum().reindex(U).fillna(0)
Y3 = (ev["quantity"] * ev["price"]).groupby(ev["customer_id"]).sum().reindex(U).fillna(0)
ey = pd.read_parquet(OUT / "eval" / "eval_y.parquet").set_index("customer_id").reindex(U)
check("D1 Y(평가기간 매칭 차감) 일치", np.allclose(Y, ey["Y"], atol=1e-6), f"U 합 {Y.sum():,.2f} vs {ey['Y'].sum():,.2f}")
check("D2 Y_R3(부호 합산) 일치", np.allclose(Y3, ey["Y_R3_signed"], atol=1e-6))

# ---------------- E. 명단과 포착률 ----------------
H = pd.Series([int(hashlib.sha256(f"{rc.TIE_SEED}:{c}".encode()).hexdigest()[:15], 16) for c in U], index=U)
tg = pd.read_parquet(OUT / "eval" / "targets.parquet").query("population == 'U'")
met = pd.read_csv(OUT / "metrics.csv").query("population == 'U'")
k = 434
for sid, (M, F) in variants.items():
    M, F = M.reindex(U).fillna(0), F.reindex(U).fillna(0)
    for m, v in [("past_sales", M), ("purchase_days", F)]:
        o = pd.DataFrame({"act": (F > 0).astype(int), "v": v, "h": H}).sort_values(["act", "v", "h"], ascending=[False, False, True])
        A = set(o.index[:k])
        A0 = set(tg[(tg["scenario"] == sid) & (tg["method"] == m)]["customer_id"])
        cap = Y[list(A)].sum() / Y.sum()
        cap0 = met[(met["scenario"] == sid) & (met["method"] == m)]["capture"].iloc[0]
        check(f"E {sid[:3]} {m} 명단·포착률 일치", A == A0 and abs(cap - cap0) < 1e-9, f"포착률 {cap:.6f} vs {cap0:.6f}")

# ---------------- F. BG/NBD ↔ lifetimes ----------------
try:
    from lifetimes import BetaGeoFitter
    M, F = variants["s21_S1-match_S2-exclude_S3-none_S4-keep"]
    g = mt.groupby("customer_id")["d"].agg(["min", "max", "nunique"])
    ref = pd.Timestamp(rc.REF_DATE)
    x = g["nunique"] - 1; tx = (g["max"] - g["min"]).dt.days / 7; T = (ref - g["min"]).dt.days / 7
    bg = BetaGeoFitter(penalizer_coef=0.0).fit(x, tx, T)
    E = pd.Series(bg.conditional_expected_number_of_purchases_up_to_time(rc.EVAL_WEEKS, x, tx, T), index=g.index).reindex(U)
    o = pd.DataFrame({"act": E.notna().astype(int), "v": E.fillna(-1), "h": H}).sort_values(["act", "v", "h"], ascending=[False, False, True])
    A = set(o.index[:k])
    A0 = set(tg[(tg["scenario"] == "s21_S1-match_S2-exclude_S3-none_S4-keep") & (tg["method"] == "bgnbd")]["customer_id"])
    fits = pd.read_csv(OUT / "eval" / "bgnbd_fits.csv").query("scenario == 's21_S1-match_S2-exclude_S3-none_S4-keep'").iloc[0]
    p = bg.params_
    check("F BG/NBD 기준 시나리오: lifetimes와 상위 434명 명단 비교", len(A & A0) >= 432,
          f"겹침 {len(A & A0)}/434; lifetimes r={p['r']:.4f}, alpha={p['alpha']:.3f}, a={p['a']:.4f}, b={p['b']:.4f} / "
          f"본 연구 r={fits['r']:.4f}, alpha={fits['alpha']:.3f}, a={fits['a']:.4f}, b={fits['b']:.4f}")
except ImportError:
    check("F BG/NBD lifetimes 대조", False, "lifetimes 미설치")

lines = ["# 독립 재계산 점검 (2026-11-26, LLM 실험 전)", "",
         "기존 파이프라인(DuckDB, cleaning.py, targeting.py)을 쓰지 않고 pandas로 다시 계산한 값과 대조했다.", "",
         f"- 결과: {sum(r[1] == 'PASS' for r in res)}/{len(res)} PASS", "", "| 항목 | 결과 | 내용 |", "|---|---|---|"]
lines += [f"| {a} | {b} | {c} |" for a, b, c in res]
(OUT / "audit_independent_check.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
