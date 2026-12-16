"""R(CLVTools·BTYD) 교차 검증용 BG/NBD 입력·Python 결과 내보내기 (탐색용, 원고 결과는 바꾸지 않음)

목적: BG/NBD를 R CLVTools 대신 Python(code/bgnbd.py)으로 구현했으므로(D8), 같은 입력을 R에서 다시 적합해
      모수·52주 기대 구매 횟수·상위 10% 명단이 같은지 준형 님 PC의 RStudio에서 확인할 수 있게 함.
실행: python code/31_export_for_r.py   (먼저 07_targets_and_metrics.py 실행)
입력: output/scenarios/customer_days.parquet, output/eval/scores.parquet, output/eval/targets.parquet,
      output/eval/bgnbd_fits.csv
결과(모두 output/eval/r_check/, .gitignore 대상 = 고객 단위 자료는 공개 저장소에 올리지 않음):
  bgnbd_input_<시나리오>.csv   고객별 customer_id, in_fit(유효 구매일 있음), x, t_x, T_cal(주), F, M,
                               tie_order(동점 처리 해시 순서, 1이 먼저), py_expected_52w, py_bgnbd_spend,
                               py_top_bgnbd, py_top_bgnbd_spend (모집단 U 상위 434명 여부)
  purchase_days_<시나리오>.csv  유효 구매일 기록(Id, Date) — CLVTools 입력(거래 기록을 받기 때문)
  python_params.csv            시나리오별 Python 적합 모수·로그우도
  README.txt                   열 설명
BG/NBD 입력이 서로 다른 시나리오는 4개뿐(S1·S2 조합, bgnbd_fits.csv의 input_key)이라 대표 시나리오 4개만 내보냄.
기준 시나리오 = s21(S1-match, S2-exclude, S3-none, S4-keep).
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rules_config as rc  # noqa: E402
from targeting import features, tie_hash  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
EV = ROOT / "output" / "eval"
OUT = EV / "r_check"
OUT.mkdir(exist_ok=True)

fits = pd.read_csv(EV / "bgnbd_fits.csv")
reps = fits.drop_duplicates("input_key")["scenario"].tolist()          # 입력별 첫 시나리오
base = [s for s in fits["scenario"] if s.endswith("S1-match_S2-exclude_S3-none_S4-keep")][0]
assert base in reps
print("내보낼 시나리오:", reps)

pops = pd.read_parquet(EV / "populations.parquet")
U = pd.Index(sorted(pops["customer_id"]))
assert len(U) == rc.N_CUSTOMERS
H = pd.Series([tie_hash(c) for c in U], index=U)
tie_order = H.rank(method="first").astype(int)                       # 해시 값(60비트)은 R double로 정확히 못 읽어 순서로 넘김

cd = pd.read_parquet(ROOT / "output" / "scenarios" / "customer_days.parquet")
scores = pd.read_parquet(EV / "scores.parquet")
targets = pd.read_parquet(EV / "targets.parquet")
targets = targets[targets["population"] == "U"]

for sid in reps:
    feat = features(cd[cd["scenario"] == sid], U)
    sc = scores[scores["scenario"] == sid].set_index("customer_id").reindex(U)
    out = pd.DataFrame({"customer_id": U, "in_fit": feat["act"].values.astype(int),
                        "x": feat["x"].values, "t_x": feat["tx"].values, "T_cal": feat["T"].values,
                        "F": feat["F"].values, "M": feat["M"].values, "tie_order": tie_order.reindex(U).values,
                        "py_expected_52w": sc["bgnbd"].values, "py_bgnbd_spend": sc["bgnbd_spend"].values})
    for m in ["bgnbd", "bgnbd_spend"]:
        top = set(targets[(targets["scenario"] == sid) & (targets["method"] == m)]["customer_id"])
        assert len(top) == rc.K_TARGET
        out[f"py_top_{m}"] = out["customer_id"].isin(top).astype(int)
    out.to_csv(OUT / f"bgnbd_input_{sid[:3]}.csv", index=False)
    # CLVTools는 고객 요약(x, t_x, T)이 아니라 거래 기록을 받으므로 구매일 기록(고객 × 날짜)도 내보냄
    log = cd[(cd["scenario"] == sid) & cd["is_purchase_day"] & cd["customer_id"].isin(U)]
    log = log.assign(Date=log["purchase_date"].dt.strftime("%Y-%m-%d"))[["customer_id", "Date"]] \
        .rename(columns={"customer_id": "Id"}).sort_values(["Id", "Date"])
    assert not log.duplicated().any() and log["Id"].nunique() == int(out["in_fit"].sum())
    log.to_csv(OUT / f"purchase_days_{sid[:3]}.csv", index=False)
    print(sid, "고객", len(out), "적합 대상", int(out["in_fit"].sum()))

p = fits[fits["scenario"].isin(reps)].copy()
p["file"] = "bgnbd_input_" + p["scenario"].str[:3] + ".csv"
p["is_baseline"] = (p["scenario"] == base).astype(int)
p["k_target"] = rc.K_TARGET
p["pred_weeks"] = rc.EVAL_WEEKS
p.to_csv(OUT / "python_params.csv", index=False)

(OUT / "README.txt").write_text(
    "R 교차 검증용 파일 (code/31_export_for_r.py가 만듦)\n"
    "bgnbd_input_sXX.csv: 고객 4,334명(모집단 U). in_fit=1인 고객만 BG/NBD 적합에 씀.\n"
    "  x=반복 구매일 수, t_x=첫~마지막 구매일(주), T_cal=첫 구매일~기준일 2010-11-30(주), F=구매일 수, M=순매출\n"
    "  tie_order=동점 처리 순서(작을수록 먼저), py_*=Python 결과, py_top_*=상위 434명이면 1\n"
    "purchase_days_sXX.csv: 유효 구매일 기록(Id, Date). CLVTools가 이것으로 x, t_x, T를 직접 계산함.\n"
    "python_params.csv: Python 적합 모수(r, alpha, a, b)와 로그우도. is_baseline=1이 기준 시나리오.\n",
    encoding="utf-8")
print("완료:", OUT)
