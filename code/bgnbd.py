"""BG/NBD 모형 (Fader, Hardie, & Lee, 2005a) 최대우도 적합과 조건부 기대 구매 횟수

CLVTools::bgnbd()와 같은 모형·같은 우도식. 이 실행 환경에서 CRAN에 접속할 수 없어 Python으로 구현했다
(etc/deviation_log.md D8). 입력 단위는 주(week).
  x  = 반복 구매일 수(구매일 수 − 1), tx = 첫 구매일부터 마지막 구매일까지, T = 첫 구매일부터 기준일까지
"""
import numpy as np
from scipy.optimize import minimize
from scipy.special import gammaln, hyp2f1

START = np.array([1.0, 1.0, 1.0, 1.0])          # CLVTools 기본 초기값 (r, alpha, a, b)
RETRY_START = np.array([0.5, 5.0, 0.5, 5.0])    # 수렴 실패 시 한 번 다시 시도할 초기값


def loglik(params, x, tx, T):
    r, alpha, a, b = params
    A1 = gammaln(r + x) - gammaln(r) + r * np.log(alpha)
    A2 = gammaln(a + b) + gammaln(b + x) - gammaln(b) - gammaln(a + b + x)
    A3 = -(r + x) * np.log(alpha + T)
    with np.errstate(divide="ignore", invalid="ignore"):
        A4 = np.where(x > 0, np.log(a) - np.log(np.maximum(b + x - 1, 1e-300)) - (r + x) * np.log(alpha + tx), -np.inf)
    return A1 + A2 + np.logaddexp(A3, A4)


def fit(x, tx, T):
    """반환: dict(params, converged, attempts, ll)"""
    x, tx, T = (np.asarray(v, dtype=float) for v in (x, tx, T))
    nll = lambda lp: -loglik(np.exp(lp), x, tx, T).sum()
    attempts = 0
    for start in (START, RETRY_START):
        attempts += 1
        # 1차: L-BFGS-B(엄격한 허용오차) → 2차: 그 지점에서 Nelder-Mead로 마무리. (a, b)가 능선처럼 약하게
        # 식별되는 자료가 있어 1차만으로는 멈추는 지점이 흔들리기 때문
        r1 = minimize(nll, np.log(start), method="L-BFGS-B", options={"maxiter": 50000, "ftol": 1e-14, "gtol": 1e-10})
        r2 = minimize(nll, r1.x, method="Nelder-Mead",
                      options={"maxiter": 4000, "xatol": 1e-6, "fatol": 1e-6, "adaptive": True})
        res = r2 if r2.fun <= r1.fun else r1
        p = np.exp(res.x)
        if r2.success and np.all(np.isfinite(p)) and np.isfinite(res.fun):
            return {"params": p, "converged": True, "attempts": attempts, "ll": -res.fun}
    return {"params": p, "converged": False, "attempts": attempts, "ll": -res.fun}


def expected(params, t, x, tx, T):
    """기준일 뒤 t주 동안의 조건부 기대 구매 횟수 E[Y(t) | x, tx, T] (Fader et al. 2005a 식 10)."""
    r, alpha, a, b = params
    x, tx, T = (np.asarray(v, dtype=float) for v in (x, tx, T))
    z = t / (alpha + T + t)
    term = ((alpha + T) / (alpha + T + t)) ** (r + x) * hyp2f1(r + x, b + x, a + b + x - 1, z)
    num = (a + b + x - 1) / (a - 1) * (1 - term)
    den = 1 + np.where(x > 0, a / (b + x - 1) * ((alpha + T) / (alpha + tx)) ** (r + x), 0.0)
    return num / den
