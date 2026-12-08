"""31b. RQ4 불일치 판정용 엑셀 만들기와 판정 결과 반영 (D29, 채점기준서_v1.md 10절).

  python code/31b_rq4_adjudication_sheet.py make    # disagreements.csv → scoring/불일치판정_RQ4.xlsx
  python code/31b_rq4_adjudication_sheet.py apply   # 판정한 엑셀 + 일치 줄 → scoring/score_sheet.csv(최종값, code/21 unblind 입력)
  python code/31b_rq4_adjudication_sheet.py human   # 사람채점_RQ4.xlsx → scoring/score_sheet_human.csv

- 두 채점자 값이 같은 칸은 그 값을 미리 채우고(판정 대상 아님), 다른 칸만 비워 둔다. 판정자는 모델 이름을 모른다.
- 판정 전 A·B 값은 disagreements.csv와 score_sheet_A/B.csv에 그대로 남는다.
"""
import csv, sys
from pathlib import Path
import importlib.util

ROOT = Path(__file__).resolve().parents[1]
SC = ROOT / 'etc' / 'ai_experiment' / 'scoring'
spec = importlib.util.spec_from_file_location('s31', ROOT / 'code' / '31_rq4_llm_scoring.py'); s31 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s31)
DEFECTS, TREAT, FIND, COLS = s31.DEFECTS, s31.TREAT, s31.FIND, s31.COLS
F4 = ['treatment', 'finding', 'implementable', 'over_cleaning']
XL = SC / '불일치판정_RQ4.xlsx'


def make():
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation
    lv = s31.levels()
    dis = list(csv.DictReader((SC / 'disagreements.csv').open(encoding='utf-8')))
    wb = Workbook(); ws = wb.active; ws.title = '판정'
    head = ['번호', '수준', '결함', '다른 항목', '채점자1 처리', '채점자2 처리', '채점자1 평가', '채점자2 평가', '채점자1 구현', '채점자2 구현',
            '채점자1 과잉', '채점자2 과잉', '채점자1 근거(detail·note)', '채점자2 근거(detail·note)',
            '최종 처리', '최종 평가', '최종 구현', '최종 과잉', '판정 메모']
    ws.append(head)
    for c in ws[1]:
        c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='305496'); c.alignment = Alignment(wrap_text=True)
    lists = wb.create_sheet('목록')
    for j, d in enumerate(DEFECTS, 1):
        lists.cell(1, j, d)
        for i, t in enumerate(TREAT[d], 2):
            lists.cell(i, j, t)
    for j, L in enumerate(['L1', 'L2', 'L3'], len(DEFECTS) + 1):
        lists.cell(1, j, L)
        for i, t in enumerate(FIND[L], 2):
            lists.cell(i, j, t)
    lists.sheet_state = 'hidden'
    yellow = PatternFill('solid', fgColor='FFF2CC')
    for r, x in enumerate(sorted(dis, key=lambda x: (x['code'], DEFECTS.index(x['defect']))), 2):
        L = lv[x['code']]
        fin = [x[f'A_{f}'] if x[f'A_{f}'] == x[f'B_{f}'] and x[f'A_{f}'] != '' else '' for f in F4]
        if 'treatment' in x['diff'] or '범주오류' in x['diff']:
            fin[0] = ''
        ws.append([x['code'], L, x['defect'], x['diff'], x['A_treatment'], x['B_treatment'], x['A_finding'], x['B_finding'],
                   x['A_implementable'], x['B_implementable'], x['A_over_cleaning'], x['B_over_cleaning'],
                   f"{x['A_detail']} / {x['A_note']}".strip(' /'), f"{x['B_detail']} / {x['B_note']}".strip(' /')] + fin + [''])
        for k, v in enumerate(fin):
            if v == '':
                ws.cell(r, 15 + k).fill = yellow
        col = chr(ord('A') + DEFECTS.index(x['defect']))
        dv = DataValidation(type='list', formula1=f"=목록!${col}$2:${col}${len(TREAT[x['defect']]) + 1}", allow_blank=True)
        ws.add_data_validation(dv); dv.add(f'O{r}')
        fc = chr(ord('A') + len(DEFECTS) + ['L1', 'L2', 'L3'].index(L))
        dv2 = DataValidation(type='list', formula1=f"=목록!${fc}$2:${fc}${len(FIND[L]) + 1}", allow_blank=True)
        ws.add_data_validation(dv2); dv2.add(f'P{r}')
    n = len(dis) + 1
    for colr, lst in [('Q', '"yes,no"'), ('R', '"0,1"')]:
        dv = DataValidation(type='list', formula1=lst, allow_blank=True); ws.add_data_validation(dv); dv.add(f'{colr}2:{colr}{n}')
    for colr, w in zip('ABCDEFGHIJKLMNOPQRS', [7, 5, 13, 20, 12, 12, 11, 11, 8, 8, 8, 8, 40, 40, 13, 13, 9, 9, 30]):
        ws.column_dimensions[colr].width = w
    ws.freeze_panes = 'E2'
    resp = wb.create_sheet('응답 원문'); resp.append(['번호', '수준', '응답 원문(모델 이름 가림)']); resp.column_dimensions['C'].width = 150
    for c in sorted({x['code'] for x in dis}):
        resp.append([c, lv[c], (SC / 'blind' / f'{c}.md').read_text(encoding='utf-8')[:32000]])
        resp.cell(resp.max_row, 3).alignment = Alignment(wrap_text=True, vertical='top')
    wb.save(XL)
    print(f'판정 엑셀: 불일치 {len(dis)}줄(응답 {len({x["code"] for x in dis})}개), 노란 칸만 판정 → {XL}')


def apply():
    from openpyxl import load_workbook
    A = s31.read_sheet(SC / 'score_sheet_A.csv'); B = s31.read_sheet(SC / 'score_sheet_B.csv')
    ws = load_workbook(XL)['판정']
    judged = {}
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row[0]:
            continue
        judged[(row[0], row[2])] = {f: ('' if v is None else str(v).strip()) for f, v in zip(F4, row[14:18])}
    missing = [k for k, v in judged.items() if not v['treatment'] or (v['treatment'] != 'none' and not v['finding'])]
    if missing:
        sys.exit(f'판정 안 된 줄 {len(missing)}개: {missing[:5]} …')
    out = []
    for k in sorted(set(A) & set(B)):
        r = dict(A[k])
        if k in judged:
            r.update(judged[k])
            if r['detail'] == '' and B[k]['detail']:
                r['detail'], r['param'] = B[k]['detail'], B[k]['param']
        out.append(r)
    with (SC / 'score_sheet.csv').open('w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=COLS); w.writeheader(); w.writerows(out)
    print(f'최종 채점표 {len(out)}줄(판정 반영 {len(judged)}줄) → score_sheet.csv')


def human():
    from openpyxl import load_workbook
    ws = load_workbook(SC / '사람채점_RQ4.xlsx')['채점']
    names = ['code', 'level', 'defect', '_ko', 'treatment', 'detail', 'finding', 'implementable', 'over_cleaning',
             'self_identified', 'note', 'step', 'param']
    rows = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row[0]:
            d = {n: ('' if v is None else str(v).strip()) for n, v in zip(names, row)}
            rows.append({c: d.get(c, '') for c in COLS})
    with (SC / 'score_sheet_human.csv').open('w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=COLS); w.writeheader(); w.writerows(rows)
    print(f'사람 채점 {len(rows)}줄, 채운 줄 {sum(1 for r in rows if r["treatment"])}')


if __name__ == '__main__':
    {'make': make, 'apply': apply, 'human': human}[sys.argv[1]]()
