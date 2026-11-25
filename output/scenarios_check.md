# 24개 정제 시나리오 생성 결과와 검증 (학습기간, 수량 상한 600)

- 입력: 0단계 뒤 학습기간 402,701행, U = 4,334명
- 적용 순서: step0 → S4 → S2 → S3 → S1
- 기준 시나리오: s21_S1-match_S2-exclude_S3-none_S4-keep
- 검증: 19/19 PASS

## 검증 항목

| 항목 | 결과 | 내용 |
|---|---|---|
| U 고객 수 = rules_config.N_CUSTOMERS | PASS | |U| = 4,334 |
| 모든 시나리오의 고객 ⊆ U | PASS |  |
| 시나리오 24개 생성, 내용 해시 24개 모두 다름 | PASS | 고유 해시 24개 |
| S4 제거 행 수 (S2 유지 기준)이 0단계 중복 수와 같음 | PASS | 0단계 학습기간 중복 추가분 6,451행; S2 제외일 때 6,445행 |
| S4 drop 뒤 8열 완전 중복 0건 | PASS |  |
| S2 exclude 시나리오에 비상품 행 0건 | PASS |  |
| S2 제거 행 수 = 비상품 행 수 (S4 유지) | PASS | 비상품 1,732행 (구매 1,294, 취소 438), 코드: POST 786, M 630, C2 120, D 93, ADJUST 61, BANK CHARGES 25, TEST001 13, ADJUST2 3, TEST002 1 |
| S3 cap 시나리오의 max|수량| ≤ 600 | PASS |  |
| S3 상한 대상 = 구매 358행·취소 42행 (04 코드 결과와 같음) | PASS | 구매 358, 취소 42, 고객 58 |
| S3 cap은 행 수를 바꾸지 않음 (S1 전) | PASS |  |
| 예측: S1 (a)·(b)에서 S4는 구매 날짜 집합을 바꾸지 않음 | PASS |  |
| 예측: S1 (a)·(b)에서 S3는 구매 날짜 집합을 바꾸지 않음 | PASS |  |
| S1 (a)와 (b)의 구매 날짜 집합이 같음 (취소 행은 구매일로 세지 않음) | PASS |  |
| S2가 없앤 구매일 = 그날 구매 행이 모두 비상품인 날 (S1 (a)) | PASS | 144일 |
| S1 (b) 순매출 = (a) 총매출 + 취소 금액 [S2-include] | PASS |  |
| S1 (b) 순매출 = (a) 총매출 + 취소 금액 [S2-exclude] | PASS |  |
| S1 (c) 보존식: 구매 수량 감소분 = 매칭 수량, 매칭 + 미매칭 = 취소 수량 (12개 시나리오) | PASS |  |
| S1 (c) 남은 구매 수량은 모두 양수, 원래 수량 이하 | PASS |  |
| 재실행 결정성: 기준 시나리오를 다시 만들면 같은 해시 | PASS |  |

## 시나리오별 규모

| scenario | rows | purchase_rows | cancel_rows | customers_with_purchase_day | U_without_purchase_day | purchase_days | gross_sales | net_sales | customers_net_negative |
|---|---|---|---|---|---|---|---|---|---|
| s01_S1-delete_S2-include_S3-none_S4-keep | 393,160 | 393,160 | 0 | 4,266 | 68 | 16,344 | 8,520,125.27 | 8,520,125.27 | 0 |
| s02_S1-delete_S2-include_S3-none_S4-drop | 386,732 | 386,732 | 0 | 4,266 | 68 | 16,344 | 8,487,577.37 | 8,487,577.37 | 0 |
| s03_S1-delete_S2-include_S3-cap_S4-keep | 393,160 | 393,160 | 0 | 4,266 | 68 | 16,344 | 8,369,534.76 | 8,369,534.76 | 0 |
| s04_S1-delete_S2-include_S3-cap_S4-drop | 386,732 | 386,732 | 0 | 4,266 | 68 | 16,344 | 8,336,986.86 | 8,336,986.86 | 0 |
| s05_S1-delete_S2-exclude_S3-none_S4-keep | 391,866 | 391,866 | 0 | 4,239 | 95 | 16,200 | 8,363,874.34 | 8,363,874.34 | 0 |
| s06_S1-delete_S2-exclude_S3-none_S4-drop | 385,443 | 385,443 | 0 | 4,239 | 95 | 16,200 | 8,331,355.09 | 8,331,355.09 | 0 |
| s07_S1-delete_S2-exclude_S3-cap_S4-keep | 391,866 | 391,866 | 0 | 4,239 | 95 | 16,200 | 8,213,283.83 | 8,213,283.83 | 0 |
| s08_S1-delete_S2-exclude_S3-cap_S4-drop | 385,443 | 385,443 | 0 | 4,239 | 95 | 16,200 | 8,180,764.58 | 8,180,764.58 | 0 |
| s09_S1-signed_S2-include_S3-none_S4-keep | 402,701 | 393,160 | 9,541 | 4,266 | 68 | 16,344 | 8,520,125.27 | 8,043,585.22 | 88 |
| s10_S1-signed_S2-include_S3-none_S4-drop | 396,250 | 386,732 | 9,518 | 4,266 | 68 | 16,344 | 8,487,577.37 | 8,011,453.86 | 88 |
| s11_S1-signed_S2-include_S3-cap_S4-keep | 402,701 | 393,160 | 9,541 | 4,266 | 68 | 16,344 | 8,369,534.76 | 7,907,473.65 | 88 |
| s12_S1-signed_S2-include_S3-cap_S4-drop | 396,250 | 386,732 | 9,518 | 4,266 | 68 | 16,344 | 8,336,986.86 | 7,875,342.29 | 88 |
| s13_S1-signed_S2-exclude_S3-none_S4-keep | 400,969 | 391,866 | 9,103 | 4,239 | 95 | 16,200 | 8,363,874.34 | 8,125,231.42 | 30 |
| s14_S1-signed_S2-exclude_S3-none_S4-drop | 394,524 | 385,443 | 9,081 | 4,239 | 95 | 16,200 | 8,331,355.09 | 8,093,115.77 | 30 |
| s15_S1-signed_S2-exclude_S3-cap_S4-keep | 400,969 | 391,866 | 9,103 | 4,239 | 95 | 16,200 | 8,213,283.83 | 7,989,119.85 | 30 |
| s16_S1-signed_S2-exclude_S3-cap_S4-drop | 394,524 | 385,443 | 9,081 | 4,239 | 95 | 16,200 | 8,180,764.58 | 7,957,004.20 | 30 |
| s17_S1-match_S2-include_S3-none_S4-keep | 389,829 | 389,829 | 0 | 4,244 | 90 | 16,232 | 8,225,709.52 | 8,225,709.52 | 0 |
| s18_S1-match_S2-include_S3-none_S4-drop | 383,417 | 383,417 | 0 | 4,244 | 90 | 16,232 | 8,193,437.48 | 8,193,437.48 | 0 |
| s19_S1-match_S2-include_S3-cap_S4-keep | 389,828 | 389,828 | 0 | 4,244 | 90 | 16,232 | 8,089,821.35 | 8,089,821.35 | 0 |
| s20_S1-match_S2-include_S3-cap_S4-drop | 383,416 | 383,416 | 0 | 4,244 | 90 | 16,232 | 8,057,549.31 | 8,057,549.31 | 0 |
| s21_S1-match_S2-exclude_S3-none_S4-keep | 388,634 | 388,634 | 0 | 4,229 | 105 | 16,118 | 8,149,410.74 | 8,149,410.74 | 0 |
| s22_S1-match_S2-exclude_S3-none_S4-drop | 382,227 | 382,227 | 0 | 4,229 | 105 | 16,118 | 8,117,167.35 | 8,117,167.35 | 0 |
| s23_S1-match_S2-exclude_S3-cap_S4-keep | 388,633 | 388,633 | 0 | 4,229 | 105 | 16,118 | 8,013,522.57 | 8,013,522.57 | 0 |
| s24_S1-match_S2-exclude_S3-cap_S4-drop | 382,226 | 382,226 | 0 | 4,229 | 105 | 16,118 | 7,981,279.18 | 7,981,279.18 | 0 |

## 사전 예측표 점검: 규칙 하나만 바꿨을 때 구매 날짜 집합이 바뀐 고객 수

예측(2절): S4·S3는 (a)·(b)에서 0명이어야 하고, (c)에서는 전량 취소로 바뀌는 드문 경우만 0이 아닐 수 있다. S2는 그날 구매가 모두 비상품인 고객만 바뀐다.

| 비교 | S1 | 고정한 나머지 | 날짜 집합이 바뀐 고객 수 |
|---|---|---|---|
| S4 keep→drop | delete | S2-include, S3-none | 0 |
| S4 keep→drop | delete | S2-include, S3-cap | 0 |
| S3 none→cap | delete | S2-include, S4-keep | 0 |
| S3 none→cap | delete | S2-include, S4-drop | 0 |
| S4 keep→drop | delete | S2-exclude, S3-none | 0 |
| S4 keep→drop | delete | S2-exclude, S3-cap | 0 |
| S3 none→cap | delete | S2-exclude, S4-keep | 0 |
| S3 none→cap | delete | S2-exclude, S4-drop | 0 |
| S2 include→exclude | delete | S3-none, S4-keep | 107 |
| S2 include→exclude | delete | S3-none, S4-drop | 107 |
| S2 include→exclude | delete | S3-cap, S4-keep | 107 |
| S2 include→exclude | delete | S3-cap, S4-drop | 107 |
| S4 keep→drop | signed | S2-include, S3-none | 0 |
| S4 keep→drop | signed | S2-include, S3-cap | 0 |
| S3 none→cap | signed | S2-include, S4-keep | 0 |
| S3 none→cap | signed | S2-include, S4-drop | 0 |
| S4 keep→drop | signed | S2-exclude, S3-none | 0 |
| S4 keep→drop | signed | S2-exclude, S3-cap | 0 |
| S3 none→cap | signed | S2-exclude, S4-keep | 0 |
| S3 none→cap | signed | S2-exclude, S4-drop | 0 |
| S2 include→exclude | signed | S3-none, S4-keep | 107 |
| S2 include→exclude | signed | S3-none, S4-drop | 107 |
| S2 include→exclude | signed | S3-cap, S4-keep | 107 |
| S2 include→exclude | signed | S3-cap, S4-drop | 107 |
| S4 keep→drop | match | S2-include, S3-none | 0 |
| S4 keep→drop | match | S2-include, S3-cap | 0 |
| S3 none→cap | match | S2-include, S4-keep | 0 |
| S3 none→cap | match | S2-include, S4-drop | 0 |
| S4 keep→drop | match | S2-exclude, S3-none | 0 |
| S4 keep→drop | match | S2-exclude, S3-cap | 0 |
| S3 none→cap | match | S2-exclude, S4-keep | 0 |
| S3 none→cap | match | S2-exclude, S4-drop | 0 |
| S2 include→exclude | match | S3-none, S4-keep | 85 |
| S2 include→exclude | match | S3-none, S4-drop | 85 |
| S2 include→exclude | match | S3-cap, S4-keep | 85 |
| S2 include→exclude | match | S3-cap, S4-drop | 85 |

## 취소 (c) 매칭 단계 (기준 시나리오)

| stage | 취소행 | 취소수량 | 취소금액 | 차감수량 | 차감금액 | 미매칭수량 | 미매칭금액 |
|---|---|---|---|---|---|---|---|
| 1_exact | 2,974 | 161,555 | 150,484.83 | 161,555 | 150,484.83 | 0 | 0.00 |
| 2_deduct | 4,710 | 24,724 | 63,880.29 | 24,232 | 63,978.77 | 492 | 1,688.92 |
| 3_unmatched | 1,419 | 10,431 | 24,277.80 | 0 | 0.00 | 10,431 | 24,277.80 |

## 수량 상한이 걸린 구매에 부분 취소가 차감된 경우 (S3 cap × S1 (c))

| 나머지 스위치 | 해당 구매 행 | 고객 |
|---|---|---|
| S2-include, S4-keep | 43 | 9 |
| S2-include, S4-drop | 43 | 9 |
| S2-exclude, S4-keep | 43 | 9 |
| S2-exclude, S4-drop | 43 | 9 |

경계 취소(학습기간 주문이 평가기간에 취소된 경우)는 학습 자료에 반영하지 않았다. 그 건수·금액은 평가 실적 Y를 계산하는 다음 단계 코드에서 따로 보고한다.
