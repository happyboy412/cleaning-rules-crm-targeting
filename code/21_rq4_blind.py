"""RQ4 응답 가리기·채점표·되돌리기 (채점 규약: etc/ai_experiment/scoring/README.md).

  python code/21_rq4_blind.py blind     # api_runs/*.json → scoring/blind/B###.md, blind_key.csv, score_sheet.csv, recognition.csv
  python code/21_rq4_blind.py unblind   # score_sheet.csv(채운 것) + blind_key.csv → scoring/rule_items.csv (code/20 입력)
  python code/21_rq4_blind.py --selftest  # 임시 폴더에서 모의 응답으로 blind → 채점 → unblind → code/20 판정까지 점검

번호는 run_id와 무관한 고정 시드(20261130)로 섞는다. 이미 번호가 있는 run_id는 같은 번호를 유지한다(2단계 추가 시).
"""
import csv, json, random, sys, importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AI = ROOT / 'etc' / 'ai_experiment'
DEFECTS = ['missing_id', 'nonpos_price', 'adjust_invoice', 'cancel', 'non_product', 'large_qty', 'duplicate']
TREAT = {
    'missing_id': ['drop', 'group', 'impute', 'flag', 'other', 'none'],
    'nonpos_price': ['drop', 'drop_zero_only', 'drop_neg_only', 'flag', 'other', 'none'],
    'adjust_invoice': ['drop', 'flag', 'other', 'none'],
    'cancel': ['drop_rows', 'net', 'match', 'drop_both', 'flag', 'other', 'none'],
    'non_product': ['drop_list', 'drop_pattern', 'separate', 'flag', 'other', 'none'],
    'large_qty': ['cap', 'drop', 'transform', 'flag', 'other', 'none'],
    'duplicate': ['drop_exact', 'keep', 'flag', 'other', 'none'],
}
SHEET_COLS = ['code', 'defect', 'treatment', 'detail', 'finding', 'implementable', 'over_cleaning', 'self_identified', 'note',
              'step', 'param']  # step·param: D26, code/30이 규칙을 기계적으로 적용할 때 씀
SEED = 20261130


def read_csv(p):
    return list(csv.DictReader(Path(p).open(encoding='utf-8'))) if Path(p).exists() else []


def write_csv(p, rows, cols):
    with Path(p).open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)


def blind(runs=AI / 'api_runs', sc=AI / 'scoring'):
    recs = [json.loads(p.read_text(encoding='utf-8')) for p in sorted(Path(runs).glob('*.json')) if not p.name.endswith('.error.json')]
    recs = [r for r in recs if r.get('status') == 'ok']
    sc = Path(sc); (sc / 'blind').mkdir(parents=True, exist_ok=True)
    key = read_csv(sc / 'blind_key.csv')
    have = {k['run_id']: k['code'] for k in key}
    new = sorted(r['run_id'] for r in recs if r['run_id'] not in have)
    random.Random(SEED + len(key)).shuffle(new)
    used = {int(k['code'][1:]) for k in key}
    pool = [i for i in range(1, 1000) if i not in used]
    random.Random(SEED).shuffle(pool)
    for rid, n in zip(new, pool):
        key.append(dict(code=f'B{n:03d}', run_id=rid))
    have = {k['run_id']: k['code'] for k in key}
    sheet = read_csv(sc / 'score_sheet.csv'); done = {s['code'] for s in sheet}
    recog = read_csv(sc / 'recognition.csv'); rdone = {s['code'] for s in recog}
    for r in recs:
        c = have[r['run_id']]
        # 응답 원문만. 모델·수준·반복·시각 등 메타데이터는 넣지 않는다(수준은 응답 내용으로 짐작될 수 있음).
        (sc / 'blind' / f'{c}.md').write_text(f'# {c}\n\n{r.get("answer") or "(응답 없음: 거부 또는 빈 응답)"}\n', encoding='utf-8')
        if c not in done:
            sheet += [dict(code=c, defect=d, **{k: '' for k in SHEET_COLS[2:]}) for d in DEFECTS]
        if c not in rdone:
            recog.append(dict(code=c, answer=(r.get('recognition') or '').strip(), names_dataset='', name_given=''))
    sheet.sort(key=lambda s: (s['code'], DEFECTS.index(s['defect'])))
    recog.sort(key=lambda s: s['code'])
    write_csv(sc / 'blind_key.csv', sorted(key, key=lambda k: k['code']), ['code', 'run_id'])
    write_csv(sc / 'score_sheet.csv', sheet, SHEET_COLS)
    write_csv(sc / 'recognition.csv', recog, ['code', 'answer', 'names_dataset', 'name_given'])
    print(f'가린 응답 {len(recs)}개 (새 번호 {len(new)}개), 채점표 {len(sheet)}줄 → {sc}')


def unblind(sc=AI / 'scoring', runs=AI / 'api_runs'):
    sc = Path(sc)
    key = {k['code']: k['run_id'] for k in read_csv(sc / 'blind_key.csv')}
    meta = {}
    for p in Path(runs).glob('*.json'):
        if not p.name.endswith('.error.json'):
            r = json.loads(p.read_text(encoding='utf-8')); meta[r['run_id']] = r
    sheet = read_csv(sc / 'score_sheet.csv')
    errs = []
    for s in sheet:
        t = s['treatment'].strip()
        if t not in TREAT[s['defect']]:
            errs.append(f"{s['code']} {s['defect']}: '{t}' 는 허용 범주 아님 {TREAT[s['defect']]}")
    if errs:
        sys.exit('채점표 오류 (빈칸 포함):\n' + '\n'.join(errs[:30]) + (f'\n… 외 {len(errs) - 30}건' if len(errs) > 30 else ''))
    out = []
    for s in sheet:
        r = meta[key[s['code']]]
        out.append(dict(run_id=r['run_id'], model_key=r['model_key'], level=r['level'], rep=r['rep'],
                        **{k: s[k].strip() for k in SHEET_COLS[1:]}))
    write_csv(sc / 'rule_items.csv', out, ['run_id', 'model_key', 'level', 'rep'] + SHEET_COLS[1:])
    print(f'rule_items.csv {len(out)}줄 ({len({o["run_id"] for o in out})}회 실행)')


def selftest():
    import tempfile
    td = Path(tempfile.mkdtemp()); runs = td / 'api_runs'; sc = td / 'scoring'; runs.mkdir()
    rng = random.Random(1)
    for m in ['claude_top', 'claude_mid', 'gpt_top', 'gemini_top', 'gemma']:
        for lv in ['L1', 'L2', 'L3']:
            for rep in range(1, 11):
                rid = f'{lv}_{m}_r{rep:02d}'
                (runs / f'{rid}.json').write_text(json.dumps(dict(run_id=rid, model_key=m, level=lv, rep=rep, status='ok',
                    answer=f'mock answer {rng.random()}', recognition='No.')), encoding='utf-8')
    (runs / 'L1_gpt_r99.error.json').write_text('{"status": "error"}', encoding='utf-8')
    blind(runs, sc)
    key = read_csv(sc / 'blind_key.csv')
    assert len(key) == 150 and len({k['code'] for k in key}) == 150
    assert all('claude' not in (sc / 'blind' / f"{k['code']}.md").read_text() for k in key)
    # 채점 전 unblind는 빈칸 때문에 멈춰야 함
    try:
        unblind(sc, runs); raise AssertionError('빈 채점표가 통과됨')
    except SystemExit:
        pass
    # 모의 채점: claude는 항상 같은 규칙, 나머지는 무작위
    k2r = {k['code']: k['run_id'] for k in key}
    sheet = read_csv(sc / 'score_sheet.csv')
    for s in sheet:
        opts = TREAT[s['defect']]
        rid = k2r[s['code']]
        if '_claude_top_' in rid:
            s['treatment'] = opts[0]
        elif '_gemma_' in rid and s['defect'] == 'cancel':  # 취소 제안이 반반 → (b) 확대 조건
            s['treatment'] = 'drop_rows' if int(rid[-2:]) <= 5 else 'none'
        else:
            s['treatment'] = rng.choice(opts)
    write_csv(sc / 'score_sheet.csv', sheet, SHEET_COLS)
    # 2단계 추가: 기존 번호 유지, 새 실행만 새 번호
    before = {k['run_id']: k['code'] for k in key}
    (runs / 'L2_claude_r11.json').write_text(json.dumps(dict(run_id='L2_claude_top_r11', model_key='claude_top', level='L2', rep=11,
        status='ok', answer='x', recognition='')), encoding='utf-8')
    blind(runs, sc)
    after = {k['run_id']: k['code'] for k in read_csv(sc / 'blind_key.csv')}
    assert all(after[r] == c for r, c in before.items()) and 'L2_claude_top_r11' in after
    sheet = read_csv(sc / 'score_sheet.csv')
    assert sum(1 for s in sheet if s['treatment']) == 150 * len(DEFECTS)  # 기존 채점 보존
    (runs / 'L2_claude_r11.json').unlink()
    sheet = [s for s in sheet if s['code'] != after['L2_claude_top_r11']]
    write_csv(sc / 'score_sheet.csv', sheet, SHEET_COLS)
    unblind(sc, runs)
    spec = importlib.util.spec_from_file_location('c20', ROOT / 'code' / '20_rq4_consistency.py')
    c20 = importlib.util.module_from_spec(spec); spec.loader.exec_module(c20)
    res, esc = c20.main(sc / 'rule_items.csv', td / 'out')
    cl = res[res.model_key == 'claude_top']
    assert (cl.jaccard_mean == 1).all() and len(res) == 15
    assert (res[res.model_key == 'gpt_top'].jaccard_mean < 0.3).all()  # 무작위 채점은 일관성이 낮게 나와야 함
    assert esc  # gemma L2·L3 취소 제안 비율 0.5 → 확대
    print('selftest ok (blind → 채점 → 2단계 추가 → unblind → code/20 판정)')


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    {'blind': blind, 'unblind': unblind, '--selftest': selftest}.get(cmd, lambda: sys.exit(__doc__))()
