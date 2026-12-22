"""6차 외부 점검 대응: 큰 변화(|ΔC| > 1%p) 전 쌍의 핵심 고객 순위 경로 (결과 산출 뒤 추가한 탐색적·기술 분석, D56)
정의: etc/review6_rank_paths_definitions.md (계산 전 커밋 22257f8).
네 단계는 code/52 R4-4와 같다: ① A 그대로, ② 핵심 고객 특징만 B(나머지·모수·분위 경계 A), ③ 모든 특징 B·모수/경계 A, ④ B 재적합.
실행: python code/58_all_rank_paths.py   (먼저 42·45·52 실행)
결과: output/reviewer_checks/review6/
"""
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import review3_common as r3  # noqa: E402

R6 = r3.RC / "review6"
R6.mkdir(parents=True, exist_ok=True)
LAB = {2: "own", 3: "others_fixed", 4: "refit"}


def rfm_fixed(fa, feat, H):
    """A의 (값, 해시) 정렬 경계로 feat를 분위화 (code/52와 같음)."""
    a0 = fa[fa["act"]]
    a1 = feat[feat["act"]]
    out = pd.Series(0, index=a1.index)
    for col, sign in (("recency_days", -1), ("F", 1), ("M", 1)):
        ref = pd.DataFrame({"v": sign * a0[col].astype(float), "h": H.reindex(a0.index)}).sort_values(["v", "h"])
        keys = list(zip(ref.v, ref.h))
        nref = len(keys)
        cuts = [keys[math.ceil(q * nref / 5)] for q in range(1, 5)]
        v1 = list(zip(sign * a1[col].astype(float), H.reindex(a1.index)))
        qv = np.array([1 + sum(x >= c_ for c_ in cuts) for x in v1])
        if col == "M":
            qv[a1["M"].values < 0] = 1
        out += qv
    sc = pd.DataFrame(index=feat.index)
    sc["rfm"] = out.reindex(feat.index).astype(float)
    sc["active"] = feat["act"]
    return sc


def path(D, SC, FITS, ka, kb, m, cid):
    U, H, k = D["U"], D["H"], D["k"]
    fa, fb = D["feats"][ka], D["feats"][kb]
    own = fa.copy()
    own.loc[cid] = fb.loc[cid]
    r1 = int(r3.order(SC[ka], H, m, U)[cid])
    r4 = int(r3.order(SC[kb], H, m, U)[cid])
    if m.startswith("bgnbd"):
        pa = FITS[ka]["params"]
        r2 = int(r3.order(r3.scores_fixed(own, H, pa, D["t_weeks"]), H, m, U)[cid])
        r3_ = int(r3.order(r3.scores_fixed(fb, H, pa, D["t_weeks"]), H, m, U)[cid])
    elif m == "rfm":
        r2 = int(r3.order(rfm_fixed(fa, own, H), H, m, U)[cid])
        r3_ = int(r3.order(rfm_fixed(fa, fb, H), H, m, U)[cid])
    else:  # 모수 없는 방법: ③ = ④
        tmp = SC[ka].copy()
        tmp.loc[cid] = SC[kb].loc[cid]
        r2 = int(r3.order(tmp, H, m, U)[cid])
        r3_ = r4
    ranks = [r1, r2, r3_, r4]
    sel = [r <= k for r in ranks]
    first = next((i + 1 for i in range(1, 4) if sel[i] != sel[0]), None)
    recross = first is not None and first < 4 and any(s == sel[0] for s in sel[first:3]) and sel[3] != sel[0]
    return dict(r1=r1, r2_own=r2, r3_all_fixed=r3_, r4_refit=r4, k=k, sel1=sel[0], sel2=sel[1], sel3=sel[2], sel4=sel[3],
                first_cross=LAB.get(first, "none"), recross=bool(recross), refit_rank_move=r4 - r3_,
                refit_changes_selection=sel[3] != sel[2])


# 주의: targeting.REF 전역 기준일 → 두 자료를 한 번만 읽음
DATA = (r3.load_main(), r3.load_olist())
rows = []
for D in DATA:
    nm = D["name"]
    d = r3.RC / ("audit" if nm == "main" else "audit_olist")
    p, c, lst = r3.read_unit(d)
    SC, FITS = r3.all_scores(D)
    y = c.set_index("customer_id")["next_revenue"].astype(float)
    y.index = y.index.astype(int)
    sets = {kk: set(g["customer_id"].astype(int)) for kk, g in lst.groupby(["method", *r3.RULES])}
    ev = p[p.event_gt_1pp == 1]
    for r in ev.itertuples():
        ka = tuple(getattr(r, f"{x}_a") for x in r3.RULES)
        kb = tuple(getattr(r, f"{x}_b") for x in r3.RULES)
        la, lb = sets[(r.method, *ka)], sets[(r.method, *kb)]
        sw = sorted((la - lb) | (lb - la))
        cid = max(sw, key=lambda i: (y.get(i, 0.0), -i))
        for direction, (x, z) in (("a_to_b", (ka, kb)), ("b_to_a", (kb, ka))):
            rec = dict(unit=nm, method=r.method, rule=r.changed_rule, a="/".join(x), b="/".join(z), direction=direction,
                       transition_id=r.transition_id, delta_pp=r.delta_pp if direction == "a_to_b" else -r.delta_pp,
                       key_customer=cid, key_side=("entrant" if cid in (lb if direction == "a_to_b" else la) else "leaver"))
            rec.update(path(D, SC, FITS, x, z, r.method, cid))
            rows.append(rec)
    # 점검: 대표 쌍 재현
    rp = pd.read_csv(r3.RC / "review4" / "rank_paths.csv")
    for q in rp[rp.unit == nm].itertuples():
        ka, kb = tuple(q.a.split("/")), tuple(q.b.split("/"))
        got = path(D, SC, FITS, ka, kb, q.method, int(q.customer))
        exp = [q.r1_A, q.r2_own_fixed, q.r3_all_fixed, q.r4_B_refit]
        if [got["r1"], got["r2_own"], got["r3_all_fixed"], got["r4_refit"]] != exp:
            raise SystemExit(f"대표 쌍 재현 실패: {q.customer} {q.method} {got} vs {exp}")
    print(nm, "완료", flush=True)

P = pd.DataFrame(rows)
P.to_csv(R6 / "all_rank_paths.csv", index=False)
S = (P.groupby(["unit", "direction", "method", "rule", "first_cross"])
     .agg(pairs=("key_customer", "size"), transitions=("transition_id", "nunique"),
          customers=("key_customer", lambda s: ";".join(map(str, sorted(set(s))))),
          recross=("recross", "sum"), refit_changes_selection=("refit_changes_selection", "sum"),
          refit_move_min=("refit_rank_move", "min"), refit_move_max=("refit_rank_move", "max"))
     .reset_index())
S.to_csv(R6 / "path_summary.csv", index=False)
L = ["# 큰 변화 전 쌍의 순위 경로 (결과 산출 뒤 추가, 탐색적·기술)", "",
     "- 정의: etc/review6_rank_paths_definitions.md (계산 전 커밋 22257f8). 대표 쌍 4개 재현 확인.", "",
     *r3.md(S), ""]
(R6 / "report_58.md").write_text("\n".join(L), encoding="utf-8")
print(S.to_string())
