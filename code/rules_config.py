"""정제 규칙 고정값 (사전 고정, 2026-11-25 확정, 프로포절 4.1~4.2와 같음)

모든 시나리오 코드가 이 파일의 값을 가져다 씁니다. 값을 바꾸면 프로포절과 계획서도 함께 고쳐야 합니다.

0단계 고정 전처리(모든 시나리오): 시트 겹침 제거, Customer ID 결측 제외,
  C가 아닌 음수 수량·A 송장(회계 조정) 제외, Price <= 0 제외
S3 수량 상한: 한 줄 |수량| > QTY_CAP 이면 부호는 유지하고 |수량|을 QTY_CAP으로 제한(구매·취소 행 모두, 행은 남김)
  기준값 600 = 학습기간 구매 줄 수량의 상위 0.1% (code/03_extreme_qty_candidates.py, code/04_population_nk.py)
  민감도 분석 기준값 144 = 상위 1%
적용 순서(고정): 0단계 → 중복(S4) → 비상품(S2) → 수량 상한(S3) → 취소 처리(S1)
"""
TRAIN_START = "2009-12-01"
TRAIN_END = "2010-12-01"      # 학습: 2009-12-01 ~ 2010-11-30
EVAL_END = "2011-12-01"       # 평가: 2010-12-01 ~ 2011-11-30
EXT_END = "2011-12-10"        # 확장(보조 분석): 2011-12-01 ~ 2011-12-09

QTY_CAP = 600
QTY_CAP_SENSITIVITY = 144

# 0단계 고정 전처리 (시트 겹침 제거 뒤 SQL WHERE 절에 그대로 붙임)
COMMON_FILTER = ("customer_id IS NOT NULL AND price > 0 "
                 "AND NOT starts_with(invoice, 'A') "
                 "AND NOT (NOT starts_with(invoice, 'C') AND quantity < 0)")


def s3_cap_sql(qty_col: str = "quantity", cap: bool = False, value: int = QTY_CAP) -> str:
    """S3 스위치. cap=True면 부호를 유지한 채 |수량|을 value로 제한한 식, False(기준)면 원래 수량."""
    if not cap:
        return qty_col
    return f"SIGN({qty_col}) * LEAST(ABS({qty_col}), {value})"


# 취소 처리 수준: (a) delete = C 행만 삭제, (b) signed = 부호 합산, (c) match = 원주문 매칭 차감(기준)
# 기준 시나리오: S1 (c) 매칭, S2 제외, S3 미적용, S4 유지
BASELINE = {"S1": "match", "S2": "exclude", "S3": "none", "S4": "keep"}
SWITCHES = {
    "S1": ["delete", "signed", "match"],
    "S2": ["include", "exclude"],
    "S3": ["none", "cap"],
    "S4": ["keep", "drop"],
}
APPLY_ORDER = ["step0", "S4", "S2", "S3", "S1"]

# 분석 대상 (code/04_population_nk.py, output/population_nk.md)
N_CUSTOMERS = 4334   # 0단계 뒤 학습기간 거래 기록이 있는 고객 (68명은 취소만 있음)
K_TARGET = 434       # ceil(0.1 * N)

# 분해 회귀(4.5): 주효과 5 + 모든 이원 상호작용 9 (S1×S2, S1×S3, S1×S4, S2×S3, S2×S4, S3×S4)
REGRESSION_TERMS = "S1 + S2 + S3 + S4 + (S1 + S2 + S3 + S4)^2"
# BG/NBD(4.3): 유효 구매일 1일 이상인 고객만 적합, 0일은 E[X] = 0. 수렴 실패 시 초기값 바꿔 1회 재시도, 실패한 부트스트랩 복제는 제외하고 횟수 보고
BGNBD_MIN_PURCHASE_DAYS = 1
BGNBD_RETRIES = 1

# S2 비상품 코드 최종 목록 (2026-11-25 고정, 평가기간 결과를 보기 전)
# 근거: output/profile_report.md P3(숫자로 시작하지 않는 코드)와 0단계 뒤 학습기간 자료의 코드별 행 수
# 학습기간(0단계 뒤)에 실제로 나오는 비상품 코드: POST, M, C2, D, ADJUST, ADJUST2, BANK CHARGES, TEST001, TEST002
# 나머지는 학습기간 ID 있는 자료에 없지만 목록의 일관성을 위해 함께 둠
# 상품으로 판정(목록에 넣지 않음): PADS(쿠션 패드 상품), SP1002(칠판 상품), DCGS*(실제 상품명)
NON_PRODUCT_CODES = [
    "POST", "DOT", "C2", "C3",          # 배송비
    "M", "m",                           # 수동 입력
    "D",                                # 할인
    "S",                                # 샘플
    "B",                                # 채무 조정
    "BANK CHARGES", "AMAZONFEE", "CRUK",  # 수수료
    "ADJUST", "ADJUST2",                # 조정
    "TEST001", "TEST002",               # 테스트
    "GIFT",                             # 기프트 바우처
]
NON_PRODUCT_PREFIXES = ["gift_0001"]    # 기프트 바우처 (gift_0001_10 등)


def non_product_sql(col: str = "stock_code") -> str:
    """비상품이면 TRUE인 SQL 식."""
    codes = ", ".join(f"'{c}'" for c in NON_PRODUCT_CODES)
    pref = " OR ".join(f"starts_with({col}, '{p}')" for p in NON_PRODUCT_PREFIXES)
    return f"({col} IN ({codes}) OR {pref})"

# 사전 고정 뒤 수정 (etc/deviation_log.md)
L2_SAMPLE_ROWS = 1000          # D2: 200 → 1,000
RFM_QUINTILE = "rank"          # D5: (값, 고객 ID 해시) 순으로 정렬해 순위로 5등분. R은 최근일수록, F·M은 클수록 높은 점수
SENSITIVITY_U_PURCHASERS = (4266, 427)  # D6: 구매 행이 있는 고객만 쓴 민감도 분석의 N, k
TIE_SEED = 20261125            # D8: 동점 처리용 고객 ID 해시 seed (sha256(f"{TIE_SEED}:{customer_id}"))
REF_DATE = "2010-11-30"        # 학습 기준일: recency_days, BG/NBD T의 끝 (codebook)
EVAL_WEEKS = 52                # BG/NBD 예측 기간(주)
