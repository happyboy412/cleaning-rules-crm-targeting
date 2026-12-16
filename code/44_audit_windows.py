"""외부 점검 코드(targeting_audit.py)의 '학습기간 정보로 큰 변화 쌍 찾기'를 기간 분할 창 7개에서 재현
(외부 심사 2차 의견, 결과 산출 뒤 추가한 탐색적 분석, D45, 원고 미반영)
지표·판정 기준은 적용 전에 etc/risk_audit_definitions.md로 고정(커밋 214dd33). 추가 지표·판정은 code/audit_extra.py.

실행: python code/44_audit_windows.py   (먼저 01로 output/raw.parquet 생성. 주 분석 결과 파일은 덮어쓰지 않음)
창 정의·정제·선정은 16(기간 분할)과 같음: 학습 12개월 · 평가 6개월, 2009-12 ~ 2010-06 시작 7개 창, BG/NBD 26주.
16의 함수(scenario_days, eval_y)를 그대로 불러 씀(16의 실행부는 돌리지 않음).
창마다 입력: train_revenue = 그 창 기준 시나리오(매칭·비상품 제외·상한 없음·중복 유지)의 학습기간 순매출(음수는 0,
유효 구매일 없는 고객 포함), next_revenue = 그 창 평가기간 Y. 명단 = 16과 같은 선정. 외부 코드는 고치지 않고 창마다 새 폴더에 실행.
결과: output/reviewer_checks/audit_windows/
  w<시작>/input/*.csv (git 제외), w<시작>/run/{pairs,budgets,unique_budgets}.csv
  summary_budgets.csv, summary_unique_budgets.csv, summary_pairs.csv, report.md
점검: 창별 포착률이 output/window_slide.csv와 같은지 확인.
"""
import math
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_extra as ax  # noqa: E402

HERE = Path(__file__).resolve().parent
src = (HERE / "16_window_slide.py").read_text(encoding="utf-8")
ns = {"__file__": str(HERE / "16_window_slide.py"), "__name__": "w16"}
exec(compile(src.split('if "--check" in sys.argv:')[0], "16_window_slide.py", "exec"), ns)
scenario_days, eval_y, add_months, con, step0 = ns["scenario_days"], ns["eval_y"], ns["add_months"], ns["con"], ns["step0"]
targeting = ns["targeting"]
from targeting import METHODS, features, scores, select, tie_hash  # noqa: E402

ROOT = HERE.parent
OUT = ROOT / "output"
AD = OUT / "reviewer_checks" / "audit_windows"
EXT = HERE / "external" / "targeting_audit.py"
LAB = {"S1": "cancellation", "S2": "non_product", "S3": "cap", "S4": "duplicates"}
if AD.exists():
    shutil.rmtree(AD)
AD.mkdir(parents=True)
ws = pd.read_csv(OUT / "window_slide.csv")


def parse(sid):
    p = sid.split("_")
    return {"S1": p[1][3:], "S2": p[2][3:], "S3": p[3][3:], "S4": p[4][3:]}


B, UB, PS, info = [], [], [], []
for i in range(7):
    ts = add_months("2009-12-01", i)
    te, ee = add_months(ts, 12), add_months(ts, 18)
    U = pd.Index(sorted(con.execute(f"""SELECT DISTINCT customer_id FROM raw WHERE {step0}
        AND invoice_date >= '{ts}' AND invoice_date < '{te}'""").df()["customer_id"]))
    k = math.ceil(0.1 * len(U))
    H = pd.Series([tie_hash(c) for c in U], index=U)
    targeting.REF = pd.Timestamp(te) - pd.Timedelta(days=1)
    Y = eval_y(te, ee).reindex(U).fillna(0)
    assert (Y >= -1e-9).all()
    Y = Y.clip(lower=0)
    cds = scenario_days(ts, te)
    base = [s for s in cds if s.endswith("S1-match_S2-exclude_S3-none_S4-keep")][0]
    cache, sel, train = {}, {}, None
    for sid, cd in cds.items():
        f = features(cd, U)
        if sid == base:
            train = f["M"].clip(lower=0)
            n_neg = int((f["M"] < 0).sum())
        sc, _ = scores(f, H, cache, t_weeks=26)
        for m in METHODS:
            sel[(sid, m)] = select(sc, H, m, U, k)
    # 16 결과와 같은지
    w = ws[ws.window == ts].set_index(["scenario", "method"])["capture"]
    dmax = max(abs(Y.loc[A].sum() / Y.sum() - w[(sid, m)]) for (sid, m), A in sel.items())
    assert dmax < 1e-9, (ts, dmax)
    wd = AD / f"w{ts[:7]}"
    (wd / "input").mkdir(parents=True)
    pd.DataFrame({"customer_id": U.astype(str), "train_revenue": train.map("{:.2f}".format).values,
                  "next_revenue": Y.map("{:.2f}".format).values}).to_csv(wd / "input" / "customers.csv", index=False)
    pd.DataFrame([{"method": m, **{LAB[s]: v for s, v in parse(sid).items()}, "customer_id": str(c)}
                  for (sid, m), A in sel.items() for c in A]).to_csv(wd / "input" / "lists.csv", index=False)
    subprocess.run([sys.executable, "-I", str(EXT), "--customers", str(wd / "input" / "customers.csv"),
                    "--lists", str(wd / "input" / "lists.csv"), "--out", str(wd / "run")], check=True, capture_output=True)
    for name, acc in [("budgets", B), ("unique_budgets", UB), ("pairs", PS)]:
        acc.append(pd.read_csv(wd / "run" / f"{name}.csv", encoding="utf-8-sig").assign(window=ts))
    info.append({"window": ts, "N": len(U), "k": k, "train_negative_set_to_0": n_neg, "capture_check_maxdiff": dmax})
    print(ts, "완료", flush=True)

budgets, ub, pairs, info = (pd.concat(B), pd.concat(UB), pd.concat(PS), pd.DataFrame(info))
budgets.to_csv(AD / "summary_budgets.csv", index=False)
ub.to_csv(AD / "summary_unique_budgets.csv", index=False)
pairs.to_csv(AD / "summary_pairs.csv", index=False)

# ---------------- 정의 문서 2~4절: 추가 지표와 판정 ----------------
units = [("main(12+12, 비교용)", OUT / "reviewer_checks" / "audit")] + \
        [(w, AD / f"w{w[:7]}") for w in info["window"]]
REC, DEC, EVS = [], [], []
for name, d in units:
    p = pd.read_csv(d / "run" / "pairs.csv", encoding="utf-8-sig")
    c = pd.read_csv(d / "input" / "customers.csv", dtype={"customer_id": str})
    l = pd.read_csv(d / "input" / "lists.csv", dtype=str)
    for thr in (0.5, 1.0, 2.0):
        REC += [dict(unit=name, **r) for r in ax.recalls(p, thr)]
    s, ev = ax.decomposition(p, c, l)
    DEC.append(dict(unit=name, **s))
    EVS.append(ev.assign(unit=name))
REC, DEC = pd.DataFrame(REC), pd.DataFrame(DEC)
REC.to_csv(AD / "recall_thresholds.csv", index=False)
DEC.to_csv(AD / "decomposition.csv", index=False)
pd.concat(EVS).to_csv(AD / "events_gt_1pp.csv", index=False)

main_rec = REC[REC.unit.str.startswith("main")]
win_rec = REC[~REC.unit.str.startswith("main")]
VER = []
for scope in ("all", "unique"):
    r = win_rec[(win_rec.threshold_pp == 1.0) & (win_rec.budget_pct == 20) & (win_rec.scope == scope)]
    v, pooled, n_pass, n_units = ax.pooled_verdict(list(zip(r.events, r.recall_max_train_pp)))
    better = int(((r.events >= ax.MIN_EVENTS) & (r.recall_max_train_pp > r.recall_replacements)).sum())
    VER.append(dict(scope=scope, verdict=v, pooled_recall=pooled, windows_pass=n_pass, windows_judged=n_units,
                    windows_max_train_beats_replacements=better,
                    unit_verdicts="; ".join(f"{u}: {ax.unit_verdict(x)}" for u, x in zip(r.unit, r.to_dict("records")))))
VER = pd.DataFrame(VER)
VER.to_csv(AD / "verdict.csv", index=False)

L = ["# 위험 쌍 사전 탐지·300쌍 분해의 기간 분할 창 재현 (결과 산출 뒤 추가, 탐색적·기술 통계)", "",
     "- 정의·판정 기준: etc/risk_audit_definitions.md (적용 전 커밋 214dd33). 창 7개(학습 12개월 · 평가 6개월), 포착률이 16(window_slide.csv)과 같음 확인.",
     "- 쌍은 서로 독립이 아니므로 검정 없음. recall 무작위 기대 = 0.10(예산 10%)·0.20(20%). 주 기간 행은 비교용(판정에 안 씀).", ""]
L += ax.md(info) + [""]
L += ["## 1. 판정 (주 점수 max_train_pp, 예산 20%, |변화| > 1%p, 큰 변화 쌍 3개 이상인 창만)", ""] + ax.md(VER) + [""]
k1 = REC[(REC.threshold_pp == 1.0)].drop(columns="threshold_pp")
L += ["## 2. 사전 탐지 recall (|변화| > 1%p)", ""] + ax.md(k1) + [""]
L += ["## 3. 기준 0.5·2%p 민감도 (예산 20%)", ""] + ax.md(REC[(REC.threshold_pp != 1.0) & (REC.budget_pct == 20)]) + [""]
L += ["## 4. 300쌍 분해", ""] + ax.md(DEC) + [""]
(AD / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print(VER.to_string())
print("완료")
