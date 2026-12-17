# Olist 동점 seed 민감도와 영향 고객 자료 무결성 (결과 산출 뒤 추가, 탐색적)

- 정의: etc/review3_analyses_definitions.md 4절 (커밋 9671194). seed 20261125 = 본 분석.

- seed 21개 중 큰 변화 쌍이 있는 seed 21개, 모든 큰 변화의 peak가 95535 하나인 seed 4개, 큰 변화 쌍 수 범위 16~44, 최대 학습 매출 recall(전체, 20%) 범위 0.00~0.25

| seed | events | event_transitions | peak_customers | top_peak | events_methods | recall20_all_max_train | recall20_all_replacements | recall20_unique_max_train | in_list_95535 |
|---|---|---|---|---|---|---|---|---|---|
| 20261125 | 16 | 14 | 1 | 95535 | bgnbd_spend:cancellation | 0.00 | 0.50 | 0.00 | 68 |
| 20261201 | 24 | 20 | 2 | 95535;43479 | bgnbd_spend:cancellation;past_sales:cancellation;past_sales:non_product | 0.00 | 0.67 | 0.00 | 80 |
| 20261202 | 24 | 20 | 2 | 95535;43479 | bgnbd_spend:cancellation;past_sales:cancellation;past_sales:non_product | 0.00 | 0.67 | 0.00 | 80 |
| 20261203 | 24 | 20 | 2 | 95535;43479 | bgnbd_spend:cancellation;past_sales:cancellation;past_sales:non_product | 0.00 | 0.67 | 0.03 | 80 |
| 20261204 | 16 | 14 | 1 | 95535 | bgnbd_spend:cancellation | 0.00 | 0.50 | 0.00 | 80 |
| 20261205 | 36 | 32 | 2 | 95535;43479 | bgnbd_spend:cancellation;past_sales:cancellation;past_sales:non_product;rfm:non_product | 0.11 | 0.78 | 0.20 | 68 |
| 20261206 | 16 | 14 | 1 | 95535 | bgnbd_spend:cancellation | 0.00 | 0.50 | 0.00 | 80 |
| 20261207 | 40 | 32 | 2 | 95535;43479 | bgnbd_spend:cancellation;past_sales:cancellation;past_sales:non_product;rfm:cancellation;rfm:non_product | 0.25 | 0.70 | 0.24 | 72 |
| 20261208 | 36 | 26 | 2 | 95535;43479 | bgnbd_spend:cancellation;past_sales:cancellation;past_sales:non_product;rfm:non_product | 0.17 | 0.78 | 0.17 | 68 |
| 20261209 | 24 | 20 | 2 | 95535;43479 | bgnbd_spend:cancellation;past_sales:cancellation;past_sales:non_product | 0.00 | 0.67 | 0.00 | 80 |
| 20261210 | 24 | 20 | 2 | 95535;43479 | bgnbd_spend:cancellation;past_sales:cancellation;past_sales:non_product | 0.00 | 0.67 | 0.00 | 80 |
| 20261211 | 32 | 26 | 2 | 95535;43479 | bgnbd_spend:cancellation;past_sales:cancellation;past_sales:non_product;rfm:non_product | 0.00 | 0.75 | 0.04 | 68 |
| 20261212 | 20 | 17 | 2 | 95535;43479 | bgnbd_spend:cancellation;past_sales:cancellation;past_sales:non_product | 0.00 | 0.60 | 0.02 | 68 |
| 20261213 | 44 | 33 | 3 | 95535;43479 | bgnbd_spend:cancellation;past_sales:cancellation;past_sales:non_product;rfm:cancellation;rfm:non_product | 0.18 | 0.82 | 0.25 | 68 |
| 20261214 | 24 | 20 | 2 | 95535;43479 | bgnbd_spend:cancellation;past_sales:cancellation;past_sales:non_product | 0.00 | 0.67 | 0.00 | 80 |
| 20261215 | 36 | 25 | 2 | 95535;43479 | bgnbd_spend:cancellation;past_sales:cancellation;past_sales:non_product;rfm:cancellation;rfm:non_product | 0.14 | 0.67 | 0.21 | 72 |
| 20261216 | 36 | 27 | 2 | 95535;43479 | bgnbd_spend:cancellation;past_sales:cancellation;past_sales:non_product;rfm:non_product | 0.00 | 0.78 | 0.16 | 68 |
| 20261217 | 28 | 21 | 1 | 95535 | bgnbd_spend:cancellation;rfm:non_product | 0.14 | 0.71 | 0.10 | 68 |
| 20261218 | 24 | 20 | 2 | 95535;43479 | bgnbd_spend:cancellation;past_sales:cancellation;past_sales:non_product | 0.00 | 0.67 | 0.00 | 80 |
| 20261219 | 24 | 20 | 2 | 95535;43479 | bgnbd_spend:cancellation;past_sales:cancellation;past_sales:non_product | 0.00 | 0.67 | 0.00 | 80 |
| 20261220 | 24 | 20 | 2 | 95535;43479 | bgnbd_spend:cancellation;past_sales:cancellation;past_sales:non_product | 0.00 | 0.67 | 0.02 | 80 |

## 동점 블록 (본 seed, BG/NBD×지출)

| scenario | score_95535 | same_score_as_95535 | boundary_score | boundary_tie_block | rank_95535 |
|---|---|---|---|---|---|
| all/exclude/none/keep | 4.2589 | 1 | 4.4425 | 2 | 4662 |
| delivered/exclude/none/keep | 4.4787 | 1 | 4.3694 | 1 | 4209 |

## 95535의 주문 (customer_unique_id 하나, 주문 ID는 순번으로 대체)

- 이 customer_unique_id에 묶인 customer_id 수: 5개, 주문 5건

| order_id | order_purchase_timestamp | order_status | items | products | sellers | price | period |
|---|---|---|---|---|---|---|---|
| order1 | 2017-10-22 11:29:22 | delivered | 1 | 1 | 1 | 56.00 | train |
| order2 | 2017-10-31 16:20:25 | delivered | 1 | 1 | 1 | 56.00 | train |
| order3 | 2018-02-23 14:34:34 | delivered | 1 | 1 | 1 | 71.10 | eval |
| order4 | 2018-06-14 11:35:32 | delivered | 1 | 1 | 1 | 1013.40 | eval |
| order5 | 2018-06-21 12:10:25 | delivered | 1 | 1 | 1 | 338.90 | eval |

