"""39. RQ4 300회 최종 집계: 판정 엑셀 두 개 → 최종 채점표 → 지표·민감도·단계 비교·원고 값 (D33).

  python code/39_rq4_final.py <불일치판정_2단계.xlsx> <추가판정.xlsx> <추가판정2_칸.xlsx>           # 실제 실행
  python code/39_rq4_final.py --check <불일치판정_2단계.xlsx> [추가판정.xlsx] [추가판정2_칸.xlsx]    # 형식 검사만(아무것도 쓰지 않음)
  python code/39_rq4_final.py --selftest   # 빈칸을 A·B 값으로 무작위로 채운 가짜 판정으로 임시 폴더에서 끝까지 실행(결과는 버림)

최종값: 1단계 = locked/stage1/score_sheet.csv, 2단계 = LLM 합의 값 + 불일치 판정. 그 위에 추가 판정(사람 표본에서 두 LLM은 같고
사람만 다른 줄, 채점기준서 10절)과 칸 단위 추가 판정(불일치 줄 안에서 두 LLM은 같고 사람만 다른 칸, 2026-12-15)을 덮는다. 지표 계산은 code/20·30을 그대로 부른다(정의를 바꾸지 않음).
출력(output/rq4): 300회 값 = 기존 파일 이름 그대로, 1단계 150회의 예전 값 = stage1_10reps/, 단계별 = by_stage/, final_compare.md
"""
import csv, importlib.util, random, shutil, sys, tempfile
from pathlib import Path
import pandas as pd
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
SC = ROOT / 'etc' / 'ai_experiment' / 'scoring'
O = ROOT / 'output' / 'rq4'
S1 = SC / 'locked' / 'stage1'


def load(f):
    s = importlib.util.spec_from_file_location('m' + f[:3].strip('_'), ROOT / 'code' / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


s31, b36, h38 = load('31_rq4_llm_scoring.py'), load('36_rq4_stage2_sheets.py'), load('38_rq4_stage2_human.py')
F4, DEF, txt = b36.F4, s31.DEFECTS, h38.txt
KEY = lambda x: (x[0], DEF.index(x[1]))


def read_judged(p, ref):
    """판정 엑셀을 처음 만든 엑셀(ref)과 비교해 검사. (값, 오류 목록, 바뀐 미리 채운 칸, 빈 줄 수)"""
    rd = lambda q: {(txt(r[0]), txt(r[2])): [txt(v) for v in r] for r in load_workbook(q)['판정'].iter_rows(min_row=2, max_col=19, values_only=True) if r[0]}
    J, R = rd(p), rd(ref)
    if set(J) != set(R):
        sys.exit(f'줄이 다름: 빠짐 {sorted(set(R) - set(J))[:5]}, 더 있음 {sorted(set(J) - set(R))[:5]}')
    out, err, changed, blank = {}, [], [], 0
    for k, r in J.items():
        v = dict(zip(F4, r[14:18])); lv = R[k][1]; e = []
        miss = [f for f in F4 if v[f] == '' and not (f == 'implementable' and v['treatment'] == 'none')]
        if miss:
            blank += 1; e.append('빈칸 ' + ','.join(miss))
        if v['treatment'] and v['treatment'] not in s31.TREAT[k[1]]: e.append('처리 목록 밖 ' + v['treatment'])
        if v['finding'] and v['finding'] not in s31.FIND[lv]: e.append(f"평가가 {lv} 목록 밖 {v['finding']}")
        if v['implementable'] not in ('', 'yes', 'no') or v['over_cleaning'] not in ('', '0', '1'): e.append('구현·과잉 값')
        if v['treatment'] == 'none' and v['implementable']: e.append('none인데 구현가능 있음')
        if v['treatment'] and v['finding'] and (v['treatment'] == 'none') != (v['finding'] in ('없음', '미발견')) and v['finding'] != '관찰불가' \
                and not (lv == 'L1' and v['treatment'] == 'none' and v['finding'] == '개념만'):  # L1 '언급만 하고 처리 없음' = none + 개념만(기준서 3·6절)
            e.append(f"처리 {v['treatment']}와 평가 {v['finding']}가 안 맞음")
        if lv == 'L2' and k[1] in ('adjust_invoice', 'duplicate') and v['finding'] not in ('', '관찰불가'): e.append('L2는 관찰불가')
        changed += [(k, f, R[k][14 + i], v[f]) for i, f in enumerate(F4) if R[k][14 + i] != '' and R[k][14 + i] != v[f]]
        err += [(k[0], lv, k[1], x) for x in e]
        out[k] = v
    return out, err, changed, blank


KO_F = {'처리': 'treatment', '평가': 'finding', '구현가능': 'implementable', '과잉정제': 'over_cleaning'}


def read_cells(p, ref):
    """칸 단위 추가 판정(code/38 cells). (값 {(번호, 결함): {열: 값}}, 오류, 바뀐 칸, 빈칸 수)"""
    rd = lambda q: {(txt(r[0]), txt(r[2]), txt(r[5])): [txt(v) for v in r] for r in load_workbook(q)['판정'].iter_rows(min_row=2, max_col=12, values_only=True) if r[0]}
    J, R = rd(p), rd(ref)
    if set(J) != set(R):
        sys.exit(f'칸이 다름: 빠짐 {sorted(set(R) - set(J))[:5]}, 더 있음 {sorted(set(J) - set(R))[:5]}')
    out, err, blank = {}, [], 0
    for k, r in J.items():
        f, v, lv = KO_F[k[2]], r[10], R[k][1]
        ok = {'treatment': s31.TREAT[k[1]], 'finding': s31.FIND[lv], 'implementable': ['yes', 'no'], 'over_cleaning': ['0', '1']}[f]
        if v == '':
            blank += 1; err.append((k[0], lv, k[1], k[2] + ' 빈칸'))
        elif v not in ok:
            err.append((k[0], lv, k[1], f'{k[2]} 목록 밖 {v}'))
        out.setdefault(k[:2], {})[f] = v
    changed = [(k, c, R[k][i], J[k][i]) for k in J for i, c in enumerate(['번호', '수준', '결함', '뜻', '단계', '항목', '내 값', 'AI 값']) if R[k][i] != J[k][i]]
    return out, err, changed, blank


def row_errors(sheet, keys, lv):
    e = []
    for k in keys:
        v = sheet[k]
        if v['treatment'] == 'none' and v['implementable']: e.append((k, 'none인데 구현가능 있음'))
        if v['treatment'] != 'none' and v['implementable'] == '': e.append((k, '구현가능 빈칸'))
        if (v['treatment'] == 'none') != (v['finding'] in ('없음', '미발견')) and v['finding'] != '관찰불가' \
                and not (lv.get(k[0]) == 'L1' and v['treatment'] == 'none' and v['finding'] == '개념만'):
            e.append((k, f"처리 {v['treatment']}와 평가 {v['finding']}가 안 맞음"))
    return e


def build(judged, extra, cells=None):
    A, B = s31.read_sheet(SC / 'score_sheet_A.csv'), s31.read_sheet(SC / 'score_sheet_B.csv')
    old = s31.read_sheet(S1 / 'score_sheet.csv'); dis = {(r['code'], r['defect']) for r in b36.rd(SC / 'disagreements_s2.csv')}
    assert set(judged) == dis and not (set(judged) & set(old)) and len(old) == 1050
    base = {k: dict(v) for k, v in old.items()}
    for k in A:
        if k not in old:
            r = dict(A[k])
            if k in judged:
                r.update(judged[k])
                if r['detail'] == '' and B[k]['detail']:
                    r['detail'], r['param'] = B[k]['detail'], B[k]['param']
            base[k] = r
    final = {k: dict(v) for k, v in base.items()}
    for k, v in extra.items():
        final[k].update(v)
    for k, v in (cells or {}).items():
        assert k not in extra, k
        final[k].update(v)
    assert len(final) == 2100
    return base, final


def items(sheet, p):
    """code/20·30 입력(rule_items)으로 바꿈"""
    key = {r['code']: r['run_id'] for r in b36.rd(SC / 'blind_key.csv')}; rows = []
    for k in sorted(sheet, key=KEY):
        rid = key[k[0]]; lv, rest = rid.split('_', 1); mk, rep = rest.rsplit('_r', 1)
        rows.append(dict(run_id=rid, model_key=mk, level=lv, rep=int(rep), **{c: sheet[k].get(c, '') for c in s31.COLS[1:]}))
    p.parent.mkdir(parents=True, exist_ok=True); b36.wr(p, rows, list(rows[0])); return rows


def metrics(sheet, d, m20, m30, pick=None, src=None):
    src = src or d / 'rule_items.csv'
    items({k: v for k, v in sheet.items() if pick is None or pick(k)}, src)
    c, e = m20.main(src, d); r, s = m30.main(src, d); return c, r, s, e


def remember(m30):
    """같은 규칙(순서·처리·기준값)이면 포착률 계산 결과를 다시 쓴다. 계산 방법은 code/30 그대로이고 속도만 빨라진다."""
    ev, rows, run, ids, done = m30.Evaluator(), m30.train_rows(), m30.run_pipeline, {}, {}
    memo, calc = {}, ev.evaluate

    def pipe(r, use, extra_step0=False):
        k = repr(sorted(((x[0], x[1], x[2], sorted(x[3].items())) for x in use if x[2] not in m30.NO_CHANGE), key=lambda x: (x[0], DEF.index(x[1]))))
        if k not in memo:
            memo[k] = run(r, use, extra_step0); ids[id(memo[k][0])] = k
        return memo[k]

    def evaluate(cd):
        k = ids[id(cd)]
        if k not in done:
            done[k] = calc(cd)
        return dict(done[k])
    ev.evaluate = evaluate
    m30.Evaluator, m30.train_rows, m30.run_pipeline = (lambda: ev), (lambda: rows), pipe


def line(tag, s):
    return [f'| {tag} | {r.level} | {r.n_runs} | {r.jaccard_mean:.3f} | {r.over_cleaning_rate:.2f} [{r.over_cleaning_lo:.2f}, {r.over_cleaning_hi:.2f}] | '
            f'{r.implementable_share_mean:.2f} | {r.delta_past_sales_median_pp:.2f} | {r.delta_rfm_median_pp:.2f} | {r.delta_bgnbd_median_pp:.2f} | {r.beyond_1pp_past_sales:.2f} |'
            for r in s.itertuples()]


def analyse(base, final, out, sc):
    m20, m30, m34 = load('20_rq4_consistency.py'), load('30_rq4_capture_link.py'), load('34_rq4_manuscript_values.py')
    remember(m30)
    rep = {r['code']: int(r['run_id'][-2:]) for r in b36.rd(SC / 'blind_key.csv')}
    st1, st2 = (lambda k: rep[k[0]] <= 10), (lambda k: rep[k[0]] > 10)
    A, B = s31.read_sheet(SC / 'score_sheet_A.csv'), s31.read_sheet(SC / 'score_sheet_B.csv')
    old = s31.read_sheet(S1 / 'score_sheet.csv')
    T = ['| 채점표 | 수준 | 실행 | Jaccard 평균 | 과잉 정제 비율 [95%] | 구현 가능 | 과거 매출 차이 중앙값(%p) | RFM | BG/NBD | ±1%p 밖(과거 매출) |', '|---|---|---|---|---|---|---|---|---|---|']
    L = ['# RQ4 300회 최종값과 비교 (D33)', '', '모델 순위는 매기지 않는다(D26). 지표 정의는 code/20·30 그대로다.', '', '## 최종값과 단계 비교', ''] + T
    _, R, s, e = metrics(final, out, m20, m30, src=sc / 'rule_items.csv'); L += line('최종(20회)', s)
    (out / 'escalation_decision.md').rename(out / 'stage2_cell_stability.md')  # 20회 뒤에는 확대 판정이 아니라 남은 불안정 조건 기록(추가 확대 없음)
    p = out / 'stage2_cell_stability.md'
    p.write_text('\n'.join(x for x in p.read_text(encoding='utf-8').replace('# RQ4 20회 확대 판정', '# RQ4 20회 뒤 조건별 안정성 (추가 확대 없음, D33)').splitlines() if '판정:' not in x) + '\n', encoding='utf-8')
    for tag, sh, pk in [('1단계(1~10회)', final, st1), ('2단계(11~20회)', final, st2), ('1단계, 추가 판정 전', old, None)]:
        L += line(tag, metrics(sh, out / 'by_stage' / {'1단계(1~10회)': 's1', '2단계(11~20회)': 's2'}.get(tag, 's1_before_extra'), m20, m30, pk)[2])
    L += ['', '## 채점 기준별 민감도 (300회)', ''] + T
    for tag, sh in [('A', A), ('B', B), ('추가 판정 전', base)]:
        L += line(tag, metrics(sh, out / 'by_sheet_300' / {'추가 판정 전': 'before_extra'}.get(tag, tag), m20, m30)[2])
    big = R[R.delta_past_sales.abs() > .01]
    L += ['', f'과거 매출 포착률이 1%p 넘게 달라진 실행 {len(big)} / {len(R)}:', ''] + [f'- {r.level}, {r.delta_past_sales * 100:+.2f}%p, 적용 규칙 {r.applied}' for r in big.itertuples()]
    chg = [k for k in final if any(final[k][f] != base[k][f] for f in F4)]
    L += ['', f'추가 판정으로 바뀐 줄 {len(chg)} (1단계 {sum(map(st1, chg))}, 2단계 {sum(map(st2, chg))})']
    (out / 'final_compare.md').write_text('\n'.join(L) + '\n', encoding='utf-8')
    m34.O = out; m34.main()
    print('\n'.join(L)); return s


def agreement(final):
    H = {1: s31.read_sheet(SC / 'score_sheet_human.csv'), 2: s31.read_sheet(SC / 'score_sheet_human_s2.csv')}
    L = ['', '사람(판정 전) vs 최종값', '', '| 단계 | 열 | n | 일치율 | Cohen κ |', '|---|---|---|---|---|']
    for st, h in H.items():
        for f in F4:
            ks = sorted(h); k, po = s31.kappa([h[x][f] for x in ks], [final[x][f] for x in ks]); L.append(f'| {st} | {f} | {len(ks)} | {po:.3f} | {k:.3f} |')
    return L


def fake(ref, p, rng):
    wb = load_workbook(ref); ws = wb['판정']
    for r in range(2, ws.max_row + 1):
        if not ws.cell(r, 1).value:
            continue
        if ref.name.startswith('추가판정2'):
            ws.cell(r, 11).value = txt(ws.cell(r, rng.choice([7, 8])).value); continue
        o = 5 if ref.name.startswith('불일치') else 6; s = rng.choice([0, 1])
        for i in range(4):
            if txt(ws.cell(r, 15 + i).value) == '':
                v = txt(ws.cell(r, o + 2 * i + s).value); ws.cell(r, 15 + i).value = v
        if ws.cell(r, 15).value not in s31.TREAT[ws.cell(r, 3).value]:
            ws.cell(r, 15).value = 'other'
    wb.save(p)


def main():
    a = sys.argv[1:]; refs = [SC / '불일치판정_RQ4_2단계.xlsx', SC / '추가판정_RQ4_사람표본.xlsx', SC / '추가판정2_RQ4_사람표본_칸.xlsx']
    test, check = a[:1] == ['--selftest'], a[:1] == ['--check']
    if test:
        td = Path(tempfile.mkdtemp()); files = [td / r.name for r in refs]; rng = random.Random(1)
        [fake(r, p, rng) for r, p in zip(refs, files)]
    else:
        files = [Path(x) for x in a[check:]]
    J = []
    for p, r in zip(files, refs):
        v, err, chg, blank = (read_cells if r.name.startswith('추가판정2') else read_judged)(p, r); J.append(v)
        print(f'{r.name}: {len(v)}줄, 덜 채운 줄 {blank}, 문제 {len(err)}, 미리 채운 칸이 바뀐 곳 {len(chg)}')
        for x in err[:60] + [('바뀜',) + c for c in chg[:20]]: print('  ', *x)
        if err and not (check or test): sys.exit('문제를 먼저 고칠 것')
    if check: return
    assert len(J) == 3, '판정 엑셀 세 개가 필요함'
    base, final = build(*J)
    lv = {r['code']: r['level'] for r in b36.rd(SC / 'blind_level.csv')}
    bad = row_errors(final, set(J[1]) | set(J[2]), lv)
    for x in bad: print('  추가 판정 뒤 줄 확인:', *x)
    if bad and not test: sys.exit('추가 판정 뒤 한 줄 안의 값이 서로 안 맞음: 먼저 고칠 것')
    if test:
        analyse(base, final, td / 'out', td / 'sc'); print('\n'.join(agreement(final))); print('selftest ok', td); return
    for p, r in zip(files, refs):
        q = SC / 'locked' / f'{r.stem}_확정.xlsx'
        if q.exists(): sys.exit(f'이미 확정본이 있음: {q}')
        shutil.copy2(p, q)
    keep = O / 'stage1_10reps'
    if not keep.exists():
        keep.mkdir(); [shutil.copy2(p, keep / p.name) for p in O.iterdir() if p.is_file()]
    b36.wr(SC / 'score_sheet.csv', [final[k] for k in sorted(final, key=KEY)], s31.COLS)
    analyse(base, final, O, SC)
    q = SC / 'agreement_human_by_stage.md'; q.write_text(q.read_text(encoding='utf-8').split('\n사람(판정 전) vs 최종값')[0].rstrip() + '\n' + '\n'.join(agreement(final)) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
