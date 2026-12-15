"""36. RQ4 2단계(반복 11~20) 채점 파일 만들기 (D33). 1단계 파일은 바꾸지 않는다.

  python code/36_rq4_stage2_sheets.py backup    # code/21 blind 전에: 1단계 채점 파일을 scoring/locked/stage1/에 복사
  python code/36_rq4_stage2_sheets.py sample    # code/21 blind 뒤: blind_level.csv 갱신, 새 응답 150개 중 무작위 30개로 사람 채점 파일
  python code/36_rq4_stage2_sheets.py disagree  # code/31 compare 뒤: 새 응답의 불일치 줄만 판정 엑셀로

- 사람 채점 표본은 LLM 채점 전에 고정 시드로 뽑는다(1단계 30개 + 2단계 30개 = 300회의 20%).
- 엑셀 목록은 Google 시트로 바꿔도 남도록 칸마다 직접 적는다. 사람 채점 파일에는 LLM 채점 값을 넣지 않는다.
"""
import csv, importlib.util, random, shutil, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SC = ROOT / 'etc' / 'ai_experiment' / 'scoring'
S1 = SC / 'locked' / 'stage1'
SEED, N = 20261130 + 2, 30


def load(name, f):
    s = importlib.util.spec_from_file_location(name, ROOT / 'code' / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


b21 = load('b21', '21b_rq4_human_sample.py')
DEFECTS, KO, TREAT, FIND, COLS = b21.DEFECTS, b21.KO, b21.TREAT, b21.FIND, b21.COLS
F4 = ['treatment', 'finding', 'implementable', 'over_cleaning']


def rd(p):
    return list(csv.DictReader(Path(p).open(encoding='utf-8-sig')))


def wr(p, rows, cols):
    with Path(p).open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)


def backup():
    if S1.exists():
        sys.exit('이미 있음: ' + str(S1))
    S1.mkdir(parents=True)
    for p in SC.iterdir():
        if p.is_file() and p.suffix in ('.csv', '.md', '.xlsx') and p.name not in ('README.md',):
            shutil.copy2(p, S1 / p.name)
    print('1단계 파일', len(list(S1.iterdir())), '개 복사')


def new_levels():
    old = {r['code'] for r in rd(S1 / 'blind_key.csv')}
    lv = {k['code']: k['run_id'].split('_')[0] for k in rd(SC / 'blind_key.csv')}
    return lv, sorted(c for c in lv if c not in old)


def book(title, head, rows, widths, yellow_from=None):
    """rows: (값 목록, {열 글자: 고를 값 목록})"""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation
    wb = Workbook(); ws = wb.active; ws.title = title; ws.append(head)
    for c in ws[1]:
        c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='305496')
        c.alignment = Alignment(wrap_text=True, vertical='center')
    dvs = {}
    for r, (vals, lists) in enumerate(rows, 2):
        ws.append(vals)
        for col, opts in lists.items():
            k = ','.join(opts)
            if k not in dvs:
                dvs[k] = DataValidation(type='list', formula1=f'"{k}"', allow_blank=True); ws.add_data_validation(dvs[k])
            dvs[k].add(f'{col}{r}')
            if yellow_from and ws[f'{col}{r}'].value in (None, ''):
                ws[f'{col}{r}'].fill = PatternFill('solid', fgColor='FFF2CC')
    for i, w in enumerate(widths):
        ws.column_dimensions[chr(ord('A') + i)].width = w
    ws.freeze_panes = 'E2'
    return wb


def add_text(wb, codes, lv):
    from openpyxl.styles import Alignment
    ws = wb.create_sheet('응답 원문'); ws.append(['번호', '수준', '응답 원문(모델 이름 가림)']); ws.column_dimensions['C'].width = 150
    for c in codes:
        ws.append([c, lv[c], (SC / 'blind' / f'{c}.md').read_text(encoding='utf-8')[:32000]])
        ws.cell(ws.max_row, 3).alignment = Alignment(wrap_text=True, vertical='top')


def sample():
    lv, new = new_levels()
    assert len(new) == 150, len(new)
    if (SC / 'human_sample_codes_s2.csv').exists():
        sys.exit('이미 뽑음(다시 뽑지 않음)')
    wr(SC / 'blind_level.csv', [dict(code=c, level=l) for c, l in sorted(lv.items())], ['code', 'level'])
    pick = sorted(random.Random(SEED).sample(new, N))
    wr(SC / 'human_sample_codes_s2.csv', [dict(code=c, level=lv[c]) for c in pick], ['code', 'level'])
    wr(SC / 'score_sheet_human_s2.csv', [dict({c: '' for c in COLS}, code=c, defect=d) for c in pick for d in DEFECTS], COLS)
    head = ['번호', '수준', '결함', '결함 뜻', '처리(treatment)', '기준값·목록(detail)', '평가(finding)', '구현가능(yes/no)',
            '과잉정제(0/1)', '모델이 자기 이름 밝힘(1)', '메모', '적용순서(step)', 'param']
    rows = [([c, lv[c], d, KO[d]] + [''] * 9, {'E': TREAT[d], 'G': FIND[lv[c]], 'H': ['yes', 'no'], 'I': ['0', '1'], 'J': ['1']})
            for c in pick for d in DEFECTS]
    wb = book('채점', head, rows, [7, 5, 14, 30, 16, 28, 18, 10, 10, 10, 30, 9, 22]); add_text(wb, pick, lv)
    wb.save(SC / '사람채점_RQ4_2단계.xlsx')
    print(f'2단계 사람 채점 {len(pick)}개 {dict(Counter(lv[c] for c in pick))}, {len(rows)}줄')


def disagree():
    lv, new = new_levels(); new = set(new)
    dis = rd(SC / 'disagreements.csv'); o = rd(S1 / 'disagreements.csv')
    assert [x for x in dis if x['code'] not in new] == o, '1단계 불일치 줄이 달라짐'
    dis = sorted((x for x in dis if x['code'] in new), key=lambda x: (x['code'], DEFECTS.index(x['defect'])))
    wr(SC / 'disagreements_s2.csv', dis, list(dis[0]))
    head = ['번호', '수준', '결함', '다른 항목', '채점자1 처리', '채점자2 처리', '채점자1 평가', '채점자2 평가', '채점자1 구현', '채점자2 구현',
            '채점자1 과잉', '채점자2 과잉', '채점자1 근거(detail·note)', '채점자2 근거(detail·note)', '최종 처리', '최종 평가', '최종 구현', '최종 과잉', '판정 메모']
    rows = []
    for x in dis:
        fin = [x[f'A_{f}'] if x[f'A_{f}'] == x[f'B_{f}'] else '' for f in F4]
        if 'treatment' in x['diff'] or '범주오류' in x['diff']:
            fin[0] = ''
        rows.append(([x['code'], lv[x['code']], x['defect'], x['diff']] + [x[f'{s}_{f}'] for f in F4 for s in 'AB']
                     + [f"{x[s + '_detail']} / {x[s + '_note']}".strip(' /') for s in 'AB'] + fin + [''],
                     {'O': TREAT[x['defect']], 'P': FIND[lv[x['code']]], 'Q': ['yes', 'no'], 'R': ['0', '1']}))
    wb = book('판정', head, rows, [7, 5, 13, 20, 12, 12, 11, 11, 8, 8, 8, 8, 40, 40, 13, 13, 9, 9, 30], yellow_from='O')
    codes = sorted({x['code'] for x in dis}); add_text(wb, codes, lv)
    wb.save(SC / '불일치판정_RQ4_2단계.xlsx')
    print(f'2단계 불일치 {len(dis)}줄(응답 {len(codes)}개)')


if __name__ == '__main__':
    {'backup': backup, 'sample': sample, 'disagree': disagree}[sys.argv[1]]()
