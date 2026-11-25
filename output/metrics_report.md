# 타깃 선정과 평가 지표 (24개 시나리오 × 5개 방법)

- U = 4,334명, k = 434; 민감도 U' = 4,266명, k = 427
- 기준 시나리오: s21_S1-match_S2-exclude_S3-none_S4-keep
- 평가 실적 Y (주 참조) 합: U 6,579,794.35, ID 있는 전체 고객 7,971,244.55 (U 비중 82.5%)
- U 평가기간 총상품매출 6,814,756.51, 매칭 차감 234,962.16, 평가기간 구매가 없는 U 고객 1,619명
- 경계 취소(차감하지 않음): 907행, 수량 15,947, 금액 16,229.34, 고객 275명. 그 밖의 미매칭 취소 183행, 7,260.56
- 점검: 6/6 PASS

## 점검

| 항목 | 결과 | 내용 |
|---|---|---|
| BG/NBD 모든 시나리오 수렴 | PASS | 고유 입력 4개, 재시도 0회 |
| 모든 명단 크기 = k, 중복 없음 | PASS |  |
| 모든 명단 ⊆ 모집단 | PASS |  |
| 기준 시나리오 Jaccard = 1 | PASS |  |
| Y는 음수 없음 (주 참조, 매칭 차감만) | PASS | Y_R3 음수 고객 29명 |
| 예측: S1 (a)·(b)에서 S4·S3를 바꿔도 구매일 수·BG/NBD 명단 Jaccard = 1 | PASS |  |

## 사전 예측 점검 (구매일 수·BG/NBD, 모집단 U)

| 방법 | 스위치 | S1 | 최소 Jaccard | 평균 Jaccard |
|---|---|---|---|---|
| purchase_days | S4 | delete | 1.000 | 1.000 |
| purchase_days | S4 | signed | 1.000 | 1.000 |
| purchase_days | S4 | match | 1.000 | 1.000 |
| purchase_days | S3 | delete | 1.000 | 1.000 |
| purchase_days | S3 | signed | 1.000 | 1.000 |
| purchase_days | S3 | match | 1.000 | 1.000 |
| bgnbd | S4 | delete | 1.000 | 1.000 |
| bgnbd | S4 | signed | 1.000 | 1.000 |
| bgnbd | S4 | match | 1.000 | 1.000 |
| bgnbd | S3 | delete | 1.000 | 1.000 |
| bgnbd | S3 | signed | 1.000 | 1.000 |
| bgnbd | S3 | match | 1.000 | 1.000 |

## 포착률 범위 (24개 시나리오)

| population | method | min | median | max |
|---|---|---|---|---|
| U | bgnbd | 0.509 | 0.537 | 0.555 |
| U | bgnbd_spend | 0.605 | 0.608 | 0.611 |
| U | past_sales | 0.606 | 0.610 | 0.613 |
| U | purchase_days | 0.509 | 0.510 | 0.512 |
| U | rfm | 0.489 | 0.499 | 0.509 |
| U_purchasers | bgnbd | 0.507 | 0.536 | 0.553 |
| U_purchasers | bgnbd_spend | 0.604 | 0.607 | 0.609 |
| U_purchasers | past_sales | 0.603 | 0.609 | 0.611 |
| U_purchasers | purchase_days | 0.509 | 0.510 | 0.511 |
| U_purchasers | rfm | 0.488 | 0.497 | 0.508 |

## 규칙 효과: 한 규칙만 다른 쌍의 포착률 차이 (U)

| 방법 | 규칙 | 쌍 | 포착률 차이 평균(%p) | 최소 | 최대 |
|---|---|---|---|---|---|
| past_sales | S2 include→exclude | 12 | 0.034 | -0.238 | 0.344 |
| past_sales | S3 none→cap | 12 | 0.044 | -0.000 | 0.110 |
| past_sales | S4 keep→drop | 12 | 0.025 | -0.039 | 0.128 |
| past_sales | S1 delete→match | 8 | 0.233 | 0.088 | 0.431 |
| past_sales | S1 signed→match | 8 | -0.143 | -0.299 | -0.017 |
| past_sales | S1 delete→signed | 8 | 0.376 | 0.128 | 0.702 |
| purchase_days | S2 include→exclude | 12 | -0.267 | -0.297 | -0.206 |
| purchase_days | S3 none→cap | 12 | 0.000 | 0.000 | 0.000 |
| purchase_days | S4 keep→drop | 12 | 0.000 | 0.000 | 0.000 |
| purchase_days | S1 delete→match | 8 | -0.037 | -0.083 | 0.008 |
| purchase_days | S1 signed→match | 8 | -0.037 | -0.083 | 0.008 |
| purchase_days | S1 delete→signed | 8 | 0.000 | 0.000 | 0.000 |
| rfm | S2 include→exclude | 12 | -1.843 | -1.879 | -1.794 |
| rfm | S3 none→cap | 12 | -0.009 | -0.059 | 0.000 |
| rfm | S4 keep→drop | 12 | -0.016 | -0.075 | 0.000 |
| rfm | S1 delete→match | 8 | -0.061 | -0.095 | -0.039 |
| rfm | S1 signed→match | 8 | 0.043 | -0.011 | 0.089 |
| rfm | S1 delete→signed | 8 | -0.104 | -0.136 | -0.064 |
| bgnbd | S2 include→exclude | 12 | -1.796 | -1.833 | -1.724 |
| bgnbd | S3 none→cap | 12 | 0.000 | 0.000 | 0.000 |
| bgnbd | S4 keep→drop | 12 | 0.000 | 0.000 | 0.000 |
| bgnbd | S1 delete→match | 8 | -2.827 | -2.881 | -2.772 |
| bgnbd | S1 signed→match | 8 | -2.827 | -2.881 | -2.772 |
| bgnbd | S1 delete→signed | 8 | 0.000 | 0.000 | 0.000 |
| bgnbd_spend | S2 include→exclude | 12 | 0.180 | -0.065 | 0.571 |
| bgnbd_spend | S3 none→cap | 12 | -0.089 | -0.209 | 0.027 |
| bgnbd_spend | S4 keep→drop | 12 | 0.030 | -0.116 | 0.126 |
| bgnbd_spend | S1 delete→match | 8 | -0.023 | -0.328 | 0.309 |
| bgnbd_spend | S1 signed→match | 8 | -0.023 | -0.101 | 0.039 |
| bgnbd_spend | S1 delete→signed | 8 | 0.000 | -0.292 | 0.313 |

## 포착률 (U)

| scenario | past_sales | purchase_days | rfm | bgnbd | bgnbd_spend |
|---|---|---|---|---|---|
| s01_S1-delete_S2-include_S3-none_S4-keep | 0.606 | 0.512 | 0.509 | 0.555 | 0.605 |
| s02_S1-delete_S2-include_S3-none_S4-drop | 0.607 | 0.512 | 0.509 | 0.555 | 0.606 |
| s03_S1-delete_S2-include_S3-cap_S4-keep | 0.606 | 0.512 | 0.509 | 0.555 | 0.606 |
| s04_S1-delete_S2-include_S3-cap_S4-drop | 0.608 | 0.512 | 0.509 | 0.555 | 0.605 |
| s05_S1-delete_S2-exclude_S3-none_S4-keep | 0.609 | 0.509 | 0.491 | 0.537 | 0.611 |
| s06_S1-delete_S2-exclude_S3-none_S4-drop | 0.609 | 0.509 | 0.491 | 0.537 | 0.611 |
| s07_S1-delete_S2-exclude_S3-cap_S4-keep | 0.610 | 0.509 | 0.491 | 0.537 | 0.609 |
| s08_S1-delete_S2-exclude_S3-cap_S4-drop | 0.610 | 0.509 | 0.491 | 0.537 | 0.609 |
| s09_S1-signed_S2-include_S3-none_S4-keep | 0.612 | 0.512 | 0.508 | 0.555 | 0.608 |
| s10_S1-signed_S2-include_S3-none_S4-drop | 0.613 | 0.512 | 0.508 | 0.555 | 0.607 |
| s11_S1-signed_S2-include_S3-cap_S4-keep | 0.613 | 0.512 | 0.508 | 0.555 | 0.607 |
| s12_S1-signed_S2-include_S3-cap_S4-drop | 0.613 | 0.512 | 0.508 | 0.555 | 0.607 |
| s13_S1-signed_S2-exclude_S3-none_S4-keep | 0.611 | 0.509 | 0.490 | 0.537 | 0.608 |
| s14_S1-signed_S2-exclude_S3-none_S4-drop | 0.611 | 0.509 | 0.490 | 0.537 | 0.609 |
| s15_S1-signed_S2-exclude_S3-cap_S4-keep | 0.611 | 0.509 | 0.490 | 0.537 | 0.607 |
| s16_S1-signed_S2-exclude_S3-cap_S4-drop | 0.611 | 0.509 | 0.489 | 0.537 | 0.608 |
| s17_S1-match_S2-include_S3-none_S4-keep | 0.610 | 0.511 | 0.509 | 0.526 | 0.608 |
| s18_S1-match_S2-include_S3-none_S4-drop | 0.610 | 0.511 | 0.509 | 0.526 | 0.608 |
| s19_S1-match_S2-include_S3-cap_S4-keep | 0.610 | 0.511 | 0.509 | 0.526 | 0.607 |
| s20_S1-match_S2-include_S3-cap_S4-drop | 0.610 | 0.511 | 0.508 | 0.526 | 0.607 |
| s21_S1-match_S2-exclude_S3-none_S4-keep | 0.610 | 0.509 | 0.490 | 0.509 | 0.608 |
| s22_S1-match_S2-exclude_S3-none_S4-drop | 0.611 | 0.509 | 0.490 | 0.509 | 0.608 |
| s23_S1-match_S2-exclude_S3-cap_S4-keep | 0.611 | 0.509 | 0.490 | 0.509 | 0.607 |
| s24_S1-match_S2-exclude_S3-cap_S4-drop | 0.611 | 0.509 | 0.490 | 0.509 | 0.608 |

## 기준 시나리오 대비 Jaccard (U)

| scenario | past_sales | purchase_days | rfm | bgnbd | bgnbd_spend |
|---|---|---|---|---|---|
| s01_S1-delete_S2-include_S3-none_S4-keep | 0.938 | 0.968 | 0.964 | 0.959 | 0.920 |
| s02_S1-delete_S2-include_S3-none_S4-drop | 0.938 | 0.968 | 0.964 | 0.959 | 0.925 |
| s03_S1-delete_S2-include_S3-cap_S4-keep | 0.938 | 0.968 | 0.964 | 0.959 | 0.920 |
| s04_S1-delete_S2-include_S3-cap_S4-drop | 0.933 | 0.968 | 0.964 | 0.959 | 0.920 |
| s05_S1-delete_S2-exclude_S3-none_S4-keep | 0.968 | 0.986 | 0.986 | 0.982 | 0.955 |
| s06_S1-delete_S2-exclude_S3-none_S4-drop | 0.968 | 0.986 | 0.986 | 0.982 | 0.951 |
| s07_S1-delete_S2-exclude_S3-cap_S4-keep | 0.968 | 0.986 | 0.986 | 0.982 | 0.955 |
| s08_S1-delete_S2-exclude_S3-cap_S4-drop | 0.968 | 0.986 | 0.986 | 0.982 | 0.955 |
| s09_S1-signed_S2-include_S3-none_S4-keep | 0.959 | 0.968 | 0.964 | 0.959 | 0.968 |
| s10_S1-signed_S2-include_S3-none_S4-drop | 0.955 | 0.968 | 0.959 | 0.959 | 0.968 |
| s11_S1-signed_S2-include_S3-cap_S4-keep | 0.951 | 0.968 | 0.964 | 0.959 | 0.968 |
| s12_S1-signed_S2-include_S3-cap_S4-drop | 0.946 | 0.968 | 0.959 | 0.959 | 0.955 |
| s13_S1-signed_S2-exclude_S3-none_S4-keep | 0.995 | 0.986 | 0.991 | 0.982 | 0.995 |
| s14_S1-signed_S2-exclude_S3-none_S4-drop | 0.986 | 0.986 | 0.982 | 0.982 | 0.982 |
| s15_S1-signed_S2-exclude_S3-cap_S4-keep | 0.991 | 0.986 | 0.991 | 0.982 | 0.986 |
| s16_S1-signed_S2-exclude_S3-cap_S4-drop | 0.982 | 0.986 | 0.982 | 0.982 | 0.973 |
| s17_S1-match_S2-include_S3-none_S4-keep | 0.986 | 0.986 | 0.986 | 0.982 | 0.973 |
| s18_S1-match_S2-include_S3-none_S4-drop | 0.986 | 0.986 | 0.986 | 0.982 | 0.977 |
| s19_S1-match_S2-include_S3-cap_S4-keep | 0.986 | 0.986 | 0.986 | 0.982 | 0.973 |
| s20_S1-match_S2-include_S3-cap_S4-drop | 0.986 | 0.986 | 0.982 | 0.982 | 0.968 |
| s21_S1-match_S2-exclude_S3-none_S4-keep | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 |
| s22_S1-match_S2-exclude_S3-none_S4-drop | 0.991 | 1.000 | 1.000 | 1.000 | 0.991 |
| s23_S1-match_S2-exclude_S3-cap_S4-keep | 0.995 | 1.000 | 0.995 | 1.000 | 0.991 |
| s24_S1-match_S2-exclude_S3-cap_S4-drop | 0.986 | 1.000 | 0.995 | 1.000 | 0.982 |

## 민감도: 기준 시나리오 포착률, U와 U' (취소만 있는 68명 제외)

| method | U | U_purchasers |
|---|---|---|
| past_sales | 0.610 | 0.609 |
| purchase_days | 0.509 | 0.509 |
| rfm | 0.490 | 0.488 |
| bgnbd | 0.509 | 0.507 |
| bgnbd_spend | 0.608 | 0.609 |

부트스트랩 신뢰구간, 분해 회귀, 사양 곡선, 나머지 민감도 분석은 다음 단계 코드에서 계산한다.
