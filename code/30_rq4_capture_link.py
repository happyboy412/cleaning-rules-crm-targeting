"""RQ4를 포착률과 과잉 정제 위험에 연결 (2026-12-02 지도교수 피드백, 수정 기록 D26, 첫 API 응답 전 고정)

  python code/30_rq4_capture_link.py            # rule_items.csv → 실행별 포착률·과잉 정제 → 정보 수준별 요약
  python code/30_rq4_capture_link.py --selftest  # 연구자 기준 시나리오와 같은 규칙을 넣으면 기준 포착률이 그대로 나오는지 점검

보고 원칙(D26): 모델 간 우열(순위)은 매기지 않는다. 주 보고 단위는 정보 수준(L1~L3)이며, 모델은 변동의 원천으로
범위(최소~최대)만 적는다. 보고 지표 세 가지를 함께 낸다.
  ① 반복 간 규칙 제안 일관성: 규칙 세트 Jaccard(code/20, 셀 = 모델 × 수준)를 수준별로 모은 값
  ② 정보 수준에 따른 변화: 결함별 제안 비율, 구현 가능 비율, 포착률 차이의 L1 → L2 → L3 변화
  ③ 과잉 정제 제안 비율: 아래 정의에 해당하는 실행의 비율(Wilson 95% 구간)과, 그 실행의 포착률 차이

입력: etc/ai_experiment/scoring/rule_items.csv (code/21 unblind 결과)
  열: run_id, model_key, level, rep, defect, treatment, detail, finding, implementable, over_cleaning, self_identified,
      note, step, param
  - step: 응답에 적힌 적용 순서(1, 2, …). 비어 있으면 결함 목록 순서.
  - param: 응답의 기준값·목록을 기계가 읽을 수 있게 옮긴 것(연구자가 새 값을 만들지 않는다, PROTOCOL 번역 규약).
      non_product  drop_list/separate: codes=POST|M|DOT   drop_pattern/separate: regex=^[A-Za-z]
      large_qty    cap: cap=600   drop: max=600 | pct=99.9 | iqr=1.5 | z=3
      cancel       drop_both: keys=customer_id,stock_code,quantity (원주문을 찾는 열)
  - implementable = yes 인 항목만 적용한다. no·빈칸·none·flag·keep·other·transform은 행을 바꾸지 않는다.
과잉 정제(실행 단위, 사전 고정):
  over_cleaning_run = 1 ⇔ 다음 중 하나
    (a) large_qty 처리가 drop(대량 주문 행 삭제; 상한·검토 표시는 해당 없음)
    (b) finding = 근거없는_일괄삭제 인 항목이 있음(채점 규약 4절)
    (c) 채점자가 over_cleaning = 1로 표시한 항목이 있음(수량·가격·금액의 통계적 이상치 일괄 삭제, 고객 통째 삭제 등)
  보조 지표(규칙 적용 결과로 기계 계산): 삭제된 학습기간 행 비율, 기준 시나리오 상위 10% 고객 중 구매일이 모두 사라진 고객 수
평가: 기준 시나리오와 같은 U(4,334명)·k(434명)·Y(output/eval/eval_y.parquet). LLM 명단의 U 밖 ID는 빈 자리(포착 0, PROTOCOL).
출력: output/rq4/capture_by_run.csv, output/rq4/rq4_summary_by_level.csv, output/rq4/rq4_summary_by_tier_level.csv(등급별, 탐색적),
      output/rq4/rq4_report.md
등급(D26): rq4_config.json의 tier(top = 각 사 최상위, mid = Claude Sonnet 5.5, open = Gemma). 같은 회사 안의 등급 차이는
claude_top 대 claude_mid로만 깨끗하게 비교된다(회사 효과와 분리).
"""
import math
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rules_config as rc  # noqa: E402
from cleaning import match_cancels  # noqa: E402
from targeting import METHODS, features, scores as score_fn, select as select_fn, tie_hash  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output'
SRC = ROOT / 'etc' / 'ai_experiment' / 'scoring' / 'rule_items.csv'
DEFECT_ORDER = ['missing_id', 'nonpos_price', 'adjust_invoice', 'cancel', 'non_product', 'large_qty', 'duplicate']
DUP_COLS = ['invoice', 'stock_code', 'description', 'quantity', 'invoice_date', 'price', 'customer_id', 'country']
NO_CHANGE = {'none', 'flag', 'keep', 'other', 'transform', ''}
MARGIN = 0.01  # 실무 허용 범위 ±1%p (D20과 같은 값)


def train_rows():
    d = pd.read_parquet(OUT / 'raw.parquet')
    first = d.groupby('sheet').invoice_date.min().idxmin()
    d = d[~((d.sheet == first) & (d.invoice_date >= rc.TRAIN_END))]
    d = d[(d.invoice_date >= rc.TRAIN_START) & (d.invoice_date < rc.TRAIN_END)]
    d = d.drop(columns=['sheet', 'row_in_sheet']).sort_values('line_id').reset_index(drop=True)
    d['orig_quantity'] = d['quantity']
    return d


def parse(param):
    out = {}
    for part in str(param or '').split(';'):
        if '=' in part:
            k, v = part.split('=', 1)
            # D31: 'z=3|pct=99'처럼 기준이 대안으로 둘 적힌 경우 먼저 적힌 것을 쓴다(채점기준서의 '먼저 적힌 것' 규칙)
            if k.strip() in ('max', 'pct', 'iqr', 'z', 'cap'):
                v = v.split('|')[0]
            elif k.strip() == 'regex':  # POSIX 문자 묶음은 파이썬 정규식에 없으므로 같은 뜻으로 바꿈
                v = v.replace('[:alnum:]', 'A-Za-z0-9')
            out[k.strip()] = v.strip()
    return out


PRODUCT_PATTERN = re.compile(r'^\^(\\d|\[0-9\])\{5\}')  # D41: 상품 코드 허용 패턴(숫자 5자리로 시작)


class NotImplementable(Exception):
    pass


def apply_item(df, defect, treat, p):
    """한 결함의 처리. (새 df, 취소 처리 방식 또는 None)"""
    ic = df.invoice.str.startswith('C')
    if defect == 'missing_id':
        if treat == 'drop':
            return df[df.customer_id.notna()], None
        if treat == 'group':
            return df.assign(customer_id=df.customer_id.fillna(-1.0)), None
        raise NotImplementable(treat)
    if defect == 'nonpos_price':
        m = {'drop': df.price <= 0, 'drop_zero_only': df.price == 0, 'drop_neg_only': df.price < 0}.get(treat)
        if m is None:
            raise NotImplementable(treat)
        return df[~m], None
    if defect == 'adjust_invoice':
        if treat == 'drop':
            return df[~df.invoice.str.startswith('A')], None
        raise NotImplementable(treat)
    if defect == 'cancel':
        if treat == 'drop_rows':
            return df[~ic], None
        if treat in ('net', 'match'):
            return df, treat
        if treat == 'drop_both':
            keys = [k for k in p.get('keys', '').split(',') if k]
            if not keys:
                raise NotImplementable('drop_both without keys')
            c = df[ic].assign(quantity=-df.loc[ic, 'quantity'])[keys].drop_duplicates()
            hit = df[~ic].merge(c, on=keys, how='left', indicator=True)['_merge'].eq('both').values
            keep = pd.Series(True, index=df.index)
            keep[df.index[~ic][hit]] = False
            return df[keep & ~ic], None
        raise NotImplementable(treat)
    if defect == 'non_product':
        if 'codes' in p:
            m = df.stock_code.isin([c for c in p['codes'].split('|') if c])
        elif 'regex' in p:
            rx = re.compile(p['regex'])
            m = df.stock_code.map(lambda s: bool(rx.search(str(s))))
            # D41: '^\d{5}[A-Z]{0,2}$'처럼 숫자 5자리로 시작하는 정규식은 응답에서 '정상 상품 코드 패턴'(허용 목록)으로 쓰였다.
            # 이 패턴에 맞지 않는 코드가 비상품이므로 맞는 행이 아니라 맞지 않는 행을 지운다(전에는 반대로 적용해 행의 99.7%를 지웠음).
            if PRODUCT_PATTERN.match(p['regex']):
                m = ~m
        else:
            raise NotImplementable('no codes/regex')
        if treat in ('drop_list', 'drop_pattern', 'separate'):
            return df[~m], None
        raise NotImplementable(treat)
    if defect == 'large_qty':
        for k in ('cap', 'max', 'pct', 'iqr', 'z'):  # D33: 'cap=상품별 99.9백분위'처럼 숫자가 아닌 기준은 code/30 형식으로 적용 불가 → 미적용으로 기록
            if k in p:
                try:
                    float(p[k])
                except ValueError:
                    raise NotImplementable(f'{k}={p[k]}')
        q = df.quantity.abs()
        if treat == 'cap' and 'cap' in p:
            v = int(float(p['cap']))
            return df.assign(quantity=np.sign(df.quantity) * np.minimum(q, v)), None
        if treat == 'drop':
            base = df.loc[~ic & (df.quantity > 0), 'quantity']
            if 'max' in p:
                thr = float(p['max'])
            elif 'pct' in p:
                thr = float(np.percentile(base, float(p['pct'])))
            elif 'iqr' in p:
                q1, q3 = np.percentile(base, [25, 75]); thr = q3 + float(p['iqr']) * (q3 - q1)
            elif 'z' in p:
                thr = base.mean() + float(p['z']) * base.std()
            else:
                raise NotImplementable('drop without threshold')
            return df[q <= thr], None
        raise NotImplementable(treat)
    if defect == 'duplicate':
        if treat == 'drop_exact':
            return df.drop_duplicates(subset=DUP_COLS, keep='first'), None
        raise NotImplementable(treat)
    raise NotImplementable(defect)


def run_pipeline(rows, items, extra_step0=False):
    """items: [(step, defect, treatment, param_dict)] → 고객 × 날짜 표, 적용·미적용 기록."""
    df, cancel_mode, applied, skipped = rows, None, [], []
    if extra_step0:  # selftest 전용: 연구자 0단계의 'C가 아닌 음수 수량 제외'(결함 목록 밖)
        df = df[~(~df.invoice.str.startswith('C') & (df.quantity < 0))]
    for _, d, t, p in sorted(items, key=lambda x: (x[0], DEFECT_ORDER.index(x[1]))):
        if t in NO_CHANGE:
            continue
        try:
            df, cm = apply_item(df, d, t, p)
            cancel_mode = cm or cancel_mode
            applied.append(f'{d}:{t}')
        except NotImplementable as e:
            skipped.append(f'{d}:{t}({e})')
    df = df[df.customer_id.notna()].copy()  # ID 없는 행은 고객 점수에 들어갈 수 없음(묶었으면 -1로 남음)
    df['is_cancel'] = df.invoice.str.startswith('C')
    if cancel_mode == 'match':
        buy, _ = match_cancels(df.sort_values('line_id'))
        buy['quantity'] = buy['remaining']
        out = buy[buy.quantity > 0].drop(columns=['remaining', 'price_r'])
    else:
        out = df  # net: 취소 행을 음수 금액으로 남김. 처리 없음: 그대로(취소 행은 구매일이 아님)
    out = out.assign(amount=out.quantity * out.price, purchase_date=out.invoice_date.dt.normalize())
    cd = out.groupby(['customer_id', 'purchase_date']).agg(net_amount=('amount', 'sum')).reset_index()
    pdays = out[~out.is_cancel & (out.quantity > 0)][['customer_id', 'purchase_date']].drop_duplicates().assign(is_purchase_day=True)
    cd = cd.merge(pdays, how='left', on=['customer_id', 'purchase_date'])
    cd['is_purchase_day'] = cd.is_purchase_day.fillna(False).astype(bool)
    return cd, applied, skipped, len(out)


class Evaluator:
    def __init__(self):
        y = pd.read_parquet(OUT / 'eval' / 'eval_y.parquet').set_index('customer_id')
        self.U = pd.Index(sorted(y.index)); self.Y = y['Y']
        assert len(self.U) == rc.N_CUSTOMERS
        self.H = pd.Series([tie_hash(c) for c in self.U], index=self.U)
        met = pd.read_csv(OUT / 'metrics.csv')
        b = '_'.join(f'{s}-{v}' for s, v in rc.BASELINE.items())
        self.base = met[(met.population == 'U') & met.scenario.str.endswith(b)].set_index('method').capture
        tg = pd.read_parquet(OUT / 'eval' / 'targets.parquet')
        tg = tg[(tg.population == 'U') & tg.scenario.str.endswith(b)]
        self.base_top = {m: set(g.customer_id) for m, g in tg.groupby('method')}
        self.cache = {}

    def evaluate(self, cd):
        # LLM 파이프라인의 고객 집합 = 남은 행의 고객 전부. U 밖 ID도 후보로 넣어 순위를 매긴 뒤, U 밖 ID는 빈 자리(포착 0).
        ids = pd.Index(sorted(set(cd.customer_id) | set(self.U)))
        H = pd.Series([tie_hash(c) if c >= 0 else 0 for c in ids], index=ids)
        feat = features(cd, ids)
        sc, f = score_fn(feat, H, self.cache)
        res = {}
        for m in METHODS:
            sel = select_fn(sc, H, m, ids, rc.K_TARGET)
            inU = [c for c in sel if c in self.U]
            res[f'capture_{m}'] = float(self.Y.reindex(inU).sum() / self.Y.sum())
            res[f'delta_{m}'] = res[f'capture_{m}'] - float(self.base[m])
            res[f'outside_U_{m}'] = len(sel) - len(inU)
            lost = [c for c in self.base_top[m] if not feat.loc[c, 'act']] if len(feat) else []
            res[f'base_top_lost_{m}'] = len(lost)
        res['bgnbd_converged'] = bool(f['converged'])
        return res


def over_cleaning_run(g):
    return int(((g.defect == 'large_qty') & (g.treatment == 'drop')).any()
               or g.finding.astype(str).str.strip().eq('근거없는_일괄삭제').any()
               or pd.to_numeric(g.over_cleaning, errors='coerce').fillna(0).astype(int).eq(1).any())


def wilson(k, n, z=1.96):
    if n == 0:
        return (np.nan, np.nan)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def per_run(items, ev, rows):
    recs = []
    for rid, g in items.groupby('run_id', sort=True):
        g = g.copy()
        g['step'] = pd.to_numeric(g.get('step'), errors='coerce').fillna(99)
        use = [(r.step, r.defect, r.treatment if str(r.implementable).strip() == 'yes' else 'none', parse(r.param))
               for r in g.itertuples()]
        cd, applied, skipped, n_out = run_pipeline(rows, use)
        r = dict(run_id=rid, model_key=g.model_key.iat[0], level=g.level.iat[0], rep=int(g.rep.iat[0]),
                 n_applied=len(applied), applied=';'.join(applied), not_applied=';'.join(skipped),
                 implementable_share=float((g.treatment.ne('none') & g.implementable.astype(str).str.strip().eq('yes')).sum()
                                           / max(1, g.treatment.ne('none').sum())),
                 rows_removed_share=1 - n_out / len(rows), over_cleaning_run=over_cleaning_run(g))
        r.update(ev.evaluate(cd))
        recs.append(r)
    return pd.DataFrame(recs)


def summarize(runs, items, cons=None):
    rows = []
    for lv, g in runs.groupby('level'):
        k, n = int(g.over_cleaning_run.sum()), len(g)
        lo, hi = wilson(k, n)
        r = dict(level=lv, n_runs=n, over_cleaning_rate=k / n, over_cleaning_lo=lo, over_cleaning_hi=hi,
                 implementable_share_mean=g.implementable_share.mean(), rows_removed_share_median=g.rows_removed_share.median())
        it = items[items.level == lv]
        for d in DEFECT_ORDER:
            r[f'p_{d}'] = float(it[it.defect == d].treatment.ne('none').mean()) if len(it) else np.nan
        for m in METHODS:
            dl = g[f'delta_{m}'] * 100
            r[f'delta_{m}_median_pp'] = dl.median(); r[f'delta_{m}_min_pp'] = dl.min(); r[f'delta_{m}_max_pp'] = dl.max()
            r[f'beyond_1pp_{m}'] = float((dl.abs() > MARGIN * 100).mean())
            oc = g[g.over_cleaning_run == 1][f'delta_{m}'] * 100
            r[f'delta_{m}_overclean_median_pp'] = oc.median() if len(oc) else np.nan
            r[f'delta_{m}_other_median_pp'] = (g[g.over_cleaning_run == 0][f'delta_{m}'] * 100).median()
        if cons is not None and len(cons):
            c = cons[cons.level == lv]
            r.update(jaccard_mean=c.jaccard_mean.mean(), jaccard_model_min=c.jaccard_mean.min(), jaccard_model_max=c.jaccard_mean.max())
        # 모델은 순위가 아니라 범위로만: 같은 수준 안에서 모델별 과잉 정제 비율의 최소~최대
        mr = g.groupby('model_key').over_cleaning_run.mean()
        r.update(over_cleaning_model_min=mr.min(), over_cleaning_model_max=mr.max())
        rows.append(r)
    return pd.DataFrame(rows).sort_values('level')


def report(s):
    f = lambda x: '–' if pd.isna(x) else f'{x:.2f}'
    L = ['# RQ4 요약: 정보 수준별 (모델 순위 없음, D26)', '',
         '| 수준 | 실행 | 일관성 Jaccard 평균 [모델 범위] | 과잉 정제 비율 [95% 구간] | 구현 가능 비율 | 삭제 행 비율(중앙값) |',
         '|---|---|---|---|---|---|']
    for r in s.itertuples():
        jm = f"{f(getattr(r, 'jaccard_mean', np.nan))} [{f(getattr(r, 'jaccard_model_min', np.nan))}~{f(getattr(r, 'jaccard_model_max', np.nan))}]"
        L.append(f'| {r.level} | {r.n_runs} | {jm} | {f(r.over_cleaning_rate)} [{f(r.over_cleaning_lo)}, {f(r.over_cleaning_hi)}] | '
                 f'{f(r.implementable_share_mean)} | {f(r.rows_removed_share_median)} |')
    L += ['', '포착률 − 기준 시나리오 포착률(%p): 중앙값 [최소, 최대], ±1%p 밖 실행 비율, 과잉 정제 실행 / 그 밖 실행의 중앙값', '',
          '| 수준 | 방법 | 중앙값 [최소, 최대] | ±1%p 밖 | 과잉 정제 / 그 밖 |', '|---|---|---|---|---|']
    for r in s.itertuples():
        for m in METHODS:
            g = lambda k: getattr(r, f'delta_{m}_{k}')
            L.append(f"| {r.level} | {m} | {f(g('median_pp'))} [{f(g('min_pp'))}, {f(g('max_pp'))}] | "
                     f"{f(getattr(r, f'beyond_1pp_{m}'))} | {f(g('overclean_median_pp'))} / {f(g('other_median_pp'))} |")
    return '\n'.join(L) + '\n'


def main(src=SRC, out=OUT / 'rq4'):
    items = pd.read_csv(src, dtype=str).fillna('')
    for c in ['step', 'param']:
        if c not in items:
            items[c] = ''
    items['rep'] = items['rep'].astype(int)
    ev, rows = Evaluator(), train_rows()
    runs = per_run(items, ev, rows)
    out.mkdir(parents=True, exist_ok=True)
    runs.to_csv(out / 'capture_by_run.csv', index=False)
    cons_p = out / 'consistency_by_cell.csv'
    s = summarize(runs, items, pd.read_csv(cons_p) if cons_p.exists() else None)
    s.to_csv(out / 'rq4_summary_by_level.csv', index=False)
    # 등급별(탐색적, D26): 최상위·중간·공개 가중치. 모델 순위가 아니라 등급에 따른 제안·과잉 정제 차이만 본다.
    import json
    tiers = {m['key']: m.get('tier', '') for m in json.loads((ROOT / 'etc' / 'ai_experiment' / 'rq4_config.json').read_text(encoding='utf-8'))['models']}
    runs['tier'] = runs.model_key.map(tiers).fillna('')
    items = items.assign(tier=items.model_key.map(tiers).fillna(''))
    tt = [summarize(g, items[items.tier == t]).assign(tier=t) for t, g in runs.groupby('tier')]
    if tt:
        pd.concat(tt).to_csv(out / 'rq4_summary_by_tier_level.csv', index=False)
    (out / 'rq4_report.md').write_text(report(s), encoding='utf-8')
    print(report(s))
    return runs, s


def selftest():
    """① 연구자 기준 시나리오(0단계 + 비상품 목록 제외 + 취소 매칭, 중복 유지, 상한 없음)와 같은 규칙 → 기준 포착률과 같아야 함
       ② 대량 주문 일괄 삭제(max=100)는 과잉 정제로 표시되고 포착률이 달라져야 함 ③ 요약·보고서가 만들어져야 함"""
    import tempfile
    ev, rows = Evaluator(), train_rows()
    codes = '|'.join(rc.NON_PRODUCT_CODES)
    pref = '|'.join(re.escape(p) for p in rc.NON_PRODUCT_PREFIXES)
    base_items = [(1, 'missing_id', 'drop', {}), (2, 'nonpos_price', 'drop', {}), (3, 'adjust_invoice', 'drop', {}),
                  (4, 'non_product', 'drop_pattern', {'regex': f'^(?:{codes})$' + (f'|^(?:{pref})' if pref else '')}),
                  (5, 'cancel', 'match', {})]
    cd, applied, skipped, _ = run_pipeline(rows, base_items, extra_step0=True)
    assert not skipped, skipped
    r = ev.evaluate(cd)
    for m in METHODS:
        assert abs(r[f'delta_{m}']) < 1e-12, (m, r[f'delta_{m}'])
        assert r[f'outside_U_{m}'] == 0
    print('① 기준 규칙 재현: 5개 방법 포착률 차이 0', {m: round(r[f'capture_{m}'], 6) for m in METHODS})
    recs = []
    for lv in ['L1', 'L2', 'L3']:
        for mk in ['a', 'b']:
            for rep in (1, 2):
                big = lv != 'L1' and mk == 'b'
                for st, d, t, p in base_items + [(6, 'large_qty', 'drop' if big else 'none', {'max': '100'} if big else {})]:
                    recs.append(dict(run_id=f'{lv}_{mk}_r{rep:02d}', model_key=mk, level=lv, rep=rep, defect=d, treatment=t,
                                     detail='', finding='', implementable='yes' if t != 'none' else '', over_cleaning='',
                                     self_identified='', note='', step=st, param=';'.join(f'{k}={v}' for k, v in p.items())))
                for d in ['duplicate']:
                    recs.append(dict(run_id=f'{lv}_{mk}_r{rep:02d}', model_key=mk, level=lv, rep=rep, defect=d, treatment='none',
                                     detail='', finding='', implementable='', over_cleaning='', self_identified='', note='', step='', param=''))
    td = Path(tempfile.mkdtemp())
    pd.DataFrame(recs).to_csv(td / 'rule_items.csv', index=False)
    # selftest는 0단계의 'C가 아닌 음수 수량 제외'를 넣지 않으므로 ①과 달리 작은 차이가 날 수 있다(정상).
    runs, s = main(td / 'rule_items.csv', td)
    oc = runs.set_index('run_id').over_cleaning_run
    assert oc['L2_b_r01'] == 1 and oc['L1_b_r01'] == 0 and oc['L2_a_r01'] == 0
    d = runs.set_index('run_id')
    assert abs(d.loc['L2_b_r01', 'delta_past_sales'] - d.loc['L2_a_r01', 'delta_past_sales']) > 1e-6
    assert len(s) == 3 and (td / 'rq4_report.md').exists()
    print('selftest ok (기준 재현 · 과잉 정제 표시 · 수준별 요약)')


if __name__ == '__main__':
    selftest() if (len(sys.argv) > 1 and sys.argv[1] == '--selftest') else main()
