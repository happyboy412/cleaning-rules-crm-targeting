# =====================================================================================
# BG/NBD R 교차 검증 (탐색용, 원고 결과는 바꾸지 않음)
#
# 목적: 논문의 BG/NBD는 R CLVTools 대신 Python으로 직접 구현했음(code/bgnbd.py, 수정 기록 D8).
#       같은 입력을 R의 CLVTools, BTYD, 그리고 패키지 없는 base R 최적화로 다시 적합해서
#       (1) 모수 r, alpha, a, b와 로그우도, (2) 52주 기대 구매 횟수, (3) 상위 10%(434명) 타깃 명단이
#       Python 결과와 같은지 비교함.
#
# 입력(이 스크립트와 같은 폴더): code/31_export_for_r.py가 만든 파일
#   python_params.csv, bgnbd_input_sXX.csv(고객 요약 + Python 결과), purchase_days_sXX.csv(구매일 기록)
# 결과(같은 폴더): r_crosscheck_results.csv (비교 표), r_crosscheck_log.txt (화면 출력 사본)
#
# 실행: RStudio에서 이 파일을 열고 오른쪽 위 [Source] 버튼 클릭. 처음엔 패키지 설치로 몇 분 걸림.
# =====================================================================================

# ---- 0. 폴더 찾기: 이 스크립트가 있는 폴더를 작업 폴더로 ----------------------------
find_dir <- function() {
  if (file.exists("python_params.csv")) return(getwd())
  if (requireNamespace("rstudioapi", quietly = TRUE) && rstudioapi::isAvailable()) {
    p <- rstudioapi::getSourceEditorContext()$path
    if (nzchar(p) && file.exists(file.path(dirname(p), "python_params.csv"))) return(dirname(p))
  }
  f <- tryCatch(sys.frame(1)$ofile, error = function(e) NULL)
  if (!is.null(f) && file.exists(file.path(dirname(f), "python_params.csv"))) return(dirname(f))
  stop("python_params.csv를 찾지 못했습니다. RStudio 메뉴 Session > Set Working Directory > To Source File Location을 누른 뒤 다시 Source 하세요.")
}
while (sink.number() > 0) sink()   # 이전 실행이 중간에 멈춰 남은 출력 연결 정리
setwd(find_dir())
cat("작업 폴더:", getwd(), "\n")
sink("r_crosscheck_log.txt", split = TRUE)   # 화면 출력을 파일에도 저장

# ---- 1. 패키지 준비 (없으면 설치) -------------------------------------------------------
need <- c("CLVTools", "BTYD")
for (p in need) {
  if (!requireNamespace(p, quietly = TRUE)) {
    cat("패키지 설치 중:", p, "\n")
    try(install.packages(p, repos = "https://cloud.r-project.org"), silent = FALSE)
  }
}
has_clv  <- requireNamespace("CLVTools", quietly = TRUE)
has_btyd <- requireNamespace("BTYD", quietly = TRUE)
cat("\nR 버전:", R.version.string, "\n")
cat("CLVTools:", if (has_clv) as.character(packageVersion("CLVTools")) else "설치 실패(건너뜀)", "\n")
cat("BTYD    :", if (has_btyd) as.character(packageVersion("BTYD")) else "설치 실패(건너뜀)", "\n")
cat("실행 시각:", format(Sys.time()), "\n\n")

# ---- 2. 공통 함수 -----------------------------------------------------------------------
PRED_WEEKS <- 52

# Fader, Hardie & Lee (2005a) 로그우도 (Python code/bgnbd.py와 같은 식)
bgnbd_ll <- function(par, x, tx, T) {
  r <- par[1]; alpha <- par[2]; a <- par[3]; b <- par[4]
  A1 <- lgamma(r + x) - lgamma(r) + r * log(alpha)
  A2 <- lgamma(a + b) + lgamma(b + x) - lgamma(b) - lgamma(a + b + x)
  A3 <- -(r + x) * log(alpha + T)
  A4 <- ifelse(x > 0, log(a) - log(pmax(b + x - 1, 1e-300)) - (r + x) * log(alpha + tx), -Inf)
  m <- pmax(A3, A4)
  A1 + A2 + m + log(exp(A3 - m) + exp(A4 - m))
}

# 가우스 초기하함수 2F1 (|z| < 1, 급수 합) — 패키지 없이 기대 구매 횟수를 계산하려고 씀
h2f1 <- function(a, b, c, z) {
  sapply(seq_along(a), function(i) {
    term <- 1; s <- 1; j <- 0
    repeat {
      term <- term * (a[i] + j) * (b[i] + j) / ((c[i] + j) * (j + 1)) * z[i]
      s <- s + term; j <- j + 1
      if (abs(term) < 1e-12 * abs(s) || j > 20000) break
    }
    s
  })
}

# 기준일 뒤 t주 조건부 기대 구매 횟수 (Fader et al. 2005a 식 10)
bgnbd_cet <- function(par, t, x, tx, T) {
  r <- par[1]; alpha <- par[2]; a <- par[3]; b <- par[4]
  z <- t / (alpha + T + t)
  term <- ((alpha + T) / (alpha + T + t))^(r + x) * h2f1(r + x, b + x, a + b + x - 1, z)
  num <- (a + b + x - 1) / (a - 1) * (1 - term)
  den <- 1 + ifelse(x > 0, a / (b + x - 1) * ((alpha + T) / (alpha + tx))^(r + x), 0)
  num / den
}

# 상위 k명: (적합 대상 먼저, 점수 내림차순, 동점은 tie_order 오름차순) — Python targeting.select와 같은 규칙
top_k <- function(d, score, k) {
  v <- ifelse(d$in_fit == 1 & is.finite(score), score, -Inf)
  o <- order(-d$in_fit, -v, d$tie_order)
  d$customer_id[o[seq_len(k)]]
}

compare <- function(d, E_r, k, tool, sid, par, ll, note = "") {
  fit <- d$in_fit == 1
  E_py <- d$py_expected_52w
  top_r  <- top_k(d, E_r, k)
  top_py <- d$customer_id[d$py_top_bgnbd == 1]
  spend_r <- E_r * d$M / d$F
  top_rs  <- top_k(d, spend_r, k)
  top_pys <- d$customer_id[d$py_top_bgnbd_spend == 1]
  data.frame(
    scenario = sid, tool = tool,
    r = par[1], alpha = par[2], a = par[3], b = par[4], loglik = ll,
    a_over_ab = par[3] / (par[3] + par[4]),
    max_abs_diff_E52 = max(abs(E_r[fit] - E_py[fit])),
    mean_E52_R = mean(E_r[fit]), mean_E52_Py = mean(E_py[fit]),
    spearman_E52 = suppressWarnings(cor(E_r[fit], E_py[fit], method = "spearman")),
    top434_overlap_bgnbd = length(intersect(top_r, top_py)),
    top434_match_pct_bgnbd = round(100 * length(intersect(top_r, top_py)) / k, 2),
    top434_overlap_bgnbd_spend = length(intersect(top_rs, top_pys)),
    top434_match_pct_bgnbd_spend = round(100 * length(intersect(top_rs, top_pys)) / k, 2),
    note = note, stringsAsFactors = FALSE)
}

# ---- 3. 시나리오별 실행 -----------------------------------------------------------------
pp <- read.csv("python_params.csv", stringsAsFactors = FALSE)
res <- list()

for (i in seq_len(nrow(pp))) {
  sid <- pp$scenario[i]; k <- pp$k_target[i]
  tag <- substr(sid, 1, 3)
  cat("=====================================================\n")
  cat("시나리오", sid, if (pp$is_baseline[i] == 1) "(기준 시나리오)" else "", "\n")
  d  <- read.csv(pp$file[i], stringsAsFactors = FALSE)
  pd <- d[d$in_fit == 1, ]
  par_py <- c(pp$r[i], pp$alpha[i], pp$a[i], pp$b[i])
  cat(sprintf("적합 대상 %d명, 타깃 k = %d명\n", nrow(pd), k))

  # (가) Python 결과 그대로 (기준 행)
  res[[length(res) + 1]] <- compare(d, d$py_expected_52w, k, "Python (code/bgnbd.py)", sid, par_py, pp$loglik[i])

  # (나) base R: 같은 우도를 optim으로 직접 최대화 (패키지 불필요)
  nll <- function(lp) -sum(bgnbd_ll(exp(lp), pd$x, pd$t_x, pd$T_cal))
  o1 <- optim(log(c(1, 1, 1, 1)), nll, method = "L-BFGS-B", control = list(maxit = 50000, factr = 1))
  o2 <- optim(o1$par, nll, method = "Nelder-Mead", control = list(maxit = 20000, reltol = 1e-14))
  ob <- if (o2$value <= o1$value) o2 else o1
  par_b <- exp(ob$par)
  E_b <- rep(NA_real_, nrow(d))
  E_b[d$in_fit == 1] <- bgnbd_cet(par_b, PRED_WEEKS, pd$x, pd$t_x, pd$T_cal)
  res[[length(res) + 1]] <- compare(d, E_b, k, "base R optim", sid, par_b, -ob$value)
  # Python 모수를 그대로 넣었을 때 R 공식이 같은 기대값을 주는지(공식 자체 점검)
  E_chk <- bgnbd_cet(par_py, PRED_WEEKS, pd$x, pd$t_x, pd$T_cal)
  cat(sprintf("공식 점검: Python 모수로 R에서 계산한 52주 기대값과 Python 값의 최대 차이 = %.2e\n",
              max(abs(E_chk - pd$py_expected_52w))))
  cat(sprintf("공식 점검: Python 모수에서 R 로그우도 = %.4f (Python %.4f)\n",
              sum(bgnbd_ll(par_py, pd$x, pd$t_x, pd$T_cal)), pp$loglik[i]))

  # (다) BTYD: 고객 요약(x, t.x, T.cal)을 그대로 넣음
  if (has_btyd) {
    r_btyd <- tryCatch({
      cbs <- data.frame(x = pd$x, t.x = pd$t_x, T.cal = pd$T_cal)
      par_t <- BTYD::bgnbd.EstimateParameters(cbs)                  # 기본 초기값 (1, 3, 1, 3), L-BFGS-B
      ll_t  <- BTYD::bgnbd.cbs.LL(par_t, cbs)
      E_t <- rep(NA_real_, nrow(d))
      E_t[d$in_fit == 1] <- BTYD::bgnbd.ConditionalExpectedTransactions(par_t, PRED_WEEKS, pd$x, pd$t_x, pd$T_cal)
      compare(d, E_t, k, "BTYD", sid, par_t, ll_t)
    }, error = function(e) { cat("BTYD 오류:", conditionMessage(e), "\n"); NULL })
    if (!is.null(r_btyd)) res[[length(res) + 1]] <- r_btyd
  }

  # (라) CLVTools: 구매일 기록을 넣고 x, t.x, T.cal을 패키지가 직접 계산
  if (has_clv) {
    r_clv <- tryCatch({
      tx <- read.csv(sprintf("purchase_days_%s.csv", tag), stringsAsFactors = FALSE)
      tx$Id <- as.character(tx$Id)
      tx$Date <- as.Date(tx$Date)
      clv <- CLVTools::clvdata(tx, date.format = "ymd", time.unit = "weeks", estimation.split = NULL,
                               name.id = "Id", name.date = "Date", name.price = NULL)
      est <- CLVTools::bgnbd(clv, verbose = FALSE)                  # 기본 초기값 (1, 1, 1, 1)
      cf  <- coef(est)
      par_c <- c(cf[["r"]], cf[["alpha"]], cf[["a"]], cf[["b"]])
      ll_c <- tryCatch(as.numeric(logLik(est)), error = function(e) NA_real_)
      # 패키지가 만든 고객 요약이 Python 입력과 같은지
      note <- ""
      cbs_c <- tryCatch(as.data.frame(est@cbs), error = function(e) NULL)
      if (!is.null(cbs_c)) {
        m <- merge(cbs_c[, c("Id", "x", "t.x", "T.cal")],
                   data.frame(Id = as.character(pd$customer_id), x0 = pd$x, tx0 = pd$t_x, T0 = pd$T_cal), by = "Id")
        note <- sprintf("CLVTools 요약 vs Python 입력: 고객 %d/%d명 일치, 최대 차이 x %.3g, t.x %.3g, T.cal %.3g",
                        nrow(m), nrow(pd), max(abs(m$x - m$x0)), max(abs(m$t.x - m$tx0)), max(abs(m$T.cal - m$T0)))
        cat(note, "\n")
      }
      pr <- as.data.frame(predict(est, prediction.end = PRED_WEEKS, predict.spending = FALSE, verbose = FALSE))
      cat(sprintf("CLVTools 예측 기간: %s ~ %s (%.1f주)\n", pr$period.first[1], pr$period.last[1], pr$period.length[1]))
      E_c <- pr$CET[match(as.character(d$customer_id), pr$Id)]
      compare(d, E_c, k, "CLVTools", sid, par_c, ll_c, note)
    }, error = function(e) { cat("CLVTools 오류:", conditionMessage(e), "\n"); NULL })
    if (!is.null(r_clv)) res[[length(res) + 1]] <- r_clv
  }
}

# ---- 4. 결과 표 -------------------------------------------------------------------------
out <- do.call(rbind, res)
write.csv(out, "r_crosscheck_results.csv", row.names = FALSE, fileEncoding = "UTF-8")
show <- out[, c("scenario", "tool", "r", "alpha", "a", "b", "loglik", "max_abs_diff_E52",
                "top434_match_pct_bgnbd", "top434_match_pct_bgnbd_spend")]
show$scenario <- substr(show$scenario, 1, 3)
cat("\n=============== 비교 요약 (Python 대비) ===============\n")
print(format(show, digits = 6), row.names = FALSE)
cat("\n읽는 법: top434_match_pct = 상위 434명 명단이 Python과 겹치는 비율(%).\n")
cat("        max_abs_diff_E52 = 고객별 52주 기대 구매 횟수 차이의 최댓값.\n")
cat("        (a, b)는 능선처럼 약하게 식별돼서(D8) 도구마다 a, b 값이 달라도 기대값·명단은 거의 같을 수 있음.\n")
cat("\n전체 표 저장: r_crosscheck_results.csv / 화면 출력 사본: r_crosscheck_log.txt\n")
sink()
