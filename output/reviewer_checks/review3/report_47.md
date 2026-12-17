# 외부 심사 3차 추가 분석 1·3·5·6·8 (결과 산출 뒤 추가, 탐색적·기술)

- 정의: etc/review3_analyses_definitions.md (적용 전 커밋 9671194). 큰 변화 = |포착률 변화| > 1%p.

## 1. 고유 교체 집계

| unit | pairs | moved_pairs | distinct_list_pairs | unique_transitions | events_pairs | events_list_pairs | events_transitions | events_peak_customers | peak_ids |
|---|---|---|---|---|---|---|---|---|---|
| main | 300 | 226 | 166 | 164 | 40 | 13 | 13 | 2 | 12415;17450 |
| w2009-12 | 300 | 226 | 166 | 165 | 40 | 13 | 13 | 2 | 12415;17450 |
| w2010-01 | 300 | 220 | 154 | 151 | 12 | 2 | 2 | 1 | 12415 |
| w2010-02 | 300 | 217 | 149 | 148 | 24 | 4 | 4 | 1 | 12415 |
| w2010-03 | 300 | 227 | 173 | 171 | 44 | 18 | 18 | 2 | 12415;17450 |
| w2010-04 | 300 | 224 | 170 | 168 | 12 | 2 | 2 | 1 | 12415 |
| w2010-05 | 300 | 228 | 174 | 171 | 28 | 12 | 12 | 1 | 12415 |
| w2010-06 | 300 | 222 | 156 | 156 | 0 | 0 | 0 | 0 |  |
| Olist | 300 | 213 | 150 | 146 | 16 | 16 | 14 | 1 | 95535 |

### 큰 변화가 있는 방법 × 규칙

| unit | method | rule | pairs | moved | transitions | events | event_transitions |
|---|---|---|---|---|---|---|---|
| main | bgnbd | cancellation | 24 | 16 | 2 | 16 | 2 |
| main | bgnbd | non_product | 12 | 12 | 2 | 12 | 2 |
| main | rfm | non_product | 12 | 12 | 9 | 12 | 9 |
| w2009-12 | bgnbd | cancellation | 24 | 16 | 2 | 16 | 2 |
| w2009-12 | bgnbd | non_product | 12 | 12 | 2 | 12 | 2 |
| w2009-12 | rfm | non_product | 12 | 12 | 9 | 12 | 9 |
| w2010-01 | bgnbd | non_product | 12 | 12 | 2 | 12 | 2 |
| w2010-02 | bgnbd | non_product | 12 | 12 | 2 | 12 | 2 |
| w2010-02 | purchase_days | non_product | 12 | 12 | 2 | 12 | 2 |
| w2010-03 | bgnbd | cancellation | 24 | 16 | 2 | 16 | 2 |
| w2010-03 | purchase_days | non_product | 12 | 12 | 2 | 12 | 2 |
| w2010-03 | rfm | cancellation | 24 | 24 | 22 | 16 | 14 |
| w2010-04 | purchase_days | non_product | 12 | 12 | 2 | 12 | 2 |
| w2010-05 | purchase_days | cancellation | 24 | 16 | 2 | 8 | 1 |
| w2010-05 | purchase_days | non_product | 12 | 12 | 2 | 8 | 1 |
| w2010-05 | rfm | non_product | 12 | 12 | 10 | 12 | 10 |
| Olist | bgnbd_spend | cancellation | 24 | 24 | 20 | 16 | 14 |

## 6. 사전 탐지 비교 기준 (예산 20%, recall)

one_method_posthoc = 큰 변화가 가장 많은 방법 하나의 쌍을 예산만큼 본 경우(결과를 본 사후 참고값).

| unit | scope | pairs | events | random | replacements | gross_train_pp | max_train_pp | max_train_per_method | one_method_posthoc | one_method_name |
|---|---|---|---|---|---|---|---|---|---|---|
| main | all | 300 | 40 | 0.20 | 0.07 | 0.57 | 1.00 | 0.60 | 0.70 | bgnbd |
| main | unique | 164 | 13 | 0.20 | 0.00 | 0.15 | 1.00 | 0.66 | 0.58 | rfm |
| w2009-12 | all | 300 | 40 | 0.20 | 0.07 | 0.55 | 1.00 | 0.60 | 0.70 | bgnbd |
| w2009-12 | unique | 165 | 13 | 0.20 | 0.00 | 0.15 | 1.00 | 0.66 | 0.59 | rfm |
| w2010-01 | all | 300 | 12 | 0.20 | 0.67 | 1.00 | 1.00 | 1.00 | 1.00 | bgnbd |
| w2010-01 | unique | 151 | 2 | 0.20 | 0.00 | 1.00 | 1.00 | 0.40 | 1.00 | bgnbd |
| w2010-02 | all | 300 | 24 | 0.20 | 0.36 | 1.00 | 1.00 | 1.00 | 0.50 | bgnbd |
| w2010-02 | unique | 148 | 4 | 0.20 | 0.00 | 1.00 | 1.00 | 0.40 | 0.50 | bgnbd |
| w2010-03 | all | 300 | 44 | 0.20 | 0.11 | 0.95 | 1.00 | 0.82 | 0.36 | bgnbd |
| w2010-03 | unique | 171 | 18 | 0.20 | 0.00 | 0.94 | 1.00 | 0.63 | 0.54 | rfm |
| w2010-04 | all | 300 | 12 | 0.20 | 0.00 | 1.00 | 1.00 | 1.00 | 1.00 | purchase_days |
| w2010-04 | unique | 168 | 2 | 0.20 | 0.00 | 1.00 | 1.00 | 0.40 | 1.00 | purchase_days |
| w2010-05 | all | 300 | 28 | 0.20 | 0.05 | 1.00 | 1.00 | 0.86 | 0.57 | purchase_days |
| w2010-05 | unique | 171 | 12 | 0.20 | 0.00 | 1.00 | 1.00 | 0.85 | 0.61 | rfm |
| w2010-06 | all | 300 | 0 | 0.20 | nan | nan | nan | nan | nan | nan |
| w2010-06 | unique | 156 | 0 | 0.20 | nan | nan | nan | nan | nan | nan |
| Olist | all | 300 | 16 | 0.20 | 0.50 | 0.50 | 0.00 | 0.00 | 1.00 | bgnbd_spend |
| Olist | unique | 146 | 14 | 0.20 | 0.00 | 0.00 | 0.00 | 0.00 | 0.52 | bgnbd_spend |

## 3. 핵심 고객 경로 (나머지 규칙은 기준 설정)

rank_b_params_fixed = BG/NBD 모수를 A 값으로 고정하고 특징만 B, rank_own_change_only = 이 고객 특징만 B(나머지·모수 A).

| item | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| unit | main | main | main | main | Olist |
| customer | 17450 | 12415 | 12415 | 17450 | 95535 |
| method | bgnbd | bgnbd | rfm | bgnbd | bgnbd_spend |
| rule | cancellation | non_product | non_product | non_product | cancellation |
| a | delete | include | include | include | all |
| b | match | exclude | exclude | exclude | delivered |
| k | 434 | 434 | 434 | 434 | 4372 |
| F_a | 4 | 7 | 7 | 3 | 2 |
| x_a | 3.000 | 6.000 | 6.000 | 2.000 | 1.000 |
| tx_a | 4.430 | 21.710 | 21.710 | 4.000 | 1.290 |
| T_a | 9.140 | 21.860 | 21.860 | 9.140 | 10.000 |
| recency_a | 33.000 | 1.000 | 1.000 | 36.000 | 61.000 |
| M_a | 50393.460 | 19543.840 | 19543.840 | 44068.380 | 112.000 |
| score_a | 10.098 | 10.932 | 15.000 | 7.546 | 4.259 |
| rank_a | 245 | 211 | 253 | 526 | 4662 |
| selected_a | True | True | True | False | False |
| F_b | 3 | 4 | 4 | 3 | 2 |
| x_b | 2.000 | 3.000 | 3.000 | 2.000 | 1.000 |
| tx_b | 4.000 | 21.710 | 21.710 | 4.000 | 1.290 |
| T_b | 9.140 | 21.860 | 21.860 | 9.140 | 10.000 |
| recency_b | 36.000 | 1.000 | 1.000 | 36.000 | 61.000 |
| M_b | 44068.380 | 19468.840 | 19468.840 | 44068.380 | 112.000 |
| score_b | 7.515 | 6.186 | 14.000 | 7.515 | 4.479 |
| rank_b | 523 | 748 | 559 | 523 | 4209 |
| selected_b | False | False | False | False | True |
| params_a | 0.9075;10.7;0.1527;97.02 | 0.9;10.62;0.2158;140 | nan | 0.9;10.62;0.2158;140 | 0.01478;7.378;1.955;0.3353 |
| params_b | 0.9096;10.77;0.166;110.1 | 0.9096;10.77;0.166;110.1 | nan | 0.9096;10.77;0.166;110.1 | 0.01494;7.611;2.073;0.3768 |
| rank_b_params_fixed | 523.000 | 750.000 | nan | 522.000 | 4503.000 |
| rank_own_change_only | 531.000 | 756.000 | nan | 526.000 | 4662.000 |
| train_pct | 99.680 | 99.100 | 99.100 | 99.680 | 63.360 |
| eval_pct | 99.950 | 99.930 | 99.930 | 99.950 | 100.000 |
| eval_share_pct | 2.860 | 1.880 | 1.880 | 2.860 | 1.560 |

## 5. 선정 상태가 갈리는 k 범위

| unit | customer | method | rule | rank_a | rank_b | k_from | k_to | pct_from | pct_to | share_of_1to30pct | k_main |
|---|---|---|---|---|---|---|---|---|---|---|---|
| main | 17450 | bgnbd | cancellation | 245 | 523 | 245 | 522 | 5.65 | 12.04 | 0.21 | 434 |
| main | 12415 | bgnbd | non_product | 211 | 748 | 211 | 747 | 4.87 | 17.24 | 0.41 | 434 |
| main | 12415 | rfm | non_product | 253 | 559 | 253 | 558 | 5.84 | 12.87 | 0.23 | 434 |
| main | 17450 | bgnbd | non_product | 526 | 523 | 523 | 525 | 12.07 | 12.11 | 0.00 | 434 |
| Olist | 95535 | bgnbd_spend | cancellation | 4662 | 4209 | 4209 | 4661 | 9.63 | 10.66 | 0.04 | 4372 |

## 8. 매출 집중

| unit | N | eval_zero_share | eval_top1 | eval_top5 | eval_top10 | train_top1 | train_top5 | train_top10 | gini_eval | spearman_train_eval |
|---|---|---|---|---|---|---|---|---|---|---|
| main | 4334 | 0.374 | 0.354 | 0.564 | 0.691 | 0.285 | 0.481 | 0.597 | 0.818 | 0.625 |
| Olist | 43713 | 0.985 | 0.907 | 1.000 | 1.000 | 0.120 | 0.300 | 0.422 | 0.992 | 0.005 |

