"""40. RQ4 두 번째 사람 채점자 (2026-12-15, 지도교수 지시, deviation_log D33).

  python code/40_rq4_second_rater.py make           # 빈 채점표·번역 합본 만들기 (사람 채점 표본 60개 그대로)
  python code/40_rq4_second_rater.py kappa <xlsx>   # 채점이 끝난 뒤: 형식 검사 → score_sheet_rater2.csv → agreement_rater2.md

- 표본은 새로 뽑지 않는다: 1단계 human_sample_codes.csv(30개, 시드 20261130) + 2단계 human_sample_codes_s2.csv(30개, 시드 20261132).
- 채점표에는 모델 이름, LLM 채점 값, 준형의 채점 값을 넣지 않는다. 단계(1·2)도 적지 않고 번호 순서로만 놓는다.
- 비교 대상은 준형의 불일치 판정 **전** 사람 채점 값(locked/stage1/score_sheet_human.csv, score_sheet_human_s2.csv).
- 두 번째 채점자의 값은 신뢰도 보고에만 쓰고 최종 판정 채점표는 바꾸지 않는다.
"""
import re, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SC = ROOT / 'etc' / 'ai_experiment' / 'scoring'
OUT = SC / 'rater2'


def load(name, f):
    import importlib.util
    s = importlib.util.spec_from_file_location(name, ROOT / 'code' / f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


b36 = load('b36', '36_rq4_stage2_sheets.py')
s31 = load('s31', '31_rq4_llm_scoring.py')
DEFECTS, KO, TREAT, FIND, F4 = b36.DEFECTS, b36.KO, b36.TREAT, b36.FIND, b36.F4
HEAD = ['번호', '수준', '결함', '결함 뜻', '처리(treatment)', '기준값·목록(detail)', '평가(finding)', '구현가능(yes/no)', '과잉정제(0/1)', '메모']
NAMES = ['code', 'level', 'defect', '_ko', 'treatment', 'detail', 'finding', 'implementable', 'over_cleaning', 'note']


def codes():
    st = {}
    for i, f in ((1, SC / 'locked' / 'stage1' / 'human_sample_codes.csv'), (2, SC / 'human_sample_codes_s2.csv')):
        for r in b36.rd(f):
            st[r['code']] = (i, r['level'])
    assert len(st) == 60, len(st)
    return st


def make():
    st = codes(); pick = sorted(st); lv = {c: st[c][1] for c in pick}
    OUT.mkdir(exist_ok=True)
    rows = [([c, lv[c], d, KO[d]] + [''] * 6, {'E': TREAT[d], 'G': FIND[lv[c]], 'H': ['yes', 'no'], 'I': ['0', '1']})
            for c in pick for d in DEFECTS]
    wb = b36.book('채점', HEAD, rows, [7, 5, 14, 30, 16, 28, 18, 10, 10, 40]); b36.add_text(wb, pick, lv)
    wb.save(OUT / '사람채점_RQ4_두번째채점자.xlsx')
    # 번역 합본: 1·2단계 번역 파일에서 표본 60개 부분만 번호 순서로
    part = {}
    for f in ('응답원문_한국어번역.md', '2단계_응답원문_한국어번역.md'):
        t = (SC / 'blind_ko' / f).read_text(encoding='utf-8')
        for m in re.finditer(r'^# (B\d{3}) \((L\d)\)$(.*?)(?=^# B\d{3} \(L\d\)$|\Z)', t, re.S | re.M):
            part[m.group(1)] = f'# {m.group(1)} ({m.group(2)})' + m.group(3).rstrip().removesuffix('---').rstrip()
    assert set(part) == set(pick), set(pick) ^ set(part)
    head = ('# 응답 원문 한국어 번역 (두 번째 채점자용, 읽기 보조)\n\n채점은 영어 원문(채점표의 `응답 원문` 시트)이 기준이에요. '
            '번역이 애매하면 원문을 봐 주세요. 번역: gpt-6.2-sol(실험·채점 모델과 다른 모델), 직역만 지시.\n\n---\n\n')
    (OUT / '응답원문_한국어번역_두번째채점자.md').write_text(head + '\n\n---\n\n'.join(part[c] for c in pick) + '\n', encoding='utf-8')
    print(f'두 번째 채점자 표본 {len(pick)}개 {dict(Counter(lv.values()))}, {len(rows)}줄 → {OUT}')


def kappa(p):
    from openpyxl import load_workbook
    st = codes()
    rows = [dict(zip(NAMES, map(b36_txt, r))) for r in load_workbook(p)['채점'].iter_rows(min_row=2, max_col=10, values_only=True) if r[0]]
    want = [(c, st[c][1], d) for c in sorted(st) for d in DEFECTS]
    assert [(r['code'], r['level'], r['defect']) for r in rows] == want, '번호나 순서가 다름'
    bad = [r for r in rows if not (r['treatment'] in TREAT[r['defect']] and r['finding'] in FIND[r['level']] and r['over_cleaning'] in ('0', '1')
                                   and (r['implementable'] == '' if r['treatment'] == 'none' else r['implementable'] in ('yes', 'no')))]
    if bad:
        for r in bad[:20]:
            print('형식 문제:', r['code'], r['defect'], r['treatment'], r['finding'], r['implementable'], r['over_cleaning'])
        sys.exit(f'형식 문제 {len(bad)}줄')
    cols = ['code', 'defect', 'treatment', 'detail', 'finding', 'implementable', 'over_cleaning', 'note']
    b36.wr(OUT / 'score_sheet_rater2.csv', [{c: r[c] for c in cols} for r in rows], cols)
    R = {(r['code'], r['defect']): r for r in rows}
    H = {**s31.read_sheet(SC / 'locked' / 'stage1' / 'score_sheet_human.csv'), **s31.read_sheet(SC / 'score_sheet_human_s2.csv')}
    L = ['# RQ4 사람-사람 일치도 (두 번째 채점자 vs 준형의 판정 전 값)', '',
         '두 번째 채점자: 연구실의 저자가 아닌 1명, LLM 값·준형 값·결과를 보지 않음. 표본 60개 × 결함 7.', '',
         '| 범위 | 열 | n | 일치율 | Cohen κ |', '|---|---|---|---|---|']
    for nm, keep in (('1단계', {1}), ('2단계', {2}), ('합계', {1, 2})):
        ks = sorted(k for k in R if st[k[0]][0] in keep)
        for f in F4:
            k, po = s31.kappa([R[x][f] for x in ks], [H[x][f] for x in ks]); L.append(f'| {nm} | {f} | {len(ks)} | {po:.3f} | {k:.3f} |')
    (OUT / 'agreement_rater2.md').write_text('\n'.join(L) + '\n', encoding='utf-8'); print('\n'.join(L))


def b36_txt(v):
    return '' if v is None else str(int(v)) if isinstance(v, float) and v == int(v) else str(v).strip()


if __name__ == '__main__':
    {'make': lambda: make(), 'kappa': lambda: kappa(sys.argv[2])}[sys.argv[1]]()
