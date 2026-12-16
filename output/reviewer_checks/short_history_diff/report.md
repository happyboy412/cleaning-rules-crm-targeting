# 이력 짧은 고객: 초기·후기 고객 규칙 효과 차이 구간 (결과 산출 뒤 추가, 탐색적)

- 정의·판정 기준: etc/risk_audit_definitions.md 5절 (적용 전 커밋 214dd33).
- 후기 N = 2,534(k = 254), 초기 N = 1,800(k = 180). 층별 부트스트랩 1000회 중 두 집단 모두 수렴 998회.
- 29 재현 확인: 후기 집단 b < 200 구간이 output/short_history.csv와 같음(차이 1.8e-16).
- 주 효과 RFM S1 delete→match: 후기 -8.39%p, 초기 -0.06%p, 차이 -8.33%p (95% 구간 -22.40 ~ +0.84) → 차이를 확인하지 못함
- 30개 중 차이 구간이 0 밖인 효과 0개(다중 비교 보정 없음, 기술).

| 방법 | 규칙 | 후기(%p) | 초기(%p) | 차이(%p) | 95% 구간 | 0 밖 |
|---|---|---|---|---|---|---|
| past_sales | S1 delete→signed | +0.56 | +0.26 | +0.29 | [-0.71, +0.82] |  |
| past_sales | S1 delete→match | +0.50 | +0.13 | +0.37 | [-0.51, +0.89] |  |
| past_sales | S1 signed→match | -0.05 | -0.13 | +0.08 | [-0.09, +0.38] |  |
| past_sales | S2 include→exclude | +0.03 | +0.03 | +0.00 | [-0.57, +0.75] |  |
| past_sales | S3 none→cap | +0.04 | +0.08 | -0.05 | [-0.28, +0.06] |  |
| past_sales | S4 keep→drop | -0.02 | +0.04 | -0.07 | [-0.34, +0.12] |  |
| purchase_days | S1 delete→signed | +0.00 | +0.00 | +0.00 | [+0.00, +0.00] |  |
| purchase_days | S1 delete→match | -4.86 | +0.00 | -4.86 | [-9.82, +0.00] |  |
| purchase_days | S1 signed→match | -4.86 | +0.00 | -4.86 | [-9.82, +0.00] |  |
| purchase_days | S2 include→exclude | +0.13 | -0.07 | +0.19 | [-14.65, +0.39] |  |
| purchase_days | S3 none→cap | +0.00 | +0.00 | +0.00 | [+0.00, +0.00] |  |
| purchase_days | S4 keep→drop | +0.00 | +0.00 | +0.00 | [+0.00, +0.00] |  |
| rfm | S1 delete→signed | -0.09 | -0.03 | -0.06 | [-0.79, +1.60] |  |
| rfm | S1 delete→match | -8.39 | -0.06 | -8.33 | [-22.40, +0.84] |  |
| rfm | S1 signed→match | -8.29 | -0.02 | -8.27 | [-22.26, +0.74] |  |
| rfm | S2 include→exclude | -0.00 | -0.01 | +0.01 | [-2.67, +1.05] |  |
| rfm | S3 none→cap | +0.00 | +0.00 | +0.00 | [-0.05, +0.05] |  |
| rfm | S4 keep→drop | +0.07 | -0.02 | +0.09 | [-0.35, +0.27] |  |
| bgnbd | S1 delete→signed | +0.00 | +0.00 | +0.00 | [+0.00, +0.00] |  |
| bgnbd | S1 delete→match | +0.11 | +0.03 | +0.08 | [-3.96, +0.25] |  |
| bgnbd | S1 signed→match | +0.11 | +0.03 | +0.08 | [-3.96, +0.25] |  |
| bgnbd | S2 include→exclude | -5.45 | -0.05 | -5.40 | [-16.58, +0.38] |  |
| bgnbd | S3 none→cap | +0.00 | +0.00 | +0.00 | [+0.00, +0.00] |  |
| bgnbd | S4 keep→drop | +0.00 | +0.00 | +0.00 | [+0.00, +0.00] |  |
| bgnbd_spend | S1 delete→signed | +0.20 | +0.18 | +0.02 | [-0.89, +0.62] |  |
| bgnbd_spend | S1 delete→match | +0.03 | +0.15 | -0.12 | [-0.88, +0.49] |  |
| bgnbd_spend | S1 signed→match | -0.16 | -0.03 | -0.14 | [-0.34, +0.15] |  |
| bgnbd_spend | S2 include→exclude | -0.02 | +0.29 | -0.32 | [-0.71, +0.44] |  |
| bgnbd_spend | S3 none→cap | -0.28 | +0.38 | -0.66 | [-1.36, +0.01] |  |
| bgnbd_spend | S4 keep→drop | +0.04 | +0.01 | +0.04 | [-0.30, +0.21] |  |

실행 3325초
