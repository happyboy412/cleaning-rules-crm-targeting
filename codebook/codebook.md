# Codebook: Online Retail II

출처: UCI Machine Learning Repository, https://archive.ics.uci.edu/dataset/502/online+retail+ii (CC BY 4.0)
파일: online_retail_II.xlsx (시트 2개: Year 2009-2010, Year 2010-2011)

## 원본 변수

| 변수 | 유형 | 설명 | 분석에서 주의할 점 |
|---|---|---|---|
| Invoice | 문자 (6자리) | 송장 번호 | 'C'로 시작하면 취소 송장 |
| StockCode | 문자 | 상품 코드 | 숫자로 시작하지 않는 코드(POST, M, BANK CHARGES, D, B 등)는 비상품 후보 |
| Description | 문자 | 상품명 | 결측 있음, 한 코드에 상품명 여러 개 가능 |
| Quantity | 정수 | 수량 | 취소는 음수, 극단값 있음 |
| InvoiceDate | 일시 | 거래 일시 | 2009-12-01 ~ 2011-12-09 |
| Price | 실수 (파운드) | 단가 | 0 이하 값 있음 |
| Customer ID | 정수 (5자리) | 고객 번호 | 결측 있음 (고객 단위 분석에서 제외) |
| Country | 문자 | 고객 거주 국가 | 'Unspecified' 있음 |

## 분석에서 새로 만드는 변수

| 변수 | 정의 |
|---|---|
| line_id | 두 시트를 합친 뒤 붙인 행 번호 |
| sheet | 원본 시트 이름 |
| amount | Quantity × Price |
| is_cancel | Invoice가 'C'로 시작 |
| is_non_product | 사전 고정한 비상품 코드 목록에 포함 |
| purchase_day | 시나리오 규칙 적용 후 수량이 양수인 행이 하나라도 있는 날 |
| frequency | 학습 기간(2009-12-01 ~ 2010-11-30) 구매일 수 |
| recency_days | 2010-11-30 − 마지막 구매일 |
| monetary | 학습 기간 순상품매출 합 |
| holdout_net_sales | 2010-12-01 ~ 2011-12-09 순상품매출 합 (기준 시나리오 규칙으로 고정) |
