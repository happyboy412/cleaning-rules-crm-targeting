# 외부 점검 코드 실행 결과와 상위 고객 한 명씩 제외 (결과 산출 뒤 추가, 탐색적·기술 통계)

- 외부 코드 합성 자료 점검: Self-test passed using only synthetic transactions and temporary files.
- 외부 코드 실행: Wrote 300 one-rule comparisons and audit budgets to /mnt/attach/project-files/paper/202232044_임준형/output/reviewer_checks/audit/run
- 외부 코드 포착률 = 07 포착률(최대 차이 1.7e-08%p), 1위 제외 = 08 drop_top1 (차이 8.4e-15), 3·4위 제외 = 41 (a) (차이 2.2e-16)
- train_revenue = 기준 시나리오 학습기간 순매출(하나로 고정, 유효 구매일 없는 105명은 0), 다음 기간 = 평가기간 Y. 쌍 300개는 서로 독립이 아님 → 검정 없음.

## 1. 한 규칙만 다른 명단 쌍 300개

- 명단이 바뀐 쌍 226개 / 300, 교체 수 중앙 4명(최대 22명)
- |포착률 변화| > 1%p 쌍 40개, > 0.5%p 45개, > 2%p 16개
- 같은 교체 조합(방향 무시) 수: 164개

### 방법 × 바뀐 규칙

| method | changed_rule | pairs | moved_pairs | repl_med | repl_max | absd_max | gt1 | G_max |
|---|---|---|---|---|---|---|---|---|
| bgnbd | cancellation | 24 | 16 | 4.00 | 5 | 2.88 | 16 | 3.24 |
| bgnbd | cap | 12 | 0 | 0.00 | 0 | 0.00 | 0 | 0.00 |
| bgnbd | duplicates | 12 | 0 | 0.00 | 0 | 0.00 | 0 | 0.00 |
| bgnbd | non_product | 12 | 12 | 5.00 | 5 | 1.83 | 12 | 2.19 |
| bgnbd_spend | cancellation | 24 | 24 | 10.50 | 18 | 0.33 | 0 | 1.15 |
| bgnbd_spend | cap | 12 | 12 | 2.00 | 4 | 0.21 | 0 | 0.60 |
| bgnbd_spend | duplicates | 12 | 12 | 3.00 | 5 | 0.13 | 0 | 0.43 |
| bgnbd_spend | non_product | 12 | 12 | 6.50 | 12 | 0.57 | 0 | 0.77 |
| past_sales | cancellation | 24 | 24 | 8.50 | 22 | 0.70 | 0 | 1.54 |
| past_sales | cap | 12 | 12 | 1.00 | 2 | 0.11 | 0 | 0.18 |
| past_sales | duplicates | 12 | 11 | 2.00 | 4 | 0.13 | 0 | 0.36 |
| past_sales | non_product | 12 | 12 | 8.00 | 9 | 0.34 | 0 | 0.87 |
| purchase_days | cancellation | 24 | 16 | 3.00 | 4 | 0.08 | 0 | 0.18 |
| purchase_days | cap | 12 | 0 | 0.00 | 0 | 0.00 | 0 | 0.00 |
| purchase_days | duplicates | 12 | 0 | 0.00 | 0 | 0.00 | 0 | 0.00 |
| purchase_days | non_product | 12 | 12 | 4.00 | 4 | 0.30 | 0 | 0.39 |
| rfm | cancellation | 24 | 24 | 4.50 | 6 | 0.14 | 0 | 0.58 |
| rfm | cap | 12 | 7 | 1.00 | 1 | 0.06 | 0 | 0.15 |
| rfm | duplicates | 12 | 8 | 1.00 | 2 | 0.07 | 0 | 0.17 |
| rfm | non_product | 12 | 12 | 5.00 | 6 | 1.88 | 12 | 2.45 |

### |변화| > 1%p 쌍

| method | changed_rule | cancellation_a | non_product_a | cap_a | duplicates_a | cancellation_b | non_product_b | cap_b | duplicates_b | replacements | delta_pp | gross_next_pp | max_share_of_g | offset_fraction | gross_train_pp | max_train_pp |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| bgnbd | cancellation | delete | include | none | keep | match | include | none | keep | 5 | -2.88 | 3.18 | 0.90 | 0.09 | 0.95 | 0.54 |
| bgnbd | cancellation | delete | include | none | drop | match | include | none | drop | 5 | -2.88 | 3.18 | 0.90 | 0.09 | 0.95 | 0.54 |
| bgnbd | cancellation | delete | include | cap | keep | match | include | cap | keep | 5 | -2.88 | 3.18 | 0.90 | 0.09 | 0.95 | 0.54 |
| bgnbd | cancellation | delete | include | cap | drop | match | include | cap | drop | 5 | -2.88 | 3.18 | 0.90 | 0.09 | 0.95 | 0.54 |
| bgnbd | cancellation | delete | exclude | cap | drop | match | exclude | cap | drop | 4 | -2.77 | 3.24 | 0.88 | 0.14 | 0.90 | 0.54 |
| bgnbd | cancellation | delete | exclude | cap | keep | match | exclude | cap | keep | 4 | -2.77 | 3.24 | 0.88 | 0.14 | 0.90 | 0.54 |
| bgnbd | cancellation | delete | exclude | none | keep | match | exclude | none | keep | 4 | -2.77 | 3.24 | 0.88 | 0.14 | 0.90 | 0.54 |
| bgnbd | cancellation | delete | exclude | none | drop | match | exclude | none | drop | 4 | -2.77 | 3.24 | 0.88 | 0.14 | 0.90 | 0.54 |
| bgnbd | non_product | match | exclude | cap | drop | match | include | cap | drop | 4 | 1.72 | 2.19 | 0.86 | 0.21 | 0.51 | 0.24 |
| bgnbd | non_product | match | exclude | cap | keep | match | include | cap | keep | 4 | 1.72 | 2.19 | 0.86 | 0.21 | 0.51 | 0.24 |
| bgnbd | non_product | match | exclude | none | keep | match | include | none | keep | 4 | 1.72 | 2.19 | 0.86 | 0.21 | 0.51 | 0.24 |
| bgnbd | non_product | match | exclude | none | drop | match | include | none | drop | 4 | 1.72 | 2.19 | 0.86 | 0.21 | 0.51 | 0.24 |
| rfm | non_product | signed | exclude | none | drop | signed | include | none | drop | 6 | 1.79 | 2.45 | 0.77 | 0.27 | 0.79 | 0.24 |
| rfm | non_product | signed | exclude | cap | keep | signed | include | cap | keep | 6 | 1.81 | 2.42 | 0.78 | 0.25 | 0.81 | 0.24 |
| rfm | non_product | signed | exclude | none | keep | signed | include | none | keep | 6 | 1.81 | 2.42 | 0.78 | 0.25 | 0.81 | 0.24 |
| rfm | non_product | delete | exclude | none | keep | delete | include | none | keep | 5 | 1.83 | 2.33 | 0.81 | 0.22 | 0.67 | 0.24 |
| bgnbd | non_product | signed | exclude | cap | keep | signed | include | cap | keep | 5 | 1.83 | 2.13 | 0.88 | 0.14 | 0.56 | 0.24 |
| bgnbd | non_product | signed | exclude | none | drop | signed | include | none | drop | 5 | 1.83 | 2.13 | 0.88 | 0.14 | 0.56 | 0.24 |
| bgnbd | non_product | delete | exclude | none | drop | delete | include | none | drop | 5 | 1.83 | 2.13 | 0.88 | 0.14 | 0.56 | 0.24 |
| bgnbd | non_product | signed | exclude | cap | drop | signed | include | cap | drop | 5 | 1.83 | 2.13 | 0.88 | 0.14 | 0.56 | 0.24 |
| bgnbd | non_product | signed | exclude | none | keep | signed | include | none | keep | 5 | 1.83 | 2.13 | 0.88 | 0.14 | 0.56 | 0.24 |
| bgnbd | non_product | delete | exclude | none | keep | delete | include | none | keep | 5 | 1.83 | 2.13 | 0.88 | 0.14 | 0.56 | 0.24 |
| bgnbd | non_product | delete | exclude | cap | drop | delete | include | cap | drop | 5 | 1.83 | 2.13 | 0.88 | 0.14 | 0.56 | 0.24 |
| bgnbd | non_product | delete | exclude | cap | keep | delete | include | cap | keep | 5 | 1.83 | 2.13 | 0.88 | 0.14 | 0.56 | 0.24 |
| rfm | non_product | delete | exclude | none | drop | delete | include | none | drop | 5 | 1.84 | 2.31 | 0.81 | 0.20 | 0.73 | 0.24 |
| rfm | non_product | delete | exclude | cap | keep | delete | include | cap | keep | 5 | 1.84 | 2.31 | 0.81 | 0.20 | 0.73 | 0.24 |
| rfm | non_product | delete | exclude | cap | drop | delete | include | cap | drop | 5 | 1.85 | 2.31 | 0.81 | 0.20 | 0.69 | 0.24 |
| rfm | non_product | signed | exclude | cap | drop | signed | include | cap | drop | 5 | 1.85 | 2.30 | 0.82 | 0.20 | 0.68 | 0.24 |
| rfm | non_product | match | exclude | cap | drop | match | include | cap | drop | 3 | 1.87 | 2.07 | 0.91 | 0.10 | 0.45 | 0.24 |
| rfm | non_product | match | exclude | none | drop | match | include | none | drop | 3 | 1.88 | 2.06 | 0.91 | 0.09 | 0.60 | 0.24 |
| rfm | non_product | match | exclude | none | keep | match | include | none | keep | 3 | 1.88 | 2.06 | 0.91 | 0.09 | 0.60 | 0.24 |
| rfm | non_product | match | exclude | cap | keep | match | include | cap | keep | 3 | 1.88 | 2.06 | 0.91 | 0.09 | 0.45 | 0.24 |
| bgnbd | cancellation | match | exclude | none | drop | signed | exclude | none | drop | 4 | 2.77 | 3.24 | 0.88 | 0.14 | 0.90 | 0.54 |
| bgnbd | cancellation | match | exclude | none | keep | signed | exclude | none | keep | 4 | 2.77 | 3.24 | 0.88 | 0.14 | 0.90 | 0.54 |
| bgnbd | cancellation | match | exclude | cap | drop | signed | exclude | cap | drop | 4 | 2.77 | 3.24 | 0.88 | 0.14 | 0.90 | 0.54 |
| bgnbd | cancellation | match | exclude | cap | keep | signed | exclude | cap | keep | 4 | 2.77 | 3.24 | 0.88 | 0.14 | 0.90 | 0.54 |
| bgnbd | cancellation | match | include | cap | drop | signed | include | cap | drop | 5 | 2.88 | 3.18 | 0.90 | 0.09 | 0.95 | 0.54 |
| bgnbd | cancellation | match | include | cap | keep | signed | include | cap | keep | 5 | 2.88 | 3.18 | 0.90 | 0.09 | 0.95 | 0.54 |
| bgnbd | cancellation | match | include | none | drop | signed | include | none | drop | 5 | 2.88 | 3.18 | 0.90 | 0.09 | 0.95 | 0.54 |
| bgnbd | cancellation | match | include | none | keep | signed | include | none | keep | 5 | 2.88 | 3.18 | 0.90 | 0.09 | 0.95 | 0.54 |

- 교체 수와 |포착률 변화|의 스피어만 상관(300쌍, 기술 통계): 0.83
- 교체 4명 이하인데 |변화| > 1%p인 쌍 16개, 교체 10명 이상인데 |변화| < 0.5%p인 쌍 27개

## 2. 학습기간 정보로 큰 변화 쌍을 미리 찾을 수 있나 (외부 코드 budgets.csv)

점수: replacements = 교체 수, gross_train_pp = 교체 고객 학습기간 매출 합 비중, max_train_pp = 교체 고객 중 최대 학습기간 매출 비중. recall = 정렬 상위 10%·20% 안에 든 |변화| > 1%p 쌍의 비율(무작위 정렬 기대값 = 0.10·0.20).

| scope | method | budget_pct | score | pairs | events_gt_1pp | event_recall | abs_delta_covered_fraction |
|---|---|---|---|---|---|---|---|
| all |  | 10 | replacements | 300 | 40 | 0.00 | 0.08 |
| all |  | 10 | gross_train_pp | 300 | 40 | 0.20 | 0.26 |
| all |  | 10 | max_train_pp | 300 | 40 | 0.40 | 0.43 |
| all |  | 20 | replacements | 300 | 40 | 0.07 | 0.16 |
| all |  | 20 | gross_train_pp | 300 | 40 | 0.57 | 0.62 |
| all |  | 20 | max_train_pp | 300 | 40 | 1.00 | 0.83 |
| method | bgnbd | 10 | replacements | 60 | 28 | 0.21 | 0.21 |
| method | bgnbd | 10 | gross_train_pp | 60 | 28 | 0.21 | 0.26 |
| method | bgnbd | 10 | max_train_pp | 60 | 28 | 0.21 | 0.25 |
| method | bgnbd | 20 | replacements | 60 | 28 | 0.43 | 0.42 |
| method | bgnbd | 20 | gross_train_pp | 60 | 28 | 0.43 | 0.51 |
| method | bgnbd | 20 | max_train_pp | 60 | 28 | 0.43 | 0.51 |
| method | bgnbd_spend | 10 | replacements | 60 | 0 |  | 0.15 |
| method | bgnbd_spend | 10 | gross_train_pp | 60 | 0 |  | 0.13 |
| method | bgnbd_spend | 10 | max_train_pp | 60 | 0 |  | 0.07 |
| method | bgnbd_spend | 20 | replacements | 60 | 0 |  | 0.35 |
| method | bgnbd_spend | 20 | gross_train_pp | 60 | 0 |  | 0.31 |
| method | bgnbd_spend | 20 | max_train_pp | 60 | 0 |  | 0.15 |
| method | past_sales | 10 | replacements | 60 | 0 |  | 0.34 |
| method | past_sales | 10 | gross_train_pp | 60 | 0 |  | 0.34 |
| method | past_sales | 10 | max_train_pp | 60 | 0 |  | 0.20 |
| method | past_sales | 20 | replacements | 60 | 0 |  | 0.55 |
| method | past_sales | 20 | gross_train_pp | 60 | 0 |  | 0.51 |
| method | past_sales | 20 | max_train_pp | 60 | 0 |  | 0.36 |
| method | purchase_days | 10 | replacements | 60 | 0 |  | 0.29 |
| method | purchase_days | 10 | gross_train_pp | 60 | 0 |  | 0.45 |
| method | purchase_days | 10 | max_train_pp | 60 | 0 |  | 0.41 |
| method | purchase_days | 20 | replacements | 60 | 0 |  | 0.58 |
| method | purchase_days | 20 | gross_train_pp | 60 | 0 |  | 0.82 |
| method | purchase_days | 20 | max_train_pp | 60 | 0 |  | 0.82 |
| method | rfm | 10 | replacements | 60 | 12 | 0.19 | 0.18 |
| method | rfm | 10 | gross_train_pp | 60 | 12 | 0.50 | 0.45 |
| method | rfm | 10 | max_train_pp | 60 | 12 | 0.50 | 0.46 |
| method | rfm | 20 | replacements | 60 | 12 | 0.39 | 0.38 |
| method | rfm | 20 | gross_train_pp | 60 | 12 | 0.83 | 0.77 |
| method | rfm | 20 | max_train_pp | 60 | 12 | 1.00 | 0.92 |

### 같은 교체 조합을 한 번만 센 경우 (unique_budgets.csv, 전체 범위만)

| budget_pct | score | pairs | events_gt_1pp | event_recall | abs_delta_covered_fraction |
|---|---|---|---|---|---|
| 10 | replacements | 164 | 13 | 0.00 | 0.12 |
| 10 | gross_train_pp | 164 | 13 | 0.00 | 0.11 |
| 10 | max_train_pp | 164 | 13 | 0.15 | 0.19 |
| 20 | replacements | 164 | 13 | 0.00 | 0.22 |
| 20 | gross_train_pp | 164 | 13 | 0.15 | 0.33 |
| 20 | max_train_pp | 164 | 13 | 1.00 | 0.66 |

### 기준 0.5·1·2%p (전체 300쌍, recall_gross_next_pp = 사후 정보 G로 정렬한 상한 참고값)

| threshold_pp | budget_pct | pairs | events | recall_replacements | recall_gross_train_pp | recall_max_train_pp | recall_gross_next_pp |
|---|---|---|---|---|---|---|---|
| 0.50 | 10.00 | 300.00 | 45.00 | 0.11 | 0.27 | 0.39 | 0.67 |
| 0.50 | 20.00 | 300.00 | 45.00 | 0.17 | 0.62 | 0.93 | 0.98 |
| 1.00 | 10.00 | 300.00 | 40.00 | 0.00 | 0.20 | 0.40 | 0.75 |
| 1.00 | 20.00 | 300.00 | 40.00 | 0.07 | 0.57 | 1.00 | 1.00 |
| 2.00 | 10.00 | 300.00 | 16.00 | 0.00 | 0.50 | 1.00 | 1.00 |
| 2.00 | 20.00 | 300.00 | 16.00 | 0.00 | 1.00 | 1.00 | 1.00 |

## 3. 평가기간 매출 상위 1~50위 고객을 한 명씩 제외 (점추정, %p)

평가기간 Y로 고른 고객이므로 선정 시점에 쓸 수 있는 정책이 아니라 결과를 본 영향 진단임.

| rank | customer_id | Y | Y_share_pct | train_revenue | lists_containing_of_120 |
|---|---|---|---|---|---|
| 1.0 | 14646.0 | 267050.0 | 4.1 | 244144.2 | 120.0 |
| 2.0 | 18102.0 | 248171.8 | 3.8 | 318751.3 | 120.0 |
| 3.0 | 17450.0 | 188173.1 | 2.9 | 44068.4 | 64.0 |
| 4.0 | 12415.0 | 123638.2 | 1.9 | 19468.8 | 72.0 |
| 5.0 | 14911.0 | 122233.6 | 1.9 | 129858.9 | 120.0 |
| 6.0 | 14156.0 | 113863.5 | 1.7 | 184113.3 | 120.0 |
| 7.0 | 17511.0 | 80914.0 | 1.2 | 80583.7 | 120.0 |
| 8.0 | 16684.0 | 60518.1 | 0.9 | 75604.1 | 120.0 |
| 9.0 | 13694.0 | 59926.6 | 0.9 | 127169.0 | 120.0 |
| 10.0 | 15311.0 | 58408.9 | 0.9 | 52542.3 | 120.0 |
| 11.0 | 16029.0 | 58193.8 | 0.9 | 36696.8 | 96.0 |
| 12.0 | 13089.0 | 52703.7 | 0.8 | 52652.2 | 120.0 |
| 13.0 | 14298.0 | 50889.7 | 0.8 | 39626.9 | 120.0 |
| 14.0 | 17949.0 | 50422.4 | 0.8 | 45841.6 | 120.0 |
| 15.0 | 14088.0 | 50415.5 | 0.8 | 13316.1 | 48.0 |
| 16.0 | 15061.0 | 50335.3 | 0.8 | 70731.8 | 120.0 |
| 17.0 | 15769.0 | 48419.7 | 0.7 | 32359.8 | 120.0 |
| 18.0 | 17841.0 | 37819.2 | 0.6 | 27767.0 | 120.0 |
| 19.0 | 13798.0 | 34703.2 | 0.5 | 36881.6 | 120.0 |
| 20.0 | 16422.0 | 34468.1 | 0.5 | 25819.2 | 120.0 |
| 21.0 | 15838.0 | 33643.1 | 0.5 | 39386.6 | 120.0 |
| 22.0 | 12931.0 | 33596.6 | 0.5 | 37611.2 | 120.0 |
| 23.0 | 17404.0 | 31363.8 | 0.5 | 15656.8 | 48.0 |
| 24.0 | 16013.0 | 30830.7 | 0.5 | 18468.2 | 120.0 |
| 25.0 | 12748.0 | 29561.3 | 0.4 | 17241.5 | 120.0 |
| 26.0 | 13081.0 | 28075.3 | 0.4 | 28000.9 | 120.0 |
| 27.0 | 14680.0 | 27057.7 | 0.4 | 26189.1 | 120.0 |
| 28.0 | 13408.0 | 26518.0 | 0.4 | 21864.6 | 120.0 |
| 29.0 | 17389.0 | 25810.5 | 0.4 | 23598.9 | 120.0 |
| 30.0 | 13777.0 | 23276.1 | 0.4 | 23558.8 | 120.0 |
| 31.0 | 17857.0 | 22668.9 | 0.3 | 468.0 | 0.0 |
| 32.0 | 17381.0 | 19964.3 | 0.3 | 16123.0 | 120.0 |
| 33.0 | 15039.0 | 19786.4 | 0.3 | 19345.0 | 120.0 |
| 34.0 | 17675.0 | 18856.0 | 0.3 | 17051.9 | 120.0 |
| 35.0 | 12731.0 | 18660.4 | 0.3 | 6879.8 | 48.0 |
| 36.0 | 16210.0 | 17476.9 | 0.3 | 12512.8 | 96.0 |
| 37.0 | 15159.0 | 16738.9 | 0.3 | 3475.7 | 52.0 |
| 38.0 | 17428.0 | 16698.0 | 0.3 | 13817.5 | 120.0 |
| 39.0 | 12921.0 | 16433.1 | 0.2 | 17735.4 | 120.0 |
| 40.0 | 13881.0 | 16420.4 | 0.2 | 27403.0 | 120.0 |
| 41.0 | 12678.0 | 16291.3 | 0.2 | 15873.9 | 84.0 |
| 42.0 | 13767.0 | 16059.7 | 0.2 | 16550.6 | 120.0 |
| 43.0 | 17677.0 | 15517.0 | 0.2 | 18203.3 | 120.0 |
| 44.0 | 16839.0 | 14676.7 | 0.2 | 5058.2 | 120.0 |
| 45.0 | 15189.0 | 14612.3 | 0.2 | 1299.0 | 24.0 |
| 46.0 | 15513.0 | 14520.1 | 0.2 | 11499.0 | 96.0 |
| 47.0 | 12471.0 | 14395.9 | 0.2 | 17038.3 | 120.0 |
| 48.0 | 14031.0 | 14193.7 | 0.2 | 21549.5 | 120.0 |
| 49.0 | 14866.0 | 14161.0 | 0.2 | 6346.6 | 72.0 |
| 50.0 | 16705.0 | 13729.0 | 0.2 | 28707.0 | 96.0 |

### 주 분석에서 |효과| > 1%p인 4개 효과

| analysis | bgnbd S2 include→exclude | bgnbd S1 delete→match | bgnbd S1 signed→match | rfm S2 include→exclude |
|---|---|---|---|---|
| main | -1.80 | -2.83 | -2.83 | -1.84 |
| rank1 | -1.87 | -2.95 | -2.95 | -1.92 |
| rank2 | -1.86 | -2.94 | -2.94 | -1.91 |
| rank3 | -1.84 | 0.01 | 0.01 | -1.90 |
| rank4 | 0.06 | -2.87 | -2.87 | -0.01 |
| rank5 | -1.82 | -2.88 | -2.88 | -1.88 |
| rank6 | -1.82 | -2.88 | -2.88 | -1.88 |
| rank7 | -1.81 | -2.86 | -2.86 | -1.87 |
| rank8 | -1.81 | -2.85 | -2.85 | -1.86 |
| rank9 | -1.81 | -2.85 | -2.85 | -1.86 |
| rank10 | -1.81 | -2.85 | -2.85 | -1.86 |
| rank11 | -1.81 | -2.85 | -2.85 | -1.86 |
| rank12 | -1.80 | -2.85 | -2.85 | -1.86 |
| rank13 | -1.80 | -2.85 | -2.85 | -1.86 |
| rank14 | -1.80 | -2.85 | -2.85 | -1.85 |
| rank15 | -1.81 | -2.85 | -2.85 | -1.86 |
| rank16 | -1.80 | -2.85 | -2.85 | -1.86 |
| rank17 | -1.80 | -2.85 | -2.85 | -1.86 |
| rank18 | -1.80 | -2.84 | -2.84 | -1.86 |
| rank19 | -1.80 | -2.84 | -2.84 | -1.85 |
| rank20 | -1.80 | -2.84 | -2.84 | -1.85 |
| rank21 | -1.80 | -2.84 | -2.84 | -1.85 |
| rank22 | -1.80 | -2.84 | -2.84 | -1.85 |
| rank23 | -1.80 | -2.84 | -2.84 | -1.85 |
| rank24 | -1.80 | -2.84 | -2.84 | -1.85 |
| rank25 | -1.80 | -2.84 | -2.84 | -1.85 |
| rank26 | -1.80 | -2.84 | -2.84 | -1.85 |
| rank27 | -1.80 | -2.84 | -2.84 | -1.85 |
| rank28 | -1.80 | -2.84 | -2.84 | -1.85 |
| rank29 | -1.80 | -2.84 | -2.84 | -1.85 |
| rank30 | -1.80 | -2.84 | -2.84 | -1.85 |
| rank31 | -1.80 | -2.84 | -2.84 | -1.85 |
| rank32 | -1.79 | -2.83 | -2.83 | -1.85 |
| rank33 | -1.79 | -2.83 | -2.83 | -1.85 |
| rank34 | -1.79 | -2.83 | -2.83 | -1.85 |
| rank35 | -1.80 | -2.83 | -2.83 | -1.85 |
| rank36 | -1.79 | -2.83 | -2.83 | -1.85 |
| rank37 | -1.79 | -2.83 | -2.83 | -1.85 |
| rank38 | -1.79 | -2.83 | -2.83 | -1.85 |
| rank39 | -1.79 | -2.83 | -2.83 | -1.85 |
| rank40 | -1.79 | -2.83 | -2.83 | -1.85 |
| rank41 | -1.80 | -2.83 | -2.83 | -1.85 |
| rank42 | -1.79 | -2.83 | -2.83 | -1.85 |
| rank43 | -1.79 | -2.83 | -2.83 | -1.84 |
| rank44 | -1.79 | -2.83 | -2.83 | -1.85 |
| rank45 | -1.79 | -2.83 | -2.83 | -1.86 |
| rank46 | -1.79 | -2.83 | -2.83 | -1.85 |
| rank47 | -1.79 | -2.83 | -2.83 | -1.85 |
| rank48 | -1.79 | -2.83 | -2.83 | -1.85 |
| rank49 | -1.79 | -2.83 | -2.83 | -1.85 |
| rank50 | -1.79 | -2.83 | -2.83 | -1.85 |

### 분석별 ±1%p 안 효과 수(30개 중, 점추정)

| analysis | n_within_1pp | max_abs |
|---|---|---|
| main | 26 | 2.83 |
| rank1 | 26 | 2.95 |
| rank2 | 26 | 2.94 |
| rank3 | 28 | 1.90 |
| rank4 | 28 | 2.87 |
| rank5 | 26 | 2.88 |
| rank6 | 26 | 2.88 |
| rank7 | 26 | 2.86 |
| rank8 | 26 | 2.85 |
| rank9 | 26 | 2.85 |
| rank10 | 26 | 2.85 |
| rank11 | 26 | 2.85 |
| rank12 | 26 | 2.85 |
| rank13 | 26 | 2.85 |
| rank14 | 26 | 2.85 |
| rank15 | 26 | 2.85 |
| rank16 | 26 | 2.85 |
| rank17 | 26 | 2.85 |
| rank18 | 26 | 2.84 |
| rank19 | 26 | 2.84 |
| rank20 | 26 | 2.84 |
| rank21 | 26 | 2.84 |
| rank22 | 26 | 2.84 |
| rank23 | 26 | 2.84 |
| rank24 | 26 | 2.84 |
| rank25 | 26 | 2.84 |
| rank26 | 26 | 2.84 |
| rank27 | 26 | 2.84 |
| rank28 | 26 | 2.84 |
| rank29 | 26 | 2.84 |
| rank30 | 26 | 2.84 |
| rank31 | 26 | 2.84 |
| rank32 | 26 | 2.83 |
| rank33 | 26 | 2.83 |
| rank34 | 26 | 2.83 |
| rank35 | 26 | 2.83 |
| rank36 | 26 | 2.83 |
| rank37 | 26 | 2.83 |
| rank38 | 26 | 2.83 |
| rank39 | 26 | 2.83 |
| rank40 | 26 | 2.83 |
| rank41 | 26 | 2.83 |
| rank42 | 26 | 2.83 |
| rank43 | 26 | 2.83 |
| rank44 | 26 | 2.83 |
| rank45 | 26 | 2.83 |
| rank46 | 26 | 2.83 |
| rank47 | 26 | 2.83 |
| rank48 | 26 | 2.83 |
| rank49 | 26 | 2.83 |
| rank50 | 26 | 2.83 |

- 한 명 제외로 효과 하나가 가장 크게 움직인 폭: 2.83%p (rank3), 2%p 넘게 움직인 제외: rank3
