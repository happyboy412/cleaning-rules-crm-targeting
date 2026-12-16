"""38. RQ4 2단계 사람 채점 반영과 단계별 사람-LLM 일치도 (D33, 채점기준서_v1 10절).

  python code/38_rq4_stage2_human.py <사람채점 xlsx>   # 형식 검사 → score_sheet_human_s2.csv → agreement_human_by_stage.md
                                                      # → 추가판정_RQ4_사람표본.xlsx (두 LLM은 같고 사람만 다른 줄, 1·2단계)
  python code/38_rq4_stage2_human.py cells           # → 추가판정2_RQ4_사람표본_칸.xlsx (불일치 줄 안에서 두 LLM은 같고 사람만 다른 칸, 2026-12-15)

- 1단계 값은 locked/stage1의 사본을 쓴다(바꾸지 않음). 사람 값은 LLM 값과 비교하기 전에 locked/에 보관한다.
- 두 LLM이 같은 값을 냈지만 사람 값이 다른 줄의 수도 센다(10절 마지막 항목: 준형이 다시 판정).
"""
import csv, importlib.util, sys
from pathlib import Path
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
SC = ROOT / 'etc' / 'ai_experiment' / 'scoring'


def load(name, f):
    s = importlib.util.spec_from_file_location(name, ROOT / 'code' / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


s31, b36 = load('s31', '31_rq4_llm_scoring.py'), load('b36', '36_rq4_stage2_sheets.py')
F4, COLS = b36.F4, s31.COLS


def txt(v):
    return '' if v is None else str(int(v)) if isinstance(v, float) and v == int(v) else str(v).strip()


def convert(p):
    names = ['code', 'level', 'defect', '_ko', 'treatment', 'detail', 'finding', 'implementable', 'over_cleaning', 'self_identified', 'note', 'step', 'param']
    rows = [dict(zip(names, map(txt, r))) for r in load_workbook(p)['채점'].iter_rows(min_row=2, max_col=13, values_only=True) if r[0]]
    want = [(r['code'], r['level'], d) for r in b36.rd(SC / 'human_sample_codes_s2.csv') for d in s31.DEFECTS]
    assert [(r['code'], r['level'], r['defect']) for r in rows] == want, '번호나 순서가 다름'
    for r in rows:
        ok = (r['treatment'] in s31.TREAT[r['defect']] and r['finding'] in s31.FIND[r['level']] and r['over_cleaning'] in ('0', '1')
              and (r['implementable'] == '' if r['treatment'] == 'none' else r['implementable'] in ('yes', 'no')))
        assert ok, f'형식 오류: {r}'
    b36.wr(SC / 'score_sheet_human_s2.csv', [{c: r.get(c, '') for c in COLS} for r in rows], COLS)


def main():
    convert(sys.argv[1])
    A, B = s31.read_sheet(SC / 'score_sheet_A.csv'), s31.read_sheet(SC / 'score_sheet_B.csv')
    H = {1: s31.read_sheet(SC / 'score_sheet_human.csv'), 2: s31.read_sheet(SC / 'score_sheet_human_s2.csv')}
    L = ['# RQ4 사람-LLM 일치도, 단계별 (불일치 판정 전 값)', '', '사람 채점자는 1단계 채점과 불일치 판정을 마치고 기준 적용 의견을 받은 뒤 2단계를 채점했다(2단계 LLM 값은 가림). 그래서 단계를 나눠 적는다.', '',
         '| 단계 | 비교 | 열 | n | 일치율 | Cohen κ |', '|---|---|---|---|---|---|']
    for st, h in H.items():
        ks = sorted(h)
        for nm, S in (('사람 vs A', A), ('사람 vs B', B)):
            for f in F4:
                k, po = s31.kappa([h[x][f] for x in ks], [S[x][f] for x in ks]); L.append(f'| {st} | {nm} | {f} | {len(ks)} | {po:.3f} | {k:.3f} |')
        for f in F4:
            k, po = s31.kappa([A[x][f] for x in ks], [B[x][f] for x in ks]); L.append(f'| {st} | A vs B(같은 표본) | {f} | {len(ks)} | {po:.3f} | {k:.3f} |')
    L += ['', '두 LLM은 같고 사람만 다른 줄(10절: 사람이 다시 판정)', '', '| 단계 | 줄 | 네 열 모두 LLM 합의인 줄 |', '|---|---|---|']
    for st, h in H.items():
        agree = [x for x in h if all(A[x][f] == B[x][f] for f in F4)]
        L.append(f'| {st} | {sum(any(h[x][f] != A[x][f] for f in F4) for x in agree)} | {len(agree)} |')
    (SC / 'agreement_human_by_stage.md').write_text('\n'.join(L) + '\n', encoding='utf-8'); print('\n'.join(L))
    extra(A, B, H)


def extra(A, B, H):
    lv = {r['code']: r['level'] for r in b36.rd(SC / 'blind_level.csv')}
    head = ['번호', '수준', '결함', '결함 뜻', '단계', '내 채점 처리', 'AI 합의 처리', '내 채점 평가', 'AI 합의 평가', '내 채점 구현', 'AI 합의 구현',
            '내 채점 과잉', 'AI 합의 과잉', '내 기준값·메모', '최종 처리', '최종 평가', '최종 구현', '최종 과잉', '판정 메모']
    rows = []
    for st, h in H.items():
        for x in sorted(h, key=lambda x: (x[0], s31.DEFECTS.index(x[1]))):
            if any(A[x][f] != B[x][f] for f in F4) or all(h[x][f] == A[x][f] for f in F4):
                continue
            rows.append(([x[0], lv[x[0]], x[1], b36.KO[x[1]], st] + [S[x][f] for f in F4 for S in (h, A)]
                         + [f"{h[x]['detail']} / {h[x]['note']}".strip(' /')] + [h[x][f] if h[x][f] == A[x][f] else '' for f in F4] + [''],
                         {'O': s31.TREAT[x[1]], 'P': s31.FIND[lv[x[0]]], 'Q': ['yes', 'no'], 'R': ['0', '1']}))
    wb = b36.book('판정', head, rows, [7, 5, 13, 26, 6, 12, 12, 12, 12, 8, 8, 8, 8, 45, 13, 13, 9, 9, 30], yellow_from='O')
    b36.add_text(wb, sorted({r[0][0] for r in rows}), lv); wb.save(SC / '추가판정_RQ4_사람표본.xlsx')
    print('추가 판정', len(rows), '줄, 빈칸', sum(v == '' for r in rows for v in r[0][14:18]))

def cells():
    """불일치 줄(두 LLM이 어느 열에서든 다름) 안에서도, 두 LLM이 같은 열인데 사람만 다른 칸은 10절 마지막 항목 대상이다.
    extra()는 줄 단위로 걸러 이 칸을 빠뜨렸으므로(2026-12-15 판정 중 준형이 B781로 발견) 칸 단위로 따로 판정받는다."""
    A, B = s31.read_sheet(SC / 'score_sheet_A.csv'), s31.read_sheet(SC / 'score_sheet_B.csv')
    H = {1: s31.read_sheet(SC / 'score_sheet_human.csv'), 2: s31.read_sheet(SC / 'score_sheet_human_s2.csv')}
    lv = {r['code']: r['level'] for r in b36.rd(SC / 'blind_level.csv')}
    KO_F = {'treatment': '처리', 'finding': '평가', 'implementable': '구현가능', 'over_cleaning': '과잉정제'}
    head = ['번호', '수준', '결함', '결함 뜻', '단계', '판정할 항목', '내 채점 값', 'AI 합의 값(두 AI 같음)', '이 줄 내 채점(처리/평가/구현/과잉)',
            '내 기준값·메모', '최종 값', '판정 메모']
    rows = []
    for st, h in H.items():
        for x in sorted(h, key=lambda x: (x[0], s31.DEFECTS.index(x[1]))):
            if all(A[x][f] == B[x][f] for f in F4):
                continue
            for f in F4:
                if A[x][f] == B[x][f] and h[x][f] != A[x][f]:
                    opts = {'treatment': s31.TREAT[x[1]], 'finding': s31.FIND[lv[x[0]]], 'implementable': ['yes', 'no'], 'over_cleaning': ['0', '1']}[f]
                    rows.append(([x[0], lv[x[0]], x[1], b36.KO[x[1]], st, KO_F[f], h[x][f], A[x][f], ' / '.join(h[x][g] or '-' for g in F4),
                                  f"{h[x]['detail']} / {h[x]['note']}".strip(' /'), '', ''], {'K': opts}))
    wb = b36.book('판정', head, rows, [7, 5, 13, 26, 6, 11, 11, 14, 28, 45, 13, 30], yellow_from='K')
    b36.add_text(wb, sorted({r[0][0] for r in rows}), lv); wb.save(SC / '추가판정2_RQ4_사람표본_칸.xlsx')
    print('칸 단위 추가 판정', len(rows), '칸', {st: sum(r[0][4] == st for r in rows) for st in H})


if __name__ == '__main__':
    cells() if sys.argv[1:] == ['cells'] else main()
