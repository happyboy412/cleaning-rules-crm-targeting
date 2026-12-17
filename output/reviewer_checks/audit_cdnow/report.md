# CDNOW 명단 쌍 분해·무작위 교체 비교 (결과 산출 뒤 추가, 탐색적·기술, D47)

- 기준: etc/cdnow_audit_definitions.md (커밋 469eed3). U = 23,570, k = 2,357, 18 포착률과 최대 차이 5.6e-17. 평가 매출 음수 고객 0명(0으로).
- 적용 규칙 S3 수량 상한·S4 중복만, 쌍 20개, 명단이 바뀐 쌍 6개, 고유 교체 조합 3개.
- |변화| > 0.5 / 1 / 2%p 쌍: 0 / 0 / 0. 최대 |변화| 0.061%p.
- 무작위 교체: 바뀐 조합 3개 중 실제가 무작위 95% 분위를 넘는 조합 0개.

## 쌍 20개

| method | changed_rule | cap_a | duplicates_a | cap_b | duplicates_b | replacements | transition_id | delta_pp | max_share_of_g | max_train_pp |
|---|---|---|---|---|---|---|---|---|---|---|
| bgnbd | duplicates | cap | drop | cap | keep | 0 | 0 | 0.000 | nan | 0.000 |
| bgnbd | cap | cap | drop | none | drop | 0 | 0 | 0.000 | nan | 0.000 |
| bgnbd | cap | cap | keep | none | keep | 0 | 0 | 0.000 | nan | 0.000 |
| bgnbd | duplicates | none | drop | none | keep | 0 | 0 | 0.000 | nan | 0.000 |
| bgnbd_spend | duplicates | cap | drop | cap | keep | 4 | 1 | -0.061 | 0.663 | 0.008 |
| bgnbd_spend | cap | cap | drop | none | drop | 0 | 0 | 0.000 | nan | 0.000 |
| bgnbd_spend | cap | cap | keep | none | keep | 0 | 0 | 0.000 | nan | 0.000 |
| bgnbd_spend | duplicates | none | drop | none | keep | 4 | 1 | -0.061 | 0.663 | 0.008 |
| past_sales | duplicates | cap | drop | cap | keep | 5 | 2 | 0.021 | 0.585 | 0.010 |
| past_sales | cap | cap | drop | none | drop | 0 | 0 | 0.000 | nan | 0.000 |
| past_sales | cap | cap | keep | none | keep | 0 | 0 | 0.000 | nan | 0.000 |
| past_sales | duplicates | none | drop | none | keep | 5 | 2 | 0.021 | 0.585 | 0.010 |
| purchase_days | duplicates | cap | drop | cap | keep | 0 | 0 | 0.000 | nan | 0.000 |
| purchase_days | cap | cap | drop | none | drop | 0 | 0 | 0.000 | nan | 0.000 |
| purchase_days | cap | cap | keep | none | keep | 0 | 0 | 0.000 | nan | 0.000 |
| purchase_days | duplicates | none | drop | none | keep | 0 | 0 | 0.000 | nan | 0.000 |
| rfm | duplicates | cap | drop | cap | keep | 3 | 3 | 0.019 | 0.556 | 0.010 |
| rfm | cap | cap | drop | none | drop | 0 | 0 | 0.000 | nan | 0.000 |
| rfm | cap | cap | keep | none | keep | 0 | 0 | 0.000 | nan | 0.000 |
| rfm | duplicates | none | drop | none | keep | 3 | 3 | 0.019 | 0.556 | 0.010 |

## 무작위 교체 (바뀐 조합)

| transition_id | method | rule | replacements | leaver_rank_band | entrant_rank_band | pool_in | pool_out | actual_abs_delta | event | rand_median | rand_q95 | p_upper | rand_p_gt1 | actual_H |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | bgnbd_spend | duplicates | 4 | 2354-2357 | 2401-2988 | 4 | 588 | 0.061 | False | 0.052 | 0.075 | 0.304 | 0.000 | 0.663 |
| 2 | past_sales | duplicates | 5 | 2353-2357 | 2468-3109 | 5 | 642 | 0.021 | False | 0.016 | 0.084 | 0.392 | 0.000 | 0.585 |
| 3 | rfm | duplicates | 3 | 406-2357 | 2706-4069 | 1952 | 1364 | 0.019 | False | 0.032 | 0.162 | 0.666 | 0.000 | 0.556 |

## 세 자료 비교 표 (output/reviewer_checks/cross_dataset_table.csv)

| unit | rules_applied | pairs | moved_pairs | unique_transitions | events_gt_1pp | event_unique_transitions | peak_customers | events_above_random_q95 | moved_above_random_q95 | max_abs_delta_pp | recall_max_train_20pct |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 영국 주 기간 | 4 | 300 | 226 | 164 | 40 | 13 | 2 | 13/13 | 31/164 | 2.88 | 1.00 |
| Olist | 4 | 300 | 213 | 146 | 16 | 14 | 1 | 0/14 | 0/146 | 2.11 | 0.00 |
| CDNOW | 2 | 20 | 6 | 3 | 0 | 0 | 0 | 0/0 | 0/3 | 0.06 | 판정 불가 |
