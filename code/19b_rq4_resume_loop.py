"""19b. RQ4 본 실행 이어 돌리기 (2026-12-04, D27). 실험 조건은 바꾸지 않는다.

code/19 run --stage 1을 반복 실행한다. 19는 오류가 나면 *.error.json을 남기고 멈추며, 다시 실행하면
응답이 저장되지 않은 run부터 같은 모델 ID·설정·프롬프트로 이어 간다(응답이 온 run은 다시 하지 않음).
이 스크립트는 그 재실행을 자동으로 하되,
- 일시적 오류(접속·시간 초과·한도 초과·서버 과부하·5xx)만 기다렸다가 이어 감(최대 40번, 대기는 4분까지, 대기 시간 점점 늘림),
- 잔액 부족·인증·잘못된 요청 같은 오류는 바로 멈춤(사람 판단 필요),
- 시작·멈춤·이어 감을 시각(UTC·KST)과 함께 etc/ai_experiment/api_runs_log.md에 남긴다(원고에 보고할 수 있게).
실행: python code/19b_rq4_resume_loop.py [보류할 모델 key] [단계 1|2]
"""
import datetime as dt, json, re, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AI = ROOT / 'etc' / 'ai_experiment'
RUNS = AI / 'api_runs'
LOG = AI / 'api_runs_log.md'
KST = dt.timezone(dt.timedelta(hours=9))
TRANSIENT = re.compile(r'(?i)(timeout|timed out|connection|connect|rate.?limit|429|overloaded|529|500|502|503|504|'
                       r'internal server|unavailable|resource.?exhausted|temporarily|try again|deadline)')
FATAL = re.compile(r'(?i)(credit|balance|billing|quota exceeded for|insufficient|payment|401|403|authentication|'
                   r'permission|invalid.?api.?key|400|invalid_request)')


def now():
    t = dt.datetime.now(dt.timezone.utc)
    return f"{t.strftime('%Y-%m-%d %H:%M:%S')} UTC / {t.astimezone(KST).strftime('%H:%M:%S')} KST"


def log(msg):
    if not LOG.exists():
        LOG.write_text('# RQ4 1단계 실행 기록 (시작·멈춤·이어 감)\n\n'
                       '이어 갈 때도 모델 ID·설정·프롬프트는 rq4_config.json(frozen) 그대로. 응답이 저장된 run은 다시 하지 않음.\n\n',
                       encoding='utf-8')
    with LOG.open('a', encoding='utf-8') as f:
        f.write(f'- {now()}: {msg}\n')
    print(msg, flush=True)


def n_done():
    return len([p for p in RUNS.glob('*.json') if not p.name.endswith('.error.json')])


def main():
    retries, wait = 0, 60
    skip = sys.argv[1] if len(sys.argv) > 1 else ''
    stage = sys.argv[2] if len(sys.argv) > 2 else '1'
    log(f'{stage}단계 실행 시작(이미 저장된 응답 {n_done()}개{", 보류 모델 " + skip if skip else ""})')
    while True:
        p = subprocess.run([sys.executable, str(ROOT / 'code' / '19_rq4_api_runner.py'), 'run', '--stage', stage, '--skip', skip],
                           cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace')
        sys.stdout.write(p.stdout); sys.stdout.flush()
        out = (p.stdout or '') + (p.stderr or '')
        if p.returncode == 0:
            log(f'{stage}단계 끝(저장된 응답 {n_done()}개)')
            return 0
        err = next((l for l in out.splitlines() if '오류로 멈춤' in l), out.strip().splitlines()[-1] if out.strip() else '알 수 없음')
        err_short = err[:300]
        if FATAL.search(err) and not TRANSIENT.search(err):
            log(f'멈춤(사람 확인 필요): {err_short} / 저장된 응답 {n_done()}개')
            return 2
        if not TRANSIENT.search(err) or retries >= 40:
            log(f'멈춤({"재시도 한도" if retries >= 40 else "알 수 없는 오류"}): {err_short} / 저장된 응답 {n_done()}개')
            return 3
        retries += 1
        log(f'일시적 오류로 멈춤, {wait}초 뒤 같은 설정으로 이어 감({retries}번째): {err_short} / 저장된 응답 {n_done()}개')
        time.sleep(wait); wait = min(wait * 2, 240)


if __name__ == '__main__':
    sys.exit(main())
