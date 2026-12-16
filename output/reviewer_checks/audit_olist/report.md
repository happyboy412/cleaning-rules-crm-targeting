# 위험 쌍 사전 탐지·300쌍 분해의 Olist 재현 (결과 산출 뒤 추가, 탐색적·기술 통계)

- 정의·판정 기준: etc/risk_audit_definitions.md (적용 전 커밋 214dd33). 포착률이 18(olist_metrics.csv)과 같음 확인.
- 외부 코드 실행: Wrote 300 one-rule comparisons and audit budgets to /mnt/attach/project-files/paper/202232044_임준형/output/reviewer_checks/audit_olist/run
- 쌍은 서로 독립이 아니므로 검정 없음. recall 무작위 기대 = 0.10·0.20.

| N | k | eval_buyers | train_negative_set_to_0 | next_negative_set_to_0 | capture_check_maxdiff |
|---|---|---|---|---|---|
| 43713.00 | 4372.00 | 667.00 | 0.00 | 0.00 | 0.00 |

## 1. 판정 (주 점수 max_train_pp, 예산 20%, |변화| > 1%p, 큰 변화 쌍 3개 이상일 때만)

| scope | verdict | events | recall_max_train_pp | recall_replacements |
|---|---|---|---|---|
| all | 재현 안 됨 | 16 | 0.00 | 0.50 |
| unique | 재현 안 됨 | 14 | 0.00 | 0.00 |

## 2. 사전 탐지 recall

| unit | scope | threshold_pp | budget_pct | pairs | events | recall_replacements | recall_gross_train_pp | recall_max_train_pp |
|---|---|---|---|---|---|---|---|---|
| Olist | all | 0.50 | 10 | 300 | 44 | 0.32 | 0.32 | 0.00 |
| Olist | all | 0.50 | 20 | 300 | 44 | 0.73 | 0.73 | 0.00 |
| Olist | unique | 0.50 | 10 | 146 | 35 | 0.23 | 0.23 | 0.00 |
| Olist | unique | 0.50 | 20 | 146 | 35 | 0.38 | 0.38 | 0.19 |
| Olist | all | 1.00 | 10 | 300 | 16 | 0.00 | 0.00 | 0.00 |
| Olist | all | 1.00 | 20 | 300 | 16 | 0.50 | 0.50 | 0.00 |
| Olist | unique | 1.00 | 10 | 146 | 14 | 0.00 | 0.00 | 0.00 |
| Olist | unique | 1.00 | 20 | 146 | 14 | 0.00 | 0.00 | 0.00 |
| Olist | all | 2.00 | 10 | 300 | 8 | 0.00 | 0.00 | 0.00 |
| Olist | all | 2.00 | 20 | 300 | 8 | 0.50 | 0.50 | 0.00 |
| Olist | unique | 2.00 | 10 | 146 | 8 | 0.00 | 0.00 | 0.00 |
| Olist | unique | 2.00 | 20 | 146 | 8 | 0.00 | 0.00 | 0.00 |

## 3. 300쌍 분해

| unit | pairs | moved_pairs | events_gt_0.5pp | events_gt_1pp | events_gt_2pp | spearman_repl_absdelta | small_swap_gt1pp(<=4) | big_swap_lt0.5pp(>=10) | events_median_max_share_of_g | events_distinct_peak_customers | events_share_top2_peaks | top2_peak_customers |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Olist | 300 | 213 | 44 | 16 | 8 | 0.89 | 0 | 112 | 0.63 | 1 | 1.00 | 95535 |

### 방법 × 바뀐 규칙

| method | changed_rule | pairs | moved | repl_med | absd_max | gt1 |
|---|---|---|---|---|---|---|
| bgnbd | cancellation | 24 | 24 | 82.00 | 0.31 | 0 |
| bgnbd | cap | 12 | 0 | 0.00 | 0.00 | 0 |
| bgnbd | duplicates | 12 | 0 | 0.00 | 0.00 | 0 |
| bgnbd | non_product | 12 | 0 | 0.00 | 0.00 | 0 |
| bgnbd_spend | cancellation | 24 | 24 | 116.00 | 2.11 | 16 |
| bgnbd_spend | cap | 12 | 12 | 2.50 | 0.00 | 0 |
| bgnbd_spend | duplicates | 12 | 12 | 3.00 | 0.00 | 0 |
| bgnbd_spend | non_product | 12 | 12 | 231.50 | 0.40 | 0 |
| past_sales | cancellation | 24 | 24 | 126.00 | 0.96 | 0 |
| past_sales | cap | 12 | 6 | 0.50 | 0.00 | 0 |
| past_sales | duplicates | 12 | 12 | 3.00 | 0.00 | 0 |
| past_sales | non_product | 12 | 12 | 250.50 | 0.76 | 0 |
| purchase_days | cancellation | 24 | 24 | 108.00 | 0.43 | 0 |
| purchase_days | cap | 12 | 0 | 0.00 | 0.00 | 0 |
| purchase_days | duplicates | 12 | 0 | 0.00 | 0.00 | 0 |
| purchase_days | non_product | 12 | 0 | 0.00 | 0.00 | 0 |
| rfm | cancellation | 24 | 24 | 111.00 | 0.24 | 0 |
| rfm | cap | 12 | 3 | 0.00 | 0.00 | 0 |
| rfm | duplicates | 12 | 12 | 2.00 | 0.00 | 0 |
| rfm | non_product | 12 | 12 | 191.50 | 0.88 | 0 |

