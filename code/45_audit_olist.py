"""위험 쌍 사전 탐지·300쌍 분해를 Olist에 같은 지표로 적용 (외부 심사 2차 의견, 결과 산출 뒤 추가한 탐색적 분석, D45, 원고 미반영)
지표·판정 기준은 적용 전에 etc/risk_audit_definitions.md로 고정(커밋 214dd33). 추가 지표·판정은 code/audit_extra.py.

실행: python code/45_audit_olist.py   (먼저 17로 Olist 자료를 받음. 주 분석·18·22 결과 파일은 덮어쓰지 않음)
자료 준비·선정은 22와 같음(22가 18의 자료 준비 코드를 그대로 실행): 기준 시나리오 delivered·exclude·none·keep, k = ⌈0.1·U⌉.
입력: train_revenue = 기준 시나리오 학습기간 순매출(음수 → 0), next_revenue = 22의 Y(음수 → 0). 포착률이 18(olist_metrics.csv)과 같은지 확인.
결과: output/reviewer_checks/audit_olist/ (input/ 은 git 제외, run/, recall_thresholds.csv, decomposition.csv, events_gt_1pp.csv, verdict.csv, report.md)
"""
import importlib.util
import math
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit_extra as ax  # noqa: E402
import targeting  # noqa: E402
from targeting import METHODS, scores, select, tie_hash  # noqa: E402

ROOT = HERE.parent
OUT = ROOT / "output"
AD = OUT / "reviewer_checks" / "audit_olist"
EXT = HERE / "external" / "targeting_audit.py"

spec = importlib.util.spec_from_file_location("x22", HERE / "22_external_bootstrap.py")
x22 = importlib.util.module_from_spec(spec)
argv0 = sys.argv[:]
sys.argv = sys.argv[:1] + ["0"]
spec.loader.exec_module(x22)
sys.argv = argv0
x22.NS["run_olist"]()
c, U, feats = x22.setup("Olist")
levels = list(c["levels"])
assert levels == ["S1", "S2", "S3", "S4"]
k = math.ceil(0.1 * len(U))
H = pd.Series([tie_hash(x) for x in U], index=U)
Y = c["Y"].reindex(U).fillna(0.0)
n_neg_y = int((Y < 0).sum())
Y = Y.clip(lower=0)
targeting.REF = pd.Timestamp(c["ref"])
cache, sel = {}, {}
for key, f in feats.items():
    sc, fit = scores(f, H, cache, t_weeks=c["t_weeks"])
    assert fit["converged"]
    for m in METHODS:
        sel[(key, m)] = select(sc, H, m, U, k)
m18 = pd.read_csv(OUT / "external" / "olist_metrics.csv")
dmax = max(abs(c["Y"].loc[sel[(tuple(r[l] for l in levels), r["method"])]].sum() / c["Y"].sum() - r["capture"])
           for _, r in m18.iterrows())
assert dmax < 1e-9, dmax
base = feats[c["baseline"]]
n_neg_train = int((base["M"] < 0).sum())
train = base["M"].clip(lower=0).fillna(0.0)

if AD.exists():
    shutil.rmtree(AD)
(AD / "input").mkdir(parents=True)
pd.DataFrame({"customer_id": U.astype(str), "train_revenue": train.reindex(U).map("{:.2f}".format).values,
              "next_revenue": Y.map("{:.2f}".format).values}).to_csv(AD / "input" / "customers.csv", index=False)
pd.DataFrame([{"method": m, **dict(zip(ax.RULES, key)), "customer_id": str(x)}
              for (key, m), A in sel.items() for x in A]).to_csv(AD / "input" / "lists.csv", index=False)
rr = subprocess.run([sys.executable, "-I", str(EXT), "--customers", str(AD / "input" / "customers.csv"),
                     "--lists", str(AD / "input" / "lists.csv"), "--out", str(AD / "run")],
                    check=True, capture_output=True, text=True)

p = pd.read_csv(AD / "run" / "pairs.csv", encoding="utf-8-sig")
assert len(p) == 300
cu = pd.read_csv(AD / "input" / "customers.csv", dtype={"customer_id": str})
li = pd.read_csv(AD / "input" / "lists.csv", dtype=str)
REC = pd.DataFrame([dict(unit="Olist", **r) for thr in (0.5, 1.0, 2.0) for r in ax.recalls(p, thr)])
s, ev = ax.decomposition(p, cu, li)
DEC = pd.DataFrame([dict(unit="Olist", **s)])
REC.to_csv(AD / "recall_thresholds.csv", index=False)
DEC.to_csv(AD / "decomposition.csv", index=False)
ev.to_csv(AD / "events_gt_1pp.csv", index=False)
VER = []
for scope in ("all", "unique"):
    r = REC[(REC.threshold_pp == 1.0) & (REC.budget_pct == 20) & (REC.scope == scope)].iloc[0].to_dict()
    v = ax.unit_verdict(r)
    VER.append(dict(scope=scope, verdict={"통함": "재현됨", "안 통함": "재현 안 됨"}.get(v, v), events=r["events"],
                    recall_max_train_pp=r["recall_max_train_pp"], recall_replacements=r["recall_replacements"]))
VER = pd.DataFrame(VER)
VER.to_csv(AD / "verdict.csv", index=False)
info = pd.DataFrame([dict(N=len(U), k=k, eval_buyers=int((Y > 0).sum()), train_negative_set_to_0=n_neg_train,
                          next_negative_set_to_0=n_neg_y, capture_check_maxdiff=dmax)])
L = ["# 위험 쌍 사전 탐지·300쌍 분해의 Olist 재현 (결과 산출 뒤 추가, 탐색적·기술 통계)", "",
     "- 정의·판정 기준: etc/risk_audit_definitions.md (적용 전 커밋 214dd33). 포착률이 18(olist_metrics.csv)과 같음 확인.",
     f"- 외부 코드 실행: {rr.stdout.strip()}", "- 쌍은 서로 독립이 아니므로 검정 없음. recall 무작위 기대 = 0.10·0.20.", ""]
L += ax.md(info) + [""]
L += ["## 1. 판정 (주 점수 max_train_pp, 예산 20%, |변화| > 1%p, 큰 변화 쌍 3개 이상일 때만)", ""] + ax.md(VER) + [""]
L += ["## 2. 사전 탐지 recall", ""] + ax.md(REC) + [""]
L += ["## 3. 300쌍 분해", ""] + ax.md(DEC) + [""]
g = p.groupby(["method", "changed_rule"]).agg(pairs=("delta_pp", "size"), moved=("replacements", lambda x: int((x > 0).sum())),
                                              repl_med=("replacements", "median"), absd_max=("abs_delta_pp", "max"),
                                              gt1=("event_gt_1pp", "sum")).reset_index()
L += ["### 방법 × 바뀐 규칙", ""] + ax.md(g) + [""]
(AD / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print(VER.to_string())
print("완료")
