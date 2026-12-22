# 외부 심사 5차 대응 점검 (결과 산출 뒤 추가, 기술 분석)

- 정의: etc/review5_definitions.md (적용 전 커밋 c4afac6). D = 100·Σd·Y/T(%p), R = D − 100·d_j·Y_j/T, 큰 변화 |D| > 1.

## R5-0 잔차 상한 |R| ≤ s(1−H)/H (비음수 Y)

s = 최대 교체 고객 Y/T(%), H = 그 고객 Y / 교체 고객 Y 합. 상한 < 1이면 '잔차 ≤ 1'은 s·H만으로 따라 나온다.

| unit | large | large_s_max | large_H_min | large_bound_max | large_bound_lt1 | large_absR_max | all_n | all_bound_ge1 | all_absR_gt1 | all_absR_max |
|---|---|---|---|---|---|---|---|---|---|---|
| main | 13 | 2.860 | 0.767 | 0.570 | 13/13 | 0.155 | 164 | 7 | 0 | 0.474 |
| Olist | 14 | 1.556 | 0.534 | 1.355 | 6/14 | 0.555 | 146 | 23 | 0 | 0.826 |

## R5-1 무작위 교체에도 최대 기여 제거

기준별로 |D*| > 1인 추출만 모아(유효 수 ≥ 20인 교체만) Pr(|R*| ≤ 1), |R*| 중앙값, 실제 |R|의 조건부 분위(= Pr(|R*| ≤ |R_실제|)). 실제 |R|이 무작위보다 작을수록 분위가 0에 가깝다. q95는 code/52와 일치 확인(assert).

| unit | benchmark | large | with_ge20_big_draws | big_draws_range | p_R_le1_range | p_R_le1_median | R_median_range | actual_absR_max | actual_R_pct_range |
|---|---|---|---|---|---|---|---|---|---|
| main | orig | 13 | 13 | 27-179 | 0.98-1.00 | 0.993 | 0.05-0.21 | 0.155 | 0.00-0.53 |
| main | rev | 13 | 12 | 15-240 | 0.98-1.00 | 0.992 | 0.06-0.33 | 0.155 | 0.00-0.78 |
| main | fix_orig | 13 | 13 | 30-157 | 0.96-1.00 | 1.000 | 0.06-0.20 | 0.155 | 0.00-0.63 |
| main | fix_rev | 13 | 13 | 34-157 | 0.95-1.00 | 1.000 | 0.05-0.16 | 0.155 | 0.00-0.83 |
| Olist | orig | 14 | 14 | 501-764 | 0.95-1.00 | 0.983 | 0.14-0.36 | 0.555 | 0.29-0.79 |
| Olist | rev | 14 | 14 | 548-801 | 0.97-1.00 | 0.994 | 0.19-0.32 | 0.555 | 0.32-0.86 |
| Olist | fix_orig | 14 | 14 | 127-213 | 0.95-1.00 | 0.973 | 0.23-0.40 | 0.555 | 0.17-0.77 |
| Olist | fix_rev | 14 | 14 | 124-278 | 0.92-1.00 | 0.991 | 0.24-0.45 | 0.555 | 0.20-0.74 |

### 교체별

| unit | transition_id | method | rule | replacements | actual_absD | actual_absR | orig_n_gt1 | orig_p_R_le1 | orig_actual_R_pct | rev_n_gt1 | rev_p_R_le1 | rev_actual_R_pct | fix_orig_n_gt1 | fix_orig_p_R_le1 | fix_orig_actual_R_pct | fix_rev_n_gt1 | fix_rev_p_R_le1 | fix_rev_actual_R_pct |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| main | 1 | bgnbd | non_product | 5 | 1.83 | 0.05 | 27 | 1.00 | 0.37 | 130 | 0.99 | 0.41 | 46 | 1.00 | 0.39 | 54 | 1.00 | 0.33 |
| main | 2 | bgnbd | cancellation | 4 | 2.77 | 0.09 | 52 | 1.00 | 0.37 | 15 | nan | nan | 30 | 1.00 | 0.63 | 43 | 1.00 | 0.44 |
| main | 3 | bgnbd | cancellation | 5 | 2.88 | 0.02 | 96 | 0.98 | 0.21 | 30 | 1.00 | 0.17 | 54 | 1.00 | 0.13 | 34 | 1.00 | 0.24 |
| main | 4 | bgnbd | non_product | 4 | 1.72 | 0.16 | 51 | 1.00 | 0.53 | 58 | 1.00 | 0.78 | 34 | 1.00 | 0.59 | 46 | 1.00 | 0.83 |
| main | 127 | rfm | non_product | 5 | 1.85 | 0.03 | 179 | 0.98 | 0.11 | 88 | 1.00 | 0.06 | 113 | 0.99 | 0.17 | 98 | 1.00 | 0.11 |
| main | 131 | rfm | non_product | 5 | 1.84 | 0.04 | 175 | 0.99 | 0.10 | 123 | 0.98 | 0.07 | 123 | 0.99 | 0.12 | 120 | 0.99 | 0.17 |
| main | 136 | rfm | non_product | 5 | 1.83 | 0.05 | 172 | 0.99 | 0.14 | 122 | 0.98 | 0.11 | 118 | 1.00 | 0.21 | 112 | 0.99 | 0.17 |
| main | 147 | rfm | non_product | 3 | 1.87 | 0.01 | 112 | 0.98 | 0.05 | 118 | 0.99 | 0.10 | 71 | 1.00 | 0.10 | 52 | 1.00 | 0.19 |
| main | 149 | rfm | non_product | 3 | 1.88 | 0.00 | 60 | 1.00 | 0.00 | 123 | 1.00 | 0.00 | 67 | 0.99 | 0.00 | 65 | 1.00 | 0.00 |
| main | 151 | rfm | non_product | 3 | 1.88 | 0.00 | 56 | 1.00 | 0.00 | 144 | 1.00 | 0.00 | 57 | 1.00 | 0.02 | 65 | 1.00 | 0.02 |
| main | 160 | rfm | non_product | 5 | 1.85 | 0.03 | 125 | 0.98 | 0.12 | 175 | 0.98 | 0.06 | 119 | 0.99 | 0.08 | 130 | 0.95 | 0.09 |
| main | 161 | rfm | non_product | 6 | 1.81 | 0.07 | 135 | 0.99 | 0.24 | 240 | 0.98 | 0.12 | 143 | 0.99 | 0.26 | 151 | 0.98 | 0.26 |
| main | 163 | rfm | non_product | 6 | 1.79 | 0.08 | 147 | 0.98 | 0.18 | 203 | 0.98 | 0.07 | 157 | 0.96 | 0.20 | 157 | 0.99 | 0.34 |
| Olist | 7 | bgnbd_spend | cancellation | 155 | 2.11 | 0.55 | 738 | 0.96 | 0.75 | 624 | 1.00 | 0.86 | 199 | 0.98 | 0.76 | 251 | 0.95 | 0.63 |
| Olist | 11 | bgnbd_spend | cancellation | 155 | 2.11 | 0.55 | 703 | 0.98 | 0.79 | 659 | 1.00 | 0.85 | 197 | 0.97 | 0.77 | 278 | 0.94 | 0.69 |
| Olist | 15 | bgnbd_spend | cancellation | 155 | 2.11 | 0.55 | 709 | 0.96 | 0.78 | 613 | 0.99 | 0.84 | 208 | 0.97 | 0.73 | 251 | 0.93 | 0.66 |
| Olist | 17 | bgnbd_spend | cancellation | 155 | 2.11 | 0.55 | 674 | 0.95 | 0.75 | 635 | 0.99 | 0.85 | 201 | 1.00 | 0.75 | 258 | 0.92 | 0.64 |
| Olist | 21 | bgnbd_spend | cancellation | 151 | 1.41 | 0.14 | 542 | 0.98 | 0.31 | 688 | 1.00 | 0.38 | 181 | 0.99 | 0.25 | 205 | 0.97 | 0.20 |
| Olist | 24 | bgnbd_spend | cancellation | 151 | 1.41 | 0.14 | 507 | 0.98 | 0.33 | 686 | 1.00 | 0.38 | 177 | 0.99 | 0.22 | 191 | 0.99 | 0.22 |
| Olist | 27 | bgnbd_spend | cancellation | 151 | 1.41 | 0.14 | 501 | 0.98 | 0.29 | 640 | 1.00 | 0.38 | 213 | 0.98 | 0.17 | 206 | 0.98 | 0.28 |
| Olist | 32 | bgnbd_spend | cancellation | 118 | 2.00 | 0.44 | 729 | 0.99 | 0.66 | 797 | 0.98 | 0.66 | 177 | 0.95 | 0.65 | 126 | 0.99 | 0.68 |
| Olist | 35 | bgnbd_spend | cancellation | 118 | 2.00 | 0.44 | 764 | 0.99 | 0.70 | 801 | 0.98 | 0.66 | 181 | 0.96 | 0.57 | 139 | 1.00 | 0.68 |
| Olist | 38 | bgnbd_spend | cancellation | 118 | 2.00 | 0.44 | 763 | 0.99 | 0.69 | 758 | 0.97 | 0.63 | 154 | 0.97 | 0.60 | 134 | 1.00 | 0.74 |
| Olist | 40 | bgnbd_spend | cancellation | 118 | 2.00 | 0.44 | 722 | 0.98 | 0.66 | 789 | 0.97 | 0.65 | 163 | 0.96 | 0.56 | 136 | 1.00 | 0.73 |
| Olist | 43 | bgnbd_spend | cancellation | 114 | 1.41 | 0.14 | 628 | 1.00 | 0.46 | 578 | 0.98 | 0.39 | 127 | 0.99 | 0.31 | 124 | 0.99 | 0.29 |
| Olist | 45 | bgnbd_spend | cancellation | 114 | 1.41 | 0.14 | 618 | 1.00 | 0.48 | 549 | 1.00 | 0.32 | 130 | 0.99 | 0.32 | 137 | 1.00 | 0.30 |
| Olist | 47 | bgnbd_spend | cancellation | 114 | 1.41 | 0.14 | 626 | 1.00 | 0.50 | 548 | 1.00 | 0.36 | 131 | 0.97 | 0.32 | 130 | 1.00 | 0.31 |

### 유일성: 실제 큰 교체에서 고객 한 명씩 기여를 뺐을 때 |R| ≤ 1이 되는 고객 수

| unit | transition_id | method | rule | replacements | D_signed | R_signed | max_customer | side | n_customers_whose_removal_gives_le1 | n_swapped |
|---|---|---|---|---|---|---|---|---|---|---|
| main | 1 | bgnbd | non_product | 5 | 1.833 | -0.046 | 12415 | entrant | 1 | 10 |
| main | 2 | bgnbd | cancellation | 4 | -2.772 | 0.088 | 17450 | leaver | 1 | 8 |
| main | 3 | bgnbd | cancellation | 5 | -2.881 | -0.021 | 17450 | leaver | 1 | 10 |
| main | 4 | bgnbd | non_product | 4 | 1.724 | -0.155 | 12415 | entrant | 1 | 8 |
| main | 127 | rfm | non_product | 5 | 1.846 | -0.034 | 12415 | entrant | 1 | 10 |
| main | 131 | rfm | non_product | 5 | 1.843 | -0.036 | 12415 | entrant | 1 | 10 |
| main | 136 | rfm | non_product | 5 | 1.827 | -0.052 | 12415 | entrant | 1 | 10 |
| main | 147 | rfm | non_product | 3 | 1.867 | -0.012 | 12415 | entrant | 1 | 6 |
| main | 149 | rfm | non_product | 3 | 1.879 | 0.000 | 12415 | entrant | 1 | 6 |
| main | 151 | rfm | non_product | 3 | 1.877 | -0.002 | 12415 | entrant | 1 | 6 |
| main | 160 | rfm | non_product | 5 | 1.853 | -0.026 | 12415 | entrant | 1 | 10 |
| main | 161 | rfm | non_product | 6 | 1.806 | -0.073 | 12415 | entrant | 1 | 12 |
| main | 163 | rfm | non_product | 6 | 1.794 | -0.085 | 12415 | entrant | 1 | 12 |
| Olist | 7 | bgnbd_spend | cancellation | 155 | 2.110 | 0.555 | 95535 | entrant | 1 | 310 |
| Olist | 11 | bgnbd_spend | cancellation | 155 | 2.110 | 0.555 | 95535 | entrant | 1 | 310 |
| Olist | 15 | bgnbd_spend | cancellation | 155 | 2.110 | 0.555 | 95535 | entrant | 1 | 310 |
| Olist | 17 | bgnbd_spend | cancellation | 155 | 2.110 | 0.555 | 95535 | entrant | 1 | 310 |
| Olist | 21 | bgnbd_spend | cancellation | 151 | 1.413 | -0.143 | 95535 | entrant | 1 | 302 |
| Olist | 24 | bgnbd_spend | cancellation | 151 | 1.413 | -0.143 | 95535 | entrant | 1 | 302 |
| Olist | 27 | bgnbd_spend | cancellation | 151 | 1.413 | -0.143 | 95535 | entrant | 1 | 302 |
| Olist | 32 | bgnbd_spend | cancellation | 118 | -2.000 | -0.444 | 95535 | leaver | 1 | 236 |
| Olist | 35 | bgnbd_spend | cancellation | 118 | -2.000 | -0.444 | 95535 | leaver | 1 | 236 |
| Olist | 38 | bgnbd_spend | cancellation | 118 | -2.000 | -0.444 | 95535 | leaver | 1 | 236 |
| Olist | 40 | bgnbd_spend | cancellation | 118 | -2.000 | -0.444 | 95535 | leaver | 1 | 236 |
| Olist | 43 | bgnbd_spend | cancellation | 114 | -1.413 | 0.143 | 95535 | leaver | 1 | 228 |
| Olist | 45 | bgnbd_spend | cancellation | 114 | -1.413 | 0.143 | 95535 | leaver | 1 | 228 |
| Olist | 47 | bgnbd_spend | cancellation | 114 | -1.413 | 0.143 | 95535 | leaver | 1 | 228 |

## R5-3 동등성·Holm 전체 표

- 부트스트랩 유효 반복 1989회. 항상 0 = 설계상 2 + 관찰된 0 4. p₀ = min{1, 2·min(꼬리)/n}. eq_ci90 = 90% 구간이 ±δ 안(원시 TOST와 같은 판정이어야 함). eq_holm_cp_upper = 꼬리 확률 대신 95% Clopper–Pearson 상한으로 Holm.

| family | family_size | margin | eq_raw | eq_ci90 | eq_ci95 | eq_holm | eq_holm_cp_upper | excl0_raw | excl0_holm |
|---|---|---|---|---|---|---|---|---|---|
| 30 | 30 | 0 | 23 | 23 | 23 | 15 | 10 | 2 | 0 |
| 30 | 30 | 1 | 26 | 26 | 26 | 26 | 26 | 2 | 0 |
| 30 | 30 | 2 | 26 | 26 | 26 | 26 | 26 | 2 | 0 |
| 28 | 28 | 0 | 23 | 23 | 23 | 15 | 10 | 2 | 0 |
| 28 | 28 | 1 | 26 | 26 | 26 | 26 | 26 | 2 | 0 |
| 28 | 28 | 2 | 26 | 26 | 26 | 26 | 26 | 2 | 0 |
| 24 | 24 | 0 | 23 | 23 | 23 | 15 | 10 | 2 | 0 |
| 24 | 24 | 1 | 26 | 26 | 26 | 26 | 26 | 2 | 0 |
| 24 | 24 | 2 | 26 | 26 | 26 | 26 | 26 | 2 | 0 |

### 효과별 (Holm 30개 묶음)

| method | rule | always_zero | boot_mean | ci90_lo | ci90_hi | ci95_lo | ci95_hi | n_le_m0.5 | n_ge_p0.5 | p_tost_0.5 | p_tost_0.5_holm30 | n_le_m1 | n_ge_p1 | p_tost_1 | p_tost_1_holm30 | n_le_m2 | n_ge_p2 | p_tost_2 | p_tost_2_holm30 | p0 | p0_holm30 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| bgnbd | S2 include→exclude | False | -1.677 | -5.271 | 0.194 | -5.745 | 0.251 | 1228 | 7 | 0.617 | 1.000 | 1222 | 2 | 0.614 | 1.000 | 595 | 2 | 0.299 | 0.897 | 0.614 | 1.000 |
| bgnbd_spend | S2 include→exclude | False | 0.203 | 0.001 | 0.358 | -0.034 | 0.411 | 1 | 14 | 0.007 | 0.099 | 0 | 2 | 0.001 | 0.009 | 0 | 2 | 0.001 | 0.008 | 0.096 | 1.000 |
| past_sales | S2 include→exclude | False | 0.169 | -0.026 | 0.428 | -0.067 | 0.497 | 0 | 50 | 0.025 | 0.226 | 0 | 0 | 0.000 | 0.000 | 0 | 0 | 0.000 | 0.000 | 0.157 | 1.000 |
| purchase_days | S2 include→exclude | False | -0.195 | -0.652 | 0.151 | -0.745 | 0.277 | 222 | 8 | 0.112 | 0.670 | 8 | 0 | 0.004 | 0.024 | 2 | 0 | 0.001 | 0.008 | 0.458 | 1.000 |
| rfm | S2 include→exclude | False | -1.277 | -3.504 | 0.102 | -3.885 | 0.133 | 1224 | 1 | 0.615 | 1.000 | 1224 | 0 | 0.615 | 1.000 | 285 | 0 | 0.143 | 0.573 | 0.512 | 1.000 |
| bgnbd | S3 none→cap | True | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0 | 0 | 0.000 | 0.000 | 0 | 0 | 0.000 | 0.000 | 0 | 0 | 0.000 | 0.000 | 1.000 | 1.000 |
| bgnbd_spend | S3 none→cap | False | -0.078 | -0.245 | 0.022 | -0.285 | 0.035 | 1 | 0 | 0.001 | 0.010 | 0 | 0 | 0.000 | 0.000 | 0 | 0 | 0.000 | 0.000 | 0.402 | 1.000 |
| past_sales | S3 none→cap | False | 0.061 | -0.000 | 0.166 | -0.002 | 0.200 | 0 | 0 | 0.000 | 0.000 | 0 | 0 | 0.000 | 0.000 | 0 | 0 | 0.000 | 0.000 | 0.276 | 1.000 |
| purchase_days | S3 none→cap | True | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0 | 0 | 0.000 | 0.000 | 0 | 0 | 0.000 | 0.000 | 0 | 0 | 0.000 | 0.000 | 1.000 | 1.000 |
| rfm | S3 none→cap | False | -0.013 | -0.047 | 0.003 | -0.061 | 0.005 | 0 | 0 | 0.000 | 0.000 | 0 | 0 | 0.000 | 0.000 | 0 | 0 | 0.000 | 0.000 | 0.407 | 1.000 |
| bgnbd | S4 keep→drop | True | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0 | 0 | 0.000 | 0.000 | 0 | 0 | 0.000 | 0.000 | 0 | 0 | 0.000 | 0.000 | 1.000 | 1.000 |
| bgnbd_spend | S4 keep→drop | False | 0.031 | -0.033 | 0.118 | -0.046 | 0.146 | 0 | 0 | 0.000 | 0.000 | 0 | 0 | 0.000 | 0.000 | 0 | 0 | 0.000 | 0.000 | 0.500 | 1.000 |
| past_sales | S4 keep→drop | False | 0.047 | -0.018 | 0.140 | -0.031 | 0.173 | 0 | 0 | 0.000 | 0.000 | 0 | 0 | 0.000 | 0.000 | 0 | 0 | 0.000 | 0.000 | 0.282 | 1.000 |
| purchase_days | S4 keep→drop | True | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0 | 0 | 0.000 | 0.000 | 0 | 0 | 0.000 | 0.000 | 0 | 0 | 0.000 | 0.000 | 1.000 | 1.000 |
| rfm | S4 keep→drop | False | -0.013 | -0.063 | 0.032 | -0.083 | 0.049 | 1 | 0 | 0.001 | 0.010 | 0 | 0 | 0.000 | 0.000 | 0 | 0 | 0.000 | 0.000 | 0.570 | 1.000 |
| bgnbd | S1 delete→match | False | -2.812 | -8.169 | 0.147 | -9.395 | 0.199 | 1292 | 2 | 0.650 | 1.000 | 1292 | 2 | 0.650 | 1.000 | 1292 | 2 | 0.650 | 1.000 | 0.437 | 1.000 |
| bgnbd_spend | S1 delete→match | False | 0.127 | -0.178 | 0.360 | -0.227 | 0.420 | 1 | 22 | 0.011 | 0.122 | 0 | 2 | 0.001 | 0.009 | 0 | 2 | 0.001 | 0.008 | 0.496 | 1.000 |
| past_sales | S1 delete→match | False | 0.251 | 0.049 | 0.509 | 0.024 | 0.584 | 0 | 112 | 0.056 | 0.394 | 0 | 0 | 0.000 | 0.000 | 0 | 0 | 0.000 | 0.000 | 0.033 | 0.965 |
| purchase_days | S1 delete→match | False | 0.077 | -0.043 | 0.346 | -0.055 | 0.487 | 0 | 45 | 0.023 | 0.226 | 0 | 1 | 0.001 | 0.006 | 0 | 0 | 0.000 | 0.000 | 0.487 | 1.000 |
| rfm | S1 delete→match | False | -0.042 | -0.169 | 0.105 | -0.196 | 0.165 | 1 | 1 | 0.001 | 0.010 | 0 | 0 | 0.000 | 0.000 | 0 | 0 | 0.000 | 0.000 | 0.494 | 1.000 |
| bgnbd | S1 signed→match | False | -2.812 | -8.169 | 0.147 | -9.395 | 0.199 | 1292 | 2 | 0.650 | 1.000 | 1292 | 2 | 0.650 | 1.000 | 1292 | 2 | 0.650 | 1.000 | 0.437 | 1.000 |
| bgnbd_spend | S1 signed→match | False | 0.013 | -0.124 | 0.069 | -0.157 | 0.089 | 0 | 2 | 0.001 | 0.017 | 0 | 2 | 0.001 | 0.009 | 0 | 2 | 0.001 | 0.008 | 0.884 | 1.000 |
| past_sales | S1 signed→match | False | -0.120 | -0.337 | 0.073 | -0.407 | 0.112 | 18 | 0 | 0.009 | 0.118 | 0 | 0 | 0.000 | 0.000 | 0 | 0 | 0.000 | 0.000 | 0.302 | 1.000 |
| purchase_days | S1 signed→match | False | 0.077 | -0.043 | 0.346 | -0.055 | 0.487 | 0 | 45 | 0.023 | 0.226 | 0 | 1 | 0.001 | 0.006 | 0 | 0 | 0.000 | 0.000 | 0.487 | 1.000 |
| rfm | S1 signed→match | False | 0.088 | -0.026 | 0.226 | -0.044 | 0.257 | 0 | 2 | 0.001 | 0.017 | 0 | 0 | 0.000 | 0.000 | 0 | 0 | 0.000 | 0.000 | 0.216 | 1.000 |
| bgnbd | S1 delete→signed | True | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0 | 0 | 0.000 | 0.000 | 0 | 0 | 0.000 | 0.000 | 0 | 0 | 0.000 | 0.000 | 1.000 | 1.000 |
| bgnbd_spend | S1 delete→signed | False | 0.114 | -0.159 | 0.379 | -0.220 | 0.425 | 1 | 18 | 0.009 | 0.118 | 0 | 0 | 0.000 | 0.000 | 0 | 0 | 0.000 | 0.000 | 0.460 | 1.000 |
| past_sales | S1 delete→signed | False | 0.371 | 0.075 | 0.718 | 0.027 | 0.792 | 0 | 455 | 0.229 | 1.000 | 0 | 10 | 0.005 | 0.025 | 0 | 0 | 0.000 | 0.000 | 0.032 | 0.965 |
| purchase_days | S1 delete→signed | True | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0 | 0 | 0.000 | 0.000 | 0 | 0 | 0.000 | 0.000 | 0 | 0 | 0.000 | 0.000 | 1.000 | 1.000 |
| rfm | S1 delete→signed | False | -0.131 | -0.282 | 0.009 | -0.323 | 0.043 | 10 | 1 | 0.005 | 0.075 | 0 | 0 | 0.000 | 0.000 | 0 | 0 | 0.000 | 0.000 | 0.114 | 1.000 |

### Holm 30 통과 여유가 3건 이하인 효과

| margin | method | rule | holm_rank | threshold | tail | max_tail_to_pass | slack |
|---|---|---|---|---|---|---|---|
| 0.5000 | bgnbd | S3 none→cap | 1 | 0.0017 | 0 | 3 | 3 |
| 0.5000 | past_sales | S3 none→cap | 2 | 0.0017 | 0 | 3 | 3 |
| 0.5000 | purchase_days | S3 none→cap | 3 | 0.0018 | 0 | 3 | 3 |
| 0.5000 | rfm | S3 none→cap | 4 | 0.0019 | 0 | 3 | 3 |
| 0.5000 | bgnbd | S4 keep→drop | 5 | 0.0019 | 0 | 3 | 3 |
| 0.5000 | bgnbd_spend | S4 keep→drop | 6 | 0.0020 | 0 | 3 | 3 |
| 0.5000 | bgnbd_spend | S3 none→cap | 11 | 0.0025 | 1 | 4 | 3 |
| 0.5000 | bgnbd_spend | S1 signed→match | 14 | 0.0029 | 2 | 5 | 3 |
| 1.0000 | past_sales | S2 include→exclude | 1 | 0.0017 | 0 | 3 | 3 |
| 1.0000 | bgnbd | S3 none→cap | 2 | 0.0017 | 0 | 3 | 3 |
| 1.0000 | bgnbd_spend | S3 none→cap | 3 | 0.0018 | 0 | 3 | 3 |
| 1.0000 | past_sales | S3 none→cap | 4 | 0.0019 | 0 | 3 | 3 |
| 1.0000 | purchase_days | S3 none→cap | 5 | 0.0019 | 0 | 3 | 3 |
| 1.0000 | rfm | S3 none→cap | 6 | 0.0020 | 0 | 3 | 3 |
| 2.0000 | past_sales | S2 include→exclude | 1 | 0.0017 | 0 | 3 | 3 |
| 2.0000 | bgnbd | S3 none→cap | 2 | 0.0017 | 0 | 3 | 3 |
| 2.0000 | bgnbd_spend | S3 none→cap | 3 | 0.0018 | 0 | 3 | 3 |
| 2.0000 | past_sales | S3 none→cap | 4 | 0.0019 | 0 | 3 | 3 |
| 2.0000 | purchase_days | S3 none→cap | 5 | 0.0019 | 0 | 3 | 3 |
| 2.0000 | rfm | S3 none→cap | 6 | 0.0020 | 0 | 3 | 3 |

## R5-4 표 7 재현

### 방법별 20% (행 'Largest training revenue (20% within each method)')

| unit | scope | hits | events | recall |
|---|---|---|---|---|
| Olist | all | 0.000 | 16 | 0.000 |
| Olist | unique | 0.000 | 14 | 0.000 |
| main | all | 24.000 | 40 | 0.600 |
| main | unique | 8.600 | 13 | 0.662 |

### 'All pairs of one method': 20% 예산을 한 방법에 몰아줄 때(쌍 수 > 예산이면 균등 분수) 가장 높은 방법

| unit | scope | method | pairs | slots | events | hits | recall_contrib |
|---|---|---|---|---|---|---|---|
| Olist | all | bgnbd_spend | 60 | 60.000 | 16 | 16.000 | 1.000 |
| main | all | bgnbd | 60 | 60.000 | 28 | 28.000 | 0.700 |
| main | unique | rfm | 39 | 32.800 | 9 | 7.569 | 0.582 |
| Olist | unique | bgnbd_spend | 56 | 29.200 | 14 | 7.300 | 0.521 |

### 방법별 상세

| unit | scope | row | method | pairs | slots | events | hits | total_events | recall_contrib |
|---|---|---|---|---|---|---|---|---|---|
| main | all | per_method_20pct | bgnbd | 60 | 12.00 | 28 | 12.00 | 40 | 0.30 |
| main | all | one_method_budget20 | bgnbd | 60 | 60.00 | 28 | 28.00 | 40 | 0.70 |
| main | all | per_method_20pct | bgnbd_spend | 60 | 12.00 | 0 | 0.00 | 40 | 0.00 |
| main | all | one_method_budget20 | bgnbd_spend | 60 | 60.00 | 0 | 0.00 | 40 | 0.00 |
| main | all | per_method_20pct | past_sales | 60 | 12.00 | 0 | 0.00 | 40 | 0.00 |
| main | all | one_method_budget20 | past_sales | 60 | 60.00 | 0 | 0.00 | 40 | 0.00 |
| main | all | per_method_20pct | purchase_days | 60 | 12.00 | 0 | 0.00 | 40 | 0.00 |
| main | all | one_method_budget20 | purchase_days | 60 | 60.00 | 0 | 0.00 | 40 | 0.00 |
| main | all | per_method_20pct | rfm | 60 | 12.00 | 12 | 12.00 | 40 | 0.30 |
| main | all | one_method_budget20 | rfm | 60 | 60.00 | 12 | 12.00 | 40 | 0.30 |
| main | unique | per_method_20pct | bgnbd | 4 | 0.80 | 4 | 0.80 | 13 | 0.06 |
| main | unique | one_method_budget20 | bgnbd | 4 | 32.80 | 4 | 4.00 | 13 | 0.31 |
| main | unique | per_method_20pct | bgnbd_spend | 59 | 11.80 | 0 | 0.00 | 13 | 0.00 |
| main | unique | one_method_budget20 | bgnbd_spend | 59 | 32.80 | 0 | 0.00 | 13 | 0.00 |
| main | unique | per_method_20pct | past_sales | 58 | 11.60 | 0 | 0.00 | 13 | 0.00 |
| main | unique | one_method_budget20 | past_sales | 58 | 32.80 | 0 | 0.00 | 13 | 0.00 |
| main | unique | per_method_20pct | purchase_days | 4 | 0.80 | 0 | 0.00 | 13 | 0.00 |
| main | unique | one_method_budget20 | purchase_days | 4 | 32.80 | 0 | 0.00 | 13 | 0.00 |
| main | unique | per_method_20pct | rfm | 39 | 7.80 | 9 | 7.80 | 13 | 0.60 |
| main | unique | one_method_budget20 | rfm | 39 | 32.80 | 9 | 7.57 | 13 | 0.58 |
| Olist | all | per_method_20pct | bgnbd | 60 | 12.00 | 0 | 0.00 | 16 | 0.00 |
| Olist | all | one_method_budget20 | bgnbd | 60 | 60.00 | 0 | 0.00 | 16 | 0.00 |
| Olist | all | per_method_20pct | bgnbd_spend | 60 | 12.00 | 16 | 0.00 | 16 | 0.00 |
| Olist | all | one_method_budget20 | bgnbd_spend | 60 | 60.00 | 16 | 16.00 | 16 | 1.00 |
| Olist | all | per_method_20pct | past_sales | 60 | 12.00 | 0 | 0.00 | 16 | 0.00 |
| Olist | all | one_method_budget20 | past_sales | 60 | 60.00 | 0 | 0.00 | 16 | 0.00 |
| Olist | all | per_method_20pct | purchase_days | 60 | 12.00 | 0 | 0.00 | 16 | 0.00 |
| Olist | all | one_method_budget20 | purchase_days | 60 | 60.00 | 0 | 0.00 | 16 | 0.00 |
| Olist | all | per_method_20pct | rfm | 60 | 12.00 | 0 | 0.00 | 16 | 0.00 |
| Olist | all | one_method_budget20 | rfm | 60 | 60.00 | 0 | 0.00 | 16 | 0.00 |
| Olist | unique | per_method_20pct | bgnbd | 3 | 0.60 | 0 | 0.00 | 14 | 0.00 |
| Olist | unique | one_method_budget20 | bgnbd | 3 | 29.20 | 0 | 0.00 | 14 | 0.00 |
| Olist | unique | per_method_20pct | bgnbd_spend | 56 | 11.20 | 14 | 0.00 | 14 | 0.00 |
| Olist | unique | one_method_budget20 | bgnbd_spend | 56 | 29.20 | 14 | 7.30 | 14 | 0.52 |
| Olist | unique | per_method_20pct | past_sales | 45 | 9.00 | 0 | 0.00 | 14 | 0.00 |
| Olist | unique | one_method_budget20 | past_sales | 45 | 29.20 | 0 | 0.00 | 14 | 0.00 |
| Olist | unique | per_method_20pct | purchase_days | 3 | 0.60 | 0 | 0.00 | 14 | 0.00 |
| Olist | unique | one_method_budget20 | purchase_days | 3 | 29.20 | 0 | 0.00 | 14 | 0.00 |
| Olist | unique | per_method_20pct | rfm | 39 | 7.80 | 0 | 0.00 | 14 | 0.00 |
| Olist | unique | one_method_budget20 | rfm | 39 | 29.20 | 0 | 0.00 | 14 | 0.00 |
