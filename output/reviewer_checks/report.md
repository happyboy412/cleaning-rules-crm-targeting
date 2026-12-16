# 심사 의견 대응 점검 (code/41, 탐색적·민감도, D42)

결과 산출 뒤 외부 심사 의견을 보고 추가한 분석. 주 분석 결과는 바꾸지 않음. 단위 %p.

## (a) 평가기간 매출 3위·4위 고객 제외 (점추정)

|효과| < 1%p인 효과 수: 주 분석 26/30, rank3_17450 28/30, rank4_12415 28/30, both 30/30

| method | rule | main | rank3_17450 | rank4_12415 | both |
|---|---|---|---|---|---|
| bgnbd | S2 include→exclude | -1.80 | -1.84 | 0.06 | 0.07 |
| bgnbd | S3 none→cap | 0.00 | 0.00 | 0.00 | 0.00 |
| bgnbd | S4 keep→drop | 0.00 | 0.00 | 0.00 | 0.00 |
| bgnbd | S1 delete→match | -2.83 | 0.01 | -2.87 | 0.01 |
| bgnbd | S1 signed→match | -2.83 | 0.01 | -2.87 | 0.01 |
| bgnbd | S1 delete→signed | 0.00 | 0.00 | 0.00 | 0.00 |
| bgnbd_spend | S2 include→exclude | 0.18 | 0.17 | 0.18 | 0.19 |
| bgnbd_spend | S3 none→cap | -0.09 | -0.11 | -0.11 | -0.12 |
| bgnbd_spend | S4 keep→drop | 0.03 | 0.06 | 0.05 | 0.06 |
| bgnbd_spend | S1 delete→match | -0.02 | -0.03 | -0.04 | -0.04 |
| bgnbd_spend | S1 signed→match | -0.02 | -0.02 | -0.04 | -0.02 |
| bgnbd_spend | S1 delete→signed | 0.00 | -0.01 | 0.00 | -0.02 |
| past_sales | S2 include→exclude | 0.03 | 0.05 | 0.05 | 0.09 |
| past_sales | S3 none→cap | 0.04 | 0.08 | 0.08 | 0.06 |
| past_sales | S4 keep→drop | 0.03 | 0.03 | 0.03 | 0.07 |
| past_sales | S1 delete→match | 0.23 | 0.21 | 0.21 | 0.24 |
| past_sales | S1 signed→match | -0.14 | -0.19 | -0.19 | -0.19 |
| past_sales | S1 delete→signed | 0.38 | 0.40 | 0.40 | 0.44 |
| purchase_days | S2 include→exclude | -0.27 | -0.27 | -0.27 | -0.28 |
| purchase_days | S3 none→cap | 0.00 | 0.00 | 0.00 | 0.00 |
| purchase_days | S4 keep→drop | 0.00 | 0.00 | 0.00 | 0.00 |
| purchase_days | S1 delete→match | -0.04 | -0.04 | -0.04 | -0.04 |
| purchase_days | S1 signed→match | -0.04 | -0.04 | -0.04 | -0.04 |
| purchase_days | S1 delete→signed | 0.00 | 0.00 | 0.00 | 0.00 |
| rfm | S2 include→exclude | -1.84 | -1.90 | -0.01 | -0.02 |
| rfm | S3 none→cap | -0.01 | -0.01 | -0.01 | -0.02 |
| rfm | S4 keep→drop | -0.02 | -0.01 | -0.02 | -0.03 |
| rfm | S1 delete→match | -0.06 | -0.07 | -0.06 | -0.06 |
| rfm | S1 signed→match | 0.04 | 0.04 | 0.05 | 0.07 |
| rfm | S1 delete→signed | -0.10 | -0.11 | -0.11 | -0.13 |

## (b) 부트스트랩 1989회 + Holm 보정

- 90% 구간 기준 ±1%p 동등: 26/30
- Holm(30개) 보정 TOST 동등: 26/30, 설계상 0 제외 Holm: 26/30 (설계상 0 6개 포함)
- 95% 구간이 0 밖: 2/30, Holm(30개) 보정 뒤 0 기각: 0/30, 설계상 0 제외 Holm: 0/30

| method | rule | main | lo90 | hi90 | p_tost | p_tost_holm_ns | lo95 | hi95 | p_zero | p_zero_holm_ns |
|---|---|---|---|---|---|---|---|---|---|---|
| bgnbd | S2 include→exclude | -1.80 | -5.27 | 0.19 | 0.61 | 1.00 | -5.75 | 0.25 | 0.61 | 1.00 |
| bgnbd | S3 none→cap | 0.00 | 0.00 | 0.00 | 0.00 | nan | 0.00 | 0.00 | 1.00 | nan |
| bgnbd | S4 keep→drop | 0.00 | 0.00 | 0.00 | 0.00 | nan | 0.00 | 0.00 | 1.00 | nan |
| bgnbd | S1 delete→match | -2.83 | -8.17 | 0.15 | 0.65 | 1.00 | -9.40 | 0.20 | 0.44 | 1.00 |
| bgnbd | S1 signed→match | -2.83 | -8.17 | 0.15 | 0.65 | 1.00 | -9.40 | 0.20 | 0.44 | 1.00 |
| bgnbd | S1 delete→signed | 0.00 | 0.00 | 0.00 | 0.00 | nan | 0.00 | 0.00 | 1.00 | nan |
| bgnbd_spend | S2 include→exclude | 0.18 | 0.00 | 0.36 | 0.00 | 0.01 | -0.03 | 0.41 | 0.10 | 1.00 |
| bgnbd_spend | S3 none→cap | -0.09 | -0.25 | 0.02 | 0.00 | 0.00 | -0.28 | 0.04 | 0.38 | 1.00 |
| bgnbd_spend | S4 keep→drop | 0.03 | -0.03 | 0.12 | 0.00 | 0.00 | -0.05 | 0.15 | 0.50 | 1.00 |
| bgnbd_spend | S1 delete→match | -0.02 | -0.18 | 0.36 | 0.00 | 0.01 | -0.23 | 0.42 | 0.50 | 1.00 |
| bgnbd_spend | S1 signed→match | -0.02 | -0.12 | 0.07 | 0.00 | 0.01 | -0.16 | 0.09 | 0.88 | 1.00 |
| bgnbd_spend | S1 delete→signed | 0.00 | -0.16 | 0.38 | 0.00 | 0.00 | -0.22 | 0.42 | 0.46 | 1.00 |
| past_sales | S2 include→exclude | 0.03 | -0.03 | 0.43 | 0.00 | 0.00 | -0.07 | 0.50 | 0.16 | 1.00 |
| past_sales | S3 none→cap | 0.04 | -0.00 | 0.17 | 0.00 | 0.00 | -0.00 | 0.20 | 0.20 | 1.00 |
| past_sales | S4 keep→drop | 0.03 | -0.02 | 0.14 | 0.00 | 0.00 | -0.03 | 0.17 | 0.28 | 1.00 |
| past_sales | S1 delete→match | 0.23 | 0.05 | 0.51 | 0.00 | 0.00 | 0.02 | 0.58 | 0.03 | 0.77 |
| past_sales | S1 signed→match | -0.14 | -0.34 | 0.07 | 0.00 | 0.00 | -0.41 | 0.11 | 0.30 | 1.00 |
| past_sales | S1 delete→signed | 0.38 | 0.08 | 0.72 | 0.01 | 0.03 | 0.03 | 0.79 | 0.03 | 0.77 |
| purchase_days | S2 include→exclude | -0.27 | -0.65 | 0.15 | 0.00 | 0.02 | -0.75 | 0.28 | 0.45 | 1.00 |
| purchase_days | S3 none→cap | 0.00 | 0.00 | 0.00 | 0.00 | nan | 0.00 | 0.00 | 1.00 | nan |
| purchase_days | S4 keep→drop | 0.00 | 0.00 | 0.00 | 0.00 | nan | 0.00 | 0.00 | 1.00 | nan |
| purchase_days | S1 delete→match | -0.04 | -0.04 | 0.35 | 0.00 | 0.01 | -0.06 | 0.49 | 0.49 | 1.00 |
| purchase_days | S1 signed→match | -0.04 | -0.04 | 0.35 | 0.00 | 0.01 | -0.06 | 0.49 | 0.49 | 1.00 |
| purchase_days | S1 delete→signed | 0.00 | 0.00 | 0.00 | 0.00 | nan | 0.00 | 0.00 | 1.00 | nan |
| rfm | S2 include→exclude | -1.84 | -3.50 | 0.10 | 0.62 | 1.00 | -3.88 | 0.13 | 0.51 | 1.00 |
| rfm | S3 none→cap | -0.01 | -0.05 | 0.00 | 0.00 | 0.00 | -0.06 | 0.00 | 0.40 | 1.00 |
| rfm | S4 keep→drop | -0.02 | -0.06 | 0.03 | 0.00 | 0.00 | -0.08 | 0.05 | 0.57 | 1.00 |
| rfm | S1 delete→match | -0.06 | -0.17 | 0.10 | 0.00 | 0.00 | -0.20 | 0.17 | 0.49 | 1.00 |
| rfm | S1 signed→match | 0.04 | -0.03 | 0.23 | 0.00 | 0.00 | -0.04 | 0.26 | 0.22 | 1.00 |
| rfm | S1 delete→signed | -0.10 | -0.28 | 0.01 | 0.00 | 0.00 | -0.32 | 0.04 | 0.11 | 1.00 |

## (h) 취소 매칭 방식 변형 (점추정)

|효과| < 1%p인 효과 수: 주 분석 26/30, fifo 26/30, noprice 26/30, nodeduct 26/30

| method | rule | main | fifo | noprice | nodeduct |
|---|---|---|---|---|---|
| bgnbd | S2 include→exclude | -1.80 | -1.79 | -1.80 | -1.80 |
| bgnbd | S3 none→cap | 0.00 | 0.00 | 0.00 | 0.00 |
| bgnbd | S4 keep→drop | 0.00 | 0.00 | 0.00 | 0.00 |
| bgnbd | S1 delete→match | -2.83 | -2.83 | -2.83 | -2.83 |
| bgnbd | S1 signed→match | -2.83 | -2.83 | -2.83 | -2.83 |
| bgnbd | S1 delete→signed | 0.00 | 0.00 | 0.00 | 0.00 |
| bgnbd_spend | S2 include→exclude | 0.18 | 0.18 | 0.18 | 0.19 |
| bgnbd_spend | S3 none→cap | -0.09 | -0.09 | -0.09 | -0.10 |
| bgnbd_spend | S4 keep→drop | 0.03 | 0.03 | 0.03 | 0.03 |
| bgnbd_spend | S1 delete→match | -0.02 | -0.04 | -0.02 | 0.05 |
| bgnbd_spend | S1 signed→match | -0.02 | -0.04 | -0.02 | 0.05 |
| bgnbd_spend | S1 delete→signed | 0.00 | 0.00 | 0.00 | 0.00 |
| past_sales | S2 include→exclude | 0.03 | 0.03 | 0.03 | 0.09 |
| past_sales | S3 none→cap | 0.04 | 0.04 | 0.04 | 0.05 |
| past_sales | S4 keep→drop | 0.03 | 0.03 | 0.03 | 0.02 |
| past_sales | S1 delete→match | 0.23 | 0.23 | 0.23 | 0.13 |
| past_sales | S1 signed→match | -0.14 | -0.14 | -0.14 | -0.25 |
| past_sales | S1 delete→signed | 0.38 | 0.38 | 0.38 | 0.38 |
| purchase_days | S2 include→exclude | -0.27 | -0.27 | -0.27 | -0.27 |
| purchase_days | S3 none→cap | 0.00 | 0.00 | 0.00 | 0.00 |
| purchase_days | S4 keep→drop | 0.00 | 0.00 | 0.00 | 0.00 |
| purchase_days | S1 delete→match | -0.04 | -0.01 | -0.04 | -0.04 |
| purchase_days | S1 signed→match | -0.04 | -0.01 | -0.04 | -0.04 |
| purchase_days | S1 delete→signed | 0.00 | 0.00 | 0.00 | 0.00 |
| rfm | S2 include→exclude | -1.84 | -1.84 | -1.84 | -1.83 |
| rfm | S3 none→cap | -0.01 | -0.01 | -0.01 | -0.02 |
| rfm | S4 keep→drop | -0.02 | -0.02 | -0.02 | -0.03 |
| rfm | S1 delete→match | -0.06 | -0.06 | -0.06 | -0.04 |
| rfm | S1 signed→match | 0.04 | 0.04 | 0.04 | 0.06 |
| rfm | S1 delete→signed | -0.10 | -0.10 | -0.10 | -0.10 |

### 변형별 매칭 단계 (8개 match 시나리오 합)

| variant | stage | lines | matched_qty | matched_amount |
|---|---|---|---|---|
| fifo | 1_exact | 24012 | 1019320 | 1373537.64 |
| fifo | 2_deduct | 37872 | 186344 | 605418.69 |
| fifo | 3_unmatched | 12602 | 0 | 0.00 |
| main | 1_exact | 23976 | 1018500 | 1371618.04 |
| main | 2_deduct | 37908 | 187164 | 603986.57 |
| main | 3_unmatched | 12602 | 0 | 0.00 |
| nodeduct | 1_exact | 23608 | 1021600 | 1376233.24 |
| nodeduct | 3_unmatched | 50878 | 0 | 0.00 |
| noprice | 1_exact | 24676 | 1048740 | 1500561.85 |
| noprice | 2_deduct | 37208 | 156924 | 474200.76 |
| noprice | 3_unmatched | 12602 | 0 | 0.00 |
