"""외부 심사 5차 R5-5: 사람 간 일치도의 조건부 보고 (D52, 정의 etc/review5_definitions.md, 적용 전 커밋 c4afac6)

비교: 두 번째 채점자(etc/ai_experiment/scoring/rater2/score_sheet_rater2.csv, code/40 kappa가 만듦)
      vs 준형의 불일치 판정 전 사람 채점(locked/stage1/score_sheet_human.csv + score_sheet_human_s2.csv). 같은 60응답 × 7결함 = 420항목.
  (1) 처리 제안 유무(treatment == 'none' 또는 공란 = 제안 없음) 2×2·κ·원시 일치율
  (2) 두 사람 모두 제안이 있다고 본 항목만으로 구현 가능성 κ·원시 일치율·n
  (3) 과잉 정제: 항목 2×2, 응답 수준(하나라도 1) 2×2, 응답 수준 대량 주문 행 삭제(large_qty == drop) 2×2.
      각각 κ, 양성 일치 2a/(2a+b+c), 음성 일치 2d/(2d+b+c)
  (4) 응답 60개 단위 재표집(7항목 묶음 유지) 2,000회, 시드 20261222 → 95% 백분위 구간, κ 미정의 반복 비율

  python code/57_review5_rater_agreement.py           # 점검만: 입력 형식·행 수 확인, 수치는 출력하지 않음
  python code/57_review5_rater_agreement.py --final   # 최종 시트가 들어온 뒤: output/reviewer_checks/review5/rater_agreement.(csv|md)
두 번째 채점자 값은 신뢰도 보고에만 쓰고 최종 판정 채점표는 바꾸지 않는다(code/40과 같음).
"""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SC = ROOT / "etc" / "ai_experiment" / "scoring"
OUT = ROOT / "output" / "reviewer_checks" / "review5"
DEFECTS = ['missing_id', 'nonpos_price', 'adjust_invoice', 'cancel', 'non_product', 'large_qty', 'duplicate']
B, SEED = 2000, 20261222


def load():
    h = pd.concat([pd.read_csv(SC / "locked" / "stage1" / "score_sheet_human.csv", dtype=str),
                   pd.read_csv(SC / "score_sheet_human_s2.csv", dtype=str)])
    r = pd.read_csv(os.environ.get("RATER2_SHEET", SC / "rater2" / "score_sheet_rater2.csv"), dtype=str)
    for d in (h, r):
        d["treatment"] = d["treatment"].fillna("").str.strip()
        d["implementable"] = d["implementable"].fillna("").str.strip()
        d["over_cleaning"] = pd.to_numeric(d["over_cleaning"], errors="coerce").fillna(0).astype(int)
    m = r.merge(h, on=["code", "defect"], suffixes=("_2", "_1"), validate="one_to_one")
    assert len(m) == 420 and m.code.nunique() == 60 and set(m.defect) == set(DEFECTS), (len(m), m.code.nunique())
    m["prop_1"] = ~m.treatment_1.isin(["", "none"])
    m["prop_2"] = ~m.treatment_2.isin(["", "none"])
    m["bulk_1"] = (m.defect == "large_qty") & (m.treatment_1 == "drop")
    m["bulk_2"] = (m.defect == "large_qty") & (m.treatment_2 == "drop")
    return m


def kappa(a, b):
    a, b = np.asarray(a), np.asarray(b)
    cats = np.union1d(a, b)
    po = (a == b).mean()
    pe = sum((a == c).mean() * (b == c).mean() for c in cats)
    return np.nan if pe >= 1 else (po - pe) / (1 - pe)


def binstats(a, b):
    a, b = np.asarray(a, bool), np.asarray(b, bool)
    A, Bc, C, Dd = int((a & b).sum()), int((a & ~b).sum()), int((~a & b).sum()), int((~a & ~b).sum())
    return dict(n=len(a), both_yes=A, only_1=Bc, only_2=C, both_no=Dd, agree=(A + Dd) / len(a), kappa=kappa(a, b),
                pos_agree=2 * A / (2 * A + Bc + C) if (2 * A + Bc + C) else np.nan,
                neg_agree=2 * Dd / (2 * Dd + Bc + C) if (2 * Dd + Bc + C) else np.nan)


def measures(m):
    out = {}
    out["proposal_any_420"] = binstats(m.prop_1, m.prop_2)
    both = m[m.prop_1 & m.prop_2]
    out["implementable_if_both_proposed"] = dict(n=len(both), agree=(both.implementable_1 == both.implementable_2).mean() if len(both) else np.nan,
                                                 kappa=kappa(both.implementable_1, both.implementable_2) if len(both) else np.nan)
    out["over_cleaning_item"] = binstats(m.over_cleaning_1 == 1, m.over_cleaning_2 == 1)
    g = m.groupby("code")
    out["over_cleaning_response"] = binstats(g.over_cleaning_1.max() == 1, g.over_cleaning_2.max() == 1)
    out["bulk_deletion_response"] = binstats(g.bulk_1.any(), g.bulk_2.any())
    return out


def main(final):
    m = load()
    if not final:
        print(f"입력 확인: {len(m)}항목, 응답 {m.code.nunique()}개. 수치는 --final에서만 출력(최종 시트 대기).")
        measures(m)  # 계산 경로가 돌아가는지만 확인
        return
    est = measures(m)
    rng = np.random.default_rng(SEED)
    codes = m.code.unique()
    grp = {c: g for c, g in m.groupby("code")}
    boot = {k_: {s: [] for s in ("kappa", "pos_agree", "agree")} for k_ in est}
    for _ in range(B):
        pick = rng.choice(codes, len(codes), replace=True)
        mb = pd.concat([grp[c].assign(code=f"{c}_{i}") for i, c in enumerate(pick)])
        for k_, v in measures(mb).items():
            for s in boot[k_]:
                if s in v:
                    boot[k_][s].append(v[s])
    rows = []
    for k_, v in est.items():
        rec = {"measure": k_, **v}
        for s, arr in boot[k_].items():
            arr = np.asarray(arr, float)
            if len(arr):
                ok = arr[np.isfinite(arr)]
                rec[f"{s}_ci95"] = f"[{np.quantile(ok, .025):.3f}, {np.quantile(ok, .975):.3f}]" if len(ok) else "N/A"
                rec[f"{s}_undefined_share"] = 1 - len(ok) / len(arr)
        rows.append(rec)
    R = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    R.to_csv(OUT / "rater_agreement.csv", index=False)
    md = ["# RQ4 사람 간 일치도 조건부 보고 (R5-5)", "", "두 번째 채점자 vs 준형 판정 전 값. 응답 60개 단위 재표집 2,000회(7항목 묶음 유지).", "",
          "| " + " | ".join(R.columns) + " |", "|" + "---|" * R.shape[1]]
    md += ["| " + " | ".join(f"{x:.3f}" if isinstance(x, float) else str(x) for x in r) + " |" for r in R.itertuples(index=False)]
    (OUT / "rater_agreement.md").write_text("\n".join(md), encoding="utf-8")
    print(R.to_string())


if __name__ == "__main__":
    main("--final" in sys.argv)
