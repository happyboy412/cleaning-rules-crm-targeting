# 이력이 짧은 고객의 규칙 효과 (D24, 탐색적)

부분집단 안 부트스트랩 200회(선정 재적합). 전체 = 같은 자료 전체 고객의 규칙 효과. TOST = 90% 구간이 ±1%p 안.

- CDNOW: 학습 시작 13주 뒤 첫 구매 고객 0명(0.0%) → 분석하지 않음 (1997년 1분기 첫 구매 고객 한 집단)
- Olist: 이력 짧은 고객 36,910명(84.4%), k = 3691, 수렴 199/200
- CompleteJourney: 학습 시작 13주 뒤 첫 구매 고객 118명(4.9%) → 분석하지 않음

| 자료 | 방법 | 규칙 | 전체(%p) | 이력 짧은 고객(%p) | 95% 구간 | 0 밖 | ±1%p 동등 |
|---|---|---|---|---|---|---|---|
| OnlineRetailII | past_sales | S1 delete→signed | +0.38 | +0.56 | [-0.02, +0.89] |  | 예 |
| OnlineRetailII | past_sales | S1 delete→match | +0.23 | +0.50 | [-0.02, +0.89] |  | 예 |
| OnlineRetailII | purchase_days | S1 delete→match | -0.04 | -4.86 | [-9.55, +0.02] |  | 아니오 |
| OnlineRetailII | purchase_days | S1 signed→match | -0.04 | -4.86 | [-9.55, +0.02] |  | 아니오 |
| OnlineRetailII | purchase_days | S2 include→exclude | -0.27 | +0.13 | [-16.52, +0.15] |  | 아니오 |
| OnlineRetailII | rfm | S1 delete→match | -0.06 | -8.39 | [-21.27, +0.38] |  | 아니오 |
| OnlineRetailII | rfm | S1 signed→match | +0.04 | -8.29 | [-21.10, +0.44] |  | 아니오 |
| OnlineRetailII | rfm | S2 include→exclude | -1.84 | -0.00 | [-0.22, +0.54] |  | 예 |
| OnlineRetailII | bgnbd | S1 delete→match | -2.83 | +0.11 | [-3.75, +0.33] |  | 예 |
| OnlineRetailII | bgnbd | S1 signed→match | -2.83 | +0.11 | [-3.75, +0.33] |  | 예 |
| OnlineRetailII | bgnbd | S2 include→exclude | -1.80 | -5.45 | [-19.10, +0.47] |  | 아니오 |
| Olist | past_sales | S1 all→delivered | +0.66 | +0.07 | [-0.00, +0.18] |  | 예 |
| Olist | past_sales | S2 include→exclude | -0.55 | -0.98 | [-2.34, +0.59] |  | 아니오 |
| Olist | rfm | S2 include→exclude | +0.80 | +1.33 | [-0.67, +3.53] |  | 아니오 |
| Olist | bgnbd_spend | S1 all→delivered | +1.76 | +1.71 | [-0.20, +3.33] |  | 아니오 |
| Olist | bgnbd_spend | S1 drop_cancel→delivered | +1.71 | +1.70 | [-0.20, +3.10] |  | 아니오 |

(두 값 모두 ±0.5%p 안이고 동등으로 판정된 효과는 표에서 뺐음. 전체 목록은 output/short_history.csv)

실행 694초
