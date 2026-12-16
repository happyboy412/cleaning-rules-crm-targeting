"""외부 심사 의견(2차)이 준 점검 코드 targeting_audit.py 실행 + 상위 고객 한 명씩 제외 (결과 산출 뒤 추가한 탐색적 분석, D43)

실행: python code/42_targeting_audit.py
      (먼저 05·07 실행: output/scenarios/customer_days.parquet, output/eval/eval_y.parquet 필요.
       주 분석 결과 파일은 덮어쓰지 않음)
외부 코드: code/external/targeting_audit.py (외부 AI 심사자가 준 코드를 고치지 않고 그대로 둠, 표준 라이브러리만 씀)
결과: output/reviewer_checks/audit/
  input/customers.csv    U 4,334명. train_revenue = 기준 시나리오(매칭·비상품 제외·상한 없음·중복 유지)의 학습기간 순매출
                         (과거 매출 방법의 점수와 같음, 모든 비교에 하나로 고정;
                         기준 시나리오에 유효 구매일이 없는 105명은 0), next_revenue = 평가기간 Y(주 참조)
  input/lists.csv        24개 시나리오 × 5개 방법의 선정 명단(각 434명, 07과 같은 선정 규칙: 유효 구매일·점수·해시 동점)
  run/pairs.csv          한 규칙만 다른 명단 쌍 300개(방법당 60개)의 교체 수, 포착률 변화, 교체 고객 매출 G, 최대 고객 비중 등
  run/budgets.csv        학습기간 정보(교체 수, 교체 고객 학습기간 매출 합·최댓값)로 쌍을 정렬했을 때 상위 10%·20% 안에
                         |포착률 변화| > 1%p 쌍이 얼마나 들어오는지
  run/unique_budgets.csv 같은 교체 조합을 한 번만 센 경우
  thresholds.csv         같은 점검을 0.5%p·1%p·2%p 기준으로 다시 계산(우리 쪽 추가, 무작위 정렬의 기대 비율 = 예산 비율)
  drop_top_individual.csv 평가기간 Y 상위 1~50위 고객을 한 명씩 빼고 다시 선정한 규칙 효과 30개 점추정(41의 (a)와 같은 방식)
  report.md              요약

주의: 쌍 방향은 외부 코드 규칙대로 라벨 알파벳 순(delete<match<signed, exclude<include, cap<none, drop<keep)이라
      delta_pp 부호가 원고의 규칙 효과 방향과 다를 수 있음 → 요약은 |변화| 기준. 300쌍은 같은 명단을 공유해 독립이 아니므로
      검정 없이 기술 통계로만 보고함.
"""
import math
import os
import shutil
import subprocess
import sys

for _v in ["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"]:
    os.environ.setdefault(_v, "1")
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rules_config as rc  # noqa: E402
from targeting import METHODS, features, scores, select, tie_hash  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
EV = OUT / "eval"
AD = OUT / "reviewer_checks" / "audit"
EXT = Path(__file__).resolve().parent / "external" / "targeting_audit.py"
SWITCH_ORDER = ["S1", "S2", "S3", "S4"]
LABELS = dict(zip(SWITCH_ORDER, ["cancellation", "non_product", "cap", "duplicates"]))
N_TOP = int(os.environ.get("N_TOP", "50"))

ydf = pd.read_parquet(EV / "eval_y.parquet").set_index("customer_id")
U = pd.Index(ydf.index)
Y = ydf["Y"]
H = pd.Series([tie_hash(c) for c in U], index=U)


def parse(sid):
    p = sid.split("_")
    return {"S1": p[1][3:], "S2": p[2][3:], "S3": p[3][3:], "S4": p[4][3:]}


CD = pd.read_parquet(OUT / "scenarios" / "customer_days.parquet")
FEATS = {sid: features(d, U) for sid, d in CD.groupby("scenario")}
SIDS = sorted(FEATS)
BASE = [s for s in SIDS if parse(s) == rc.BASELINE][0]


# ---------------- 41과 같은 함수 ----------------
def run_population(feats, pop, k, Hs, Ys):
    cache, sel, sc_all, ok = {}, {}, {}, True
    for sid, feat in feats.items():
        f = feat.loc[pop] if not feat.index.equals(pop) else feat
        sc, fit = scores(f, Hs, cache)
        ok &= fit["converged"]
        sc_all[sid] = sc
        for m in METHODS:
            sel[(sid, m)] = select(sc, Hs, m, pop, k)
    tot = Ys.loc[pop].sum()
    rows = [{"scenario": sid, "method": m, **parse(sid), "capture": Ys.loc[A].sum() / tot}
            for (sid, m), A in sel.items()]
    return pd.DataFrame(rows), ok, sel, sc_all


COMPS = [("S2", "include", "exclude"), ("S3", "none", "cap"), ("S4", "keep", "drop"),
         ("S1", "delete", "match"), ("S1", "signed", "match"), ("S1", "delete", "signed")]


def rule_effects(met):
    rows = []
    for m, mm in met.groupby("method"):
        key = mm.set_index(SWITCH_ORDER)["capture"]
        for sw, lo, hi in COMPS:
            j = SWITCH_ORDER.index(sw)
            dif = [key[tuple(hi if i == j else x for i, x in enumerate(idx))] - v
                   for idx, v in key.items() if idx[j] == lo]
            rows.append({"method": m, "rule": f"{sw} {lo}→{hi}", "mean_diff": np.mean(dif)})
    return pd.DataFrame(rows)


# ---------------- 1. 입력 파일 ----------------
main, ok_main, SEL, SC = run_population(FEATS, U, rc.K_TARGET, H, Y)
assert ok_main
m07 = pd.read_csv(OUT / "metrics.csv").query("population == 'U'")
chk = main.merge(m07[["scenario", "method", "capture"]], on=["scenario", "method"])
assert len(chk) == 120 and np.allclose(chk["capture_x"], chk["capture_y"]), "주 분석 포착률이 07과 다름"

train = SC[BASE]["past_sales"].reindex(U)
n_train_na = int(train.isna().sum())  # 기준 시나리오에 유효 구매일이 없는 고객(점수 없음) → 학습기간 매출 0
train = train.fillna(0.0)
assert (train >= 0).all() and (Y >= 0).all()
inp = AD / "input"
if AD.exists():
    shutil.rmtree(AD)
inp.mkdir(parents=True)
pd.DataFrame({"customer_id": U.astype(str), "train_revenue": train.round(2).map("{:.2f}".format).values,
              "next_revenue": Y.round(2).map("{:.2f}".format).values}).to_csv(inp / "customers.csv", index=False)
lst = [{"method": m, **{LABELS[s]: v for s, v in parse(sid).items()}, "customer_id": str(c)}
       for (sid, m), A in SEL.items() for c in A]
pd.DataFrame(lst).to_csv(inp / "lists.csv", index=False)

# ---------------- 2. 외부 코드: 합성 자료 점검 → 실제 실행 ----------------
st = subprocess.run([sys.executable, "-I", str(EXT), "--self-test"], capture_output=True, text=True, check=True)
selftest_msg = st.stdout.strip()
rr = subprocess.run([sys.executable, "-I", str(EXT), "--customers", str(inp / "customers.csv"),
                     "--lists", str(inp / "lists.csv"), "--out", str(AD / "run")],
                    capture_output=True, text=True, check=True)
pairs = pd.read_csv(AD / "run" / "pairs.csv", encoding="utf-8-sig")
budgets = pd.read_csv(AD / "run" / "budgets.csv", encoding="utf-8-sig")
ubudgets = pd.read_csv(AD / "run" / "unique_budgets.csv", encoding="utf-8-sig")
assert len(pairs) == 300

# 외부 코드의 포착률이 우리 값과 같은지(반올림 2자리 입력 → 차이 1e-6%p 수준)
inv = {v: k for k, v in LABELS.items()}
cap = main.set_index(["method", *SWITCH_ORDER])["capture"] * 100
ca = pairs.apply(lambda r: cap[(r.method, r.cancellation_a, r.non_product_a, r.cap_a, r.duplicates_a)], axis=1)
cap_diff = float((ca - pairs["capture_a_pct"]).abs().max())
assert cap_diff < 1e-4, cap_diff


# ---------------- 3. 0.5·1·2%p 기준과 무작위 기대 비율 ----------------
def credit(score, pct):
    n = len(score)
    slots = n * pct / 100
    order = score.sort_values(ascending=False)
    cut = order.iloc[math.ceil(slots) - 1]
    above = (score > cut).sum()
    tied = (score == cut).sum()
    return np.where(score > cut, 1.0, np.where(score == cut, (slots - above) / tied, 0.0))


thr_rows = []
for scope, sub in [("all", pairs)] + [(m, g) for m, g in pairs.groupby("method")]:
    for thr in [0.5, 1.0, 2.0]:
        ev = (sub["abs_delta_pp"] > thr).astype(int)
        for pct in [10, 20]:
            row = {"scope": scope, "threshold_pp": thr, "budget_pct": pct, "pairs": len(sub), "events": int(ev.sum())}
            for s in ["replacements", "gross_train_pp", "max_train_pp", "gross_next_pp"]:
                w = credit(sub[s].reset_index(drop=True), pct)
                row[f"recall_{s}"] = float((w * ev.values).sum() / ev.sum()) if ev.sum() else np.nan
            thr_rows.append(row)
thr = pd.DataFrame(thr_rows)
thr.to_csv(AD / "thresholds.csv", index=False)

# ---------------- 4. 상위 고객 한 명씩 제외 ----------------
rank = Y.sort_values(ascending=False)
eff_main = rule_effects(main).rename(columns={"mean_diff": "main"})
drop = eff_main.copy()
info = []
for j in range(1, N_TOP + 1):
    c = rank.index[j - 1]
    pop = U.drop([c])
    met, ok, _, _ = run_population({s: f.loc[pop] for s, f in FEATS.items()}, pop, math.ceil(0.1 * len(pop)), H, Y)
    assert ok
    drop = drop.merge(rule_effects(met).rename(columns={"mean_diff": f"rank{j}"}), on=["method", "rule"])
    in_lists = sum(c in A for A in SEL.values())
    info.append({"rank": j, "customer_id": int(c), "Y": float(Y[c]), "Y_share_pct": float(100 * Y[c] / Y.sum()),
                 "train_revenue": float(train[c]), "lists_containing_of_120": in_lists})
    print(f"rank {j} 완료", flush=True)
for col in drop.columns[2:]:
    drop[col] = drop[col] * 100
drop.to_csv(AD / "drop_top_individual.csv", index=False)
info = pd.DataFrame(info)
info.to_csv(AD / "drop_top_customers.csv", index=False)

# 41 결과와 맞는지(3·4위)
a41 = OUT / "reviewer_checks" / "a_drop_large_customers.csv"
chk41 = None
if a41.exists() and N_TOP >= 4:
    a = pd.read_csv(a41).merge(drop, on=["method", "rule"])
    chk41 = float(max((a["rank3_17450"] - a["rank3"]).abs().max(), (a["rank4_12415"] - a["rank4"]).abs().max()))
    assert chk41 < 1e-9, chk41
# 08 결과와 맞는지(1위)
r08 = pd.read_csv(OUT / "rule_effects.csv").query("analysis == 'drop_top1_eval'")[["method", "rule", "mean_diff"]]
chk08 = float((r08.merge(drop, on=["method", "rule"]).eval("mean_diff*100 - rank1")).abs().max())
assert chk08 < 1e-9, chk08


# ---------------- 5. 요약 ----------------
def md(df, fmt="{:.2f}"):
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        out.append("| " + " | ".join(fmt.format(v) if isinstance(v, (float, np.floating)) else str(v) for v in r) + " |")
    return out


P = pairs.copy()
moved = P[P["replacements"] > 0]
ev1 = P[P["abs_delta_pp"] > 1]
L = ["# 외부 점검 코드 실행 결과와 상위 고객 한 명씩 제외 (결과 산출 뒤 추가, 탐색적·기술 통계)", "",
     f"- 외부 코드 합성 자료 점검: {selftest_msg}",
     f"- 외부 코드 실행: {rr.stdout.strip()}",
     f"- 외부 코드 포착률 = 07 포착률(최대 차이 {cap_diff:.1e}%p), 1위 제외 = 08 drop_top1 (차이 {chk08:.1e}), "
     f"3·4위 제외 = 41 (a) (차이 {chk41:.1e})" if chk41 is not None else "",
     f"- train_revenue = 기준 시나리오 학습기간 순매출(하나로 고정, 유효 구매일 없는 {n_train_na}명은 0), 다음 기간 = 평가기간 Y. 쌍 300개는 서로 독립이 아님 → 검정 없음.", "",
     "## 1. 한 규칙만 다른 명단 쌍 300개", "",
     f"- 명단이 바뀐 쌍 {len(moved)}개 / 300, 교체 수 중앙 {moved['replacements'].median():.0f}명(최대 {P['replacements'].max()}명)",
     f"- |포착률 변화| > 1%p 쌍 {len(ev1)}개, > 0.5%p {int((P['abs_delta_pp'] > 0.5).sum())}개, > 2%p {int((P['abs_delta_pp'] > 2).sum())}개",
     f"- 같은 교체 조합(방향 무시) 수: {P.loc[P['transition_id'] > 0, 'transition_id'].nunique()}개", ""]
g = P.groupby(["method", "changed_rule"]).agg(pairs=("delta_pp", "size"), moved_pairs=("replacements", lambda s: int((s > 0).sum())),
                                              repl_med=("replacements", "median"), repl_max=("replacements", "max"),
                                              absd_max=("abs_delta_pp", "max"), gt1=("event_gt_1pp", "sum"),
                                              G_max=("gross_next_pp", "max")).reset_index()
L += ["### 방법 × 바뀐 규칙", ""] + md(g) + [""]
L += ["### |변화| > 1%p 쌍", ""]
cols = ["method", "changed_rule", "cancellation_a", "non_product_a", "cap_a", "duplicates_a", "cancellation_b", "non_product_b",
        "cap_b", "duplicates_b", "replacements", "delta_pp", "gross_next_pp", "max_share_of_g", "offset_fraction",
        "gross_train_pp", "max_train_pp"]
L += md(ev1[cols].sort_values("delta_pp")) + [""]
cor = P[["replacements", "abs_delta_pp"]].corr(method="spearman").iloc[0, 1]
L += [f"- 교체 수와 |포착률 변화|의 스피어만 상관(300쌍, 기술 통계): {cor:.2f}",
      f"- 교체 4명 이하인데 |변화| > 1%p인 쌍 {int(((P['replacements'] <= 4) & (P['abs_delta_pp'] > 1)).sum())}개, "
      f"교체 10명 이상인데 |변화| < 0.5%p인 쌍 {int(((P['replacements'] >= 10) & (P['abs_delta_pp'] < 0.5)).sum())}개", ""]
L += ["## 2. 학습기간 정보로 큰 변화 쌍을 미리 찾을 수 있나 (외부 코드 budgets.csv)", "",
      "점수: replacements = 교체 수, gross_train_pp = 교체 고객 학습기간 매출 합 비중, max_train_pp = 교체 고객 중 최대 학습기간 매출 비중. "
      "recall = 정렬 상위 10%·20% 안에 든 |변화| > 1%p 쌍의 비율(무작위 정렬 기대값 = 0.10·0.20).", ""]
L += md(budgets[["scope", "method", "budget_pct", "score", "pairs", "events_gt_1pp", "event_recall", "abs_delta_covered_fraction"]].fillna("")) + [""]
L += ["### 같은 교체 조합을 한 번만 센 경우 (unique_budgets.csv, 전체 범위만)", ""]
L += md(ubudgets.query("scope == 'all'")[["budget_pct", "score", "pairs", "events_gt_1pp", "event_recall", "abs_delta_covered_fraction"]]) + [""]
L += ["### 기준 0.5·1·2%p (전체 300쌍, recall_gross_next_pp = 사후 정보 G로 정렬한 상한 참고값)", ""]
L += md(thr.query("scope == 'all'").drop(columns="scope")) + [""]
L += [f"## 3. 평가기간 매출 상위 1~{N_TOP}위 고객을 한 명씩 제외 (점추정, %p)", "",
      "평가기간 Y로 고른 고객이므로 선정 시점에 쓸 수 있는 정책이 아니라 결과를 본 영향 진단임.", ""]
L += md(info, "{:.1f}") + [""]
key = drop[drop["main"].abs() > 1].copy()
L += ["### 주 분석에서 |효과| > 1%p인 4개 효과", ""]
kt = key.set_index(["method", "rule"]).T.reset_index().rename(columns={"index": "analysis"})
kt.columns = ["analysis"] + [f"{m} {r}" for m, r in key[["method", "rule"]].values]
L += md(kt) + [""]
cnt = pd.DataFrame({"analysis": drop.columns[2:], "n_within_1pp": [(drop[c].abs() < 1).sum() for c in drop.columns[2:]],
                    "max_abs": [drop[c].abs().max() for c in drop.columns[2:]]})
L += ["### 분석별 ±1%p 안 효과 수(30개 중, 점추정)", ""] + md(cnt) + [""]
dev = drop.copy()
for c in drop.columns[3:]:
    dev[c] = drop[c] - drop["main"]
mx = dev[drop.columns[3:]].abs().max()
L += [f"- 한 명 제외로 효과 하나가 가장 크게 움직인 폭: {mx.max():.2f}%p ({mx.idxmax()}), 2%p 넘게 움직인 제외: "
      f"{', '.join(mx.index[mx > 2]) or '없음'}"]
(AD / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print("완료")
