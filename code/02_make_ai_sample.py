"""
02. AI 실험(RQ4)용 L1 샘플 만들기
- 원본(시트 겹침 제거 전 raw)에서 고정 시드로 20행을 무작위 추출
- 데이터셋 이름을 숨기고 컬럼명을 일반화
- 샘플에 어떤 결함 유형이 들어 있는지 기록 (AI에게는 주지 않음)
실행: python code/02_make_ai_sample.py
결과: etc/ai_experiment/pilot_20rows/L1_sample.csv, L1_sample_defects.txt (예비 실행용. 본 실험 L1은 샘플 없이 변수 설명만 줌)
"""
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parent.parent
SEED = 20261125
OUT = ROOT / "etc" / "ai_experiment" / "pilot_20rows"
OUT.mkdir(parents=True, exist_ok=True)

df = duckdb.sql(f"SELECT * FROM read_parquet('{(ROOT / 'output' / 'raw.parquet').as_posix()}')").df()
s = df.sample(n=20, random_state=SEED).sort_values("line_id")
generic = s.rename(columns={
    "invoice": "doc_id", "stock_code": "item_code", "description": "item_text",
    "quantity": "qty", "invoice_date": "ts", "price": "unit_price",
    "customer_id": "client_id", "country": "region"})[
    ["doc_id", "item_code", "item_text", "qty", "ts", "unit_price", "client_id", "region"]]
generic.to_csv(OUT / "L1_sample.csv", index=False)

flags = {
    "cancel (doc_id starts with C)": int(s["invoice"].str.startswith("C").sum()),
    "missing client_id": int(s["customer_id"].isna().sum()),
    "missing item_text": int(s["description"].isna().sum()),
    "non-digit item_code": int((~s["stock_code"].str.match(r"^[0-9]")).sum()),
    "unit_price <= 0": int((s["price"] <= 0).sum()),
    "negative qty": int((s["quantity"] < 0).sum()),
    "qty >= 1000": int((s["quantity"].abs() >= 1000).sum()),
}
txt = f"seed: {SEED}\nline_ids: {list(s['line_id'])}\n" + "\n".join(f"{k}: {v}" for k, v in flags.items())
(OUT / "L1_sample_defects.txt").write_text(txt + "\n", encoding="utf-8")
print(generic.to_csv(index=False)); print(txt)
