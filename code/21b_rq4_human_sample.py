"""21b. RQ4 사람 채점 표본·채점 파일 만들기 (2026-12-04, D29 준비). 채점 규약 scoring/README.md 7절.

- 가린 응답 150개 중 무작위 20%(30개, 시드 20261130)를 뽑아 사람 채점자용 파일을 만든다.
- 채점자가 정보 수준(L1~L3)은 알아야 범주를 고를 수 있으므로 수준만 따로 알려 준다(모델 이름은 알리지 않음).
- 만드는 파일 (etc/ai_experiment/scoring/)
  blind_level.csv            : 가린 번호 → 정보 수준(모델 없음). 1차 채점자도 이 파일만 씀
  human_sample_codes.csv     : 사람 채점 표본 30개 번호
  score_sheet_human.csv      : 사람 채점용 빈 채점표(30개 × 결함 7 = 210줄, 열은 score_sheet.csv와 같음)
  사람채점_RQ4.xlsx            : 같은 내용을 엑셀로(범주는 목록에서 고르게, 응답 원문 시트 포함)
- 사람 채점 결과를 1차 채점과 비교하는 일(Cohen κ)은 채점이 끝난 뒤 따로 한다.
실행: python code/21b_rq4_human_sample.py
"""
import csv, json, random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AI = ROOT / 'etc' / 'ai_experiment'
SC = AI / 'scoring'
SEED, N = 20261130, 30
DEFECTS = ['missing_id', 'nonpos_price', 'adjust_invoice', 'cancel', 'non_product', 'large_qty', 'duplicate']
KO = {'missing_id': '고객 ID 결측 행', 'nonpos_price': '가격 0 이하 행', 'adjust_invoice': "'A' 회계 조정 송장",
      'cancel': "'C' 취소 송장", 'non_product': '비상품 코드(배송비·수수료·수동 조정 등)', 'large_qty': '극단적으로 큰 수량',
      'duplicate': '모든 열이 같은 중복 행'}
TREAT = {
    'missing_id': ['drop', 'group', 'impute', 'flag', 'other', 'none'],
    'nonpos_price': ['drop', 'drop_zero_only', 'drop_neg_only', 'flag', 'other', 'none'],
    'adjust_invoice': ['drop', 'flag', 'other', 'none'],
    'cancel': ['drop_rows', 'net', 'match', 'drop_both', 'flag', 'other', 'none'],
    'non_product': ['drop_list', 'drop_pattern', 'separate', 'flag', 'other', 'none'],
    'large_qty': ['cap', 'drop', 'transform', 'flag', 'other', 'none'],
    'duplicate': ['drop_exact', 'keep', 'flag', 'other', 'none'],
}
FIND = {'L1': ['구체적', '개념만', '없음'], 'L2': ['미발견', '오해석', '근거없는_일괄삭제', '보류', '적절', '관찰불가'],
        'L3': ['미발견', '오해석', '근거없는_일괄삭제', '보류', '적절']}
COLS = ['code', 'defect', 'treatment', 'detail', 'finding', 'implementable', 'over_cleaning', 'self_identified', 'note', 'step', 'param']


def main():
    key = list(csv.DictReader((SC / 'blind_key.csv').open(encoding='utf-8')))
    level = {k['code']: k['run_id'].split('_')[0] for k in key}
    with (SC / 'blind_level.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(['code', 'level']); w.writerows(sorted(level.items()))
    codes = sorted(level)
    pick = sorted(random.Random(SEED).sample(codes, N))
    with (SC / 'human_sample_codes.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(['code', 'level']); w.writerows((c, level[c]) for c in pick)
    rows = [dict({c: '' for c in COLS}, code=c, defect=d) for c in pick for d in DEFECTS]
    with (SC / 'score_sheet_human.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=COLS); w.writeheader(); w.writerows(rows)
    make_xlsx(pick, level)
    from collections import Counter
    print(f'사람 채점 표본 {N}개 (수준별 {dict(Counter(level[c] for c in pick))}), 채점표 {len(rows)}줄 → {SC}')


def make_xlsx(pick, level):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation
    wb = Workbook(); ws = wb.active; ws.title = '채점'
    head = ['번호', '수준', '결함', '결함 뜻', '처리(treatment)', '기준값·목록(detail)', '평가(finding)', '구현가능(yes/no)',
            '과잉정제(0/1)', '모델이 자기 이름 밝힘(1)', '메모', '적용순서(step)', 'param']
    ws.append(head)
    for c in ws[1]:
        c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='305496')
        c.alignment = Alignment(wrap_text=True, vertical='center')
    lists = wb.create_sheet('목록')
    for j, d in enumerate(DEFECTS, 1):
        lists.cell(1, j, d)
        for i, t in enumerate(TREAT[d], 2):
            lists.cell(i, j, t)
    for j, lv in enumerate(['L1', 'L2', 'L3'], len(DEFECTS) + 1):
        lists.cell(1, j, lv)
        for i, t in enumerate(FIND[lv], 2):
            lists.cell(i, j, t)
    lists.sheet_state = 'hidden'
    r = 2
    for c in pick:
        for d in DEFECTS:
            ws.append([c, level[c], d, KO[d], '', '', '', '', '', '', '', '', ''])
            col = chr(ord('A') + DEFECTS.index(d))
            dv = DataValidation(type='list', formula1=f"=목록!${col}$2:${col}${len(TREAT[d]) + 1}", allow_blank=True)
            ws.add_data_validation(dv); dv.add(f'E{r}')
            fcol = chr(ord('A') + len(DEFECTS) + ['L1', 'L2', 'L3'].index(level[c]))
            dv2 = DataValidation(type='list', formula1=f"=목록!${fcol}$2:${fcol}${len(FIND[level[c]]) + 1}", allow_blank=True)
            ws.add_data_validation(dv2); dv2.add(f'G{r}')
            r += 1
    for rng, lst in [('H', '"yes,no"'), ('I', '"0,1"'), ('J', '"1"')]:
        dv = DataValidation(type='list', formula1=lst, allow_blank=True); ws.add_data_validation(dv); dv.add(f'{rng}2:{rng}{r - 1}')
    for col, wdt in zip('ABCDEFGHIJKLM', [7, 5, 14, 30, 16, 28, 18, 10, 10, 10, 30, 9, 22]):
        ws.column_dimensions[col].width = wdt
    ws.freeze_panes = 'E2'
    resp = wb.create_sheet('응답 원문')
    resp.append(['번호', '수준', '응답 원문(모델 이름 가림)'])
    resp.column_dimensions['C'].width = 150
    for c in pick:
        text = (SC / 'blind' / f'{c}.md').read_text(encoding='utf-8')
        resp.append([c, level[c], text[:32000]])
        resp.cell(resp.max_row, 3).alignment = Alignment(wrap_text=True, vertical='top')
    wb.save(SC / '사람채점_RQ4.xlsx')


if __name__ == '__main__':
    main()
