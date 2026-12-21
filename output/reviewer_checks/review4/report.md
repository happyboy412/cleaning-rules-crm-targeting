# 외부 심사 4차 대응 추가 점검 (결과 산출 뒤 추가, 탐색적·기술)

- 정의: etc/review4_analyses_definitions.md (적용 전 커밋 9645f6b). 큰 변화 = |ΔC| > 1%p. 무작위 2,000회.

## R4-1 무작위 교체 기준: 방향·순위대

orig = code/48(대표 쌍 a 명단 기준, 실제 교체 고객 순위 범위), rev = 반대 방향(b 명단 기준), fix = 선정선 양쪽 고정 폭 w = ceil(0.05·|U|) 순위대. exceed = 실제 |ΔC| > 무작위 95% 분위. large_fixed_side = 큰 변화 중 한쪽 후보 수가 교체 인원과 같아 추출이 고정된 수.

| unit | benchmark | large_exceed | all_exceed | rest_exceed | large_fixed_side | large_q95_range |
|---|---|---|---|---|---|---|
| main | orig | 13/13 | 31/164 | 18/151 | 4 | 0.15-1.57 |
| main | rev | 11/13 | 24/164 | 13/151 | 6 | 0.19-1.98 |
| main | fix_orig | 13/13 | 16/164 | 3/151 | 0 | 0.30-1.64 |
| main | fix_rev | 12/13 | 14/164 | 2/151 | 0 | 0.34-1.88 |
| main | all four | 10/13 | 10/164 | 0/151 |  |  |
| Olist | orig | 0/14 | 0/146 | 0/132 | 0 | 1.76-2.24 |
| Olist | rev | 4/14 | 6/146 | 2/132 | 0 | 1.76-2.26 |
| Olist | fix_orig | 14/14 | 16/146 | 2/132 | 0 | 1.19-1.42 |
| Olist | fix_rev | 12/14 | 14/146 | 2/132 | 0 | 1.14-1.69 |
| Olist | all four | 0/14 | 0/146 | 0/132 |  |  |

### 큰 변화 교체별

| unit | transition_id | method | rule | replacements | actual_abs_delta | orig_band | orig_pool_in | orig_pool_out | orig_q95 | rev_band | rev_pool_in | rev_pool_out | rev_q95 | fix_orig_q95 | fix_rev_q95 | exceed_all4 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| main | 1 | bgnbd | non_product | 5 | 1.83 | 430-434 / 443-757 | 5 | 315 | 0.15 | 213-365 / 435-439 | 153 | 5 | 1.89 | 0.38 | 0.38 | False |
| main | 2 | bgnbd | cancellation | 4 | 2.77 | 245-389 / 435-439 | 145 | 5 | 0.21 | 431-434 / 448-1914 | 4 | 1467 | 0.22 | 0.30 | 0.34 | True |
| main | 3 | bgnbd | cancellation | 5 | 2.88 | 191-397 / 435-439 | 207 | 5 | 0.57 | 430-434 / 450-830 | 5 | 381 | 0.19 | 0.41 | 0.37 | True |
| main | 4 | bgnbd | non_product | 4 | 1.72 | 431-434 / 438-748 | 4 | 311 | 0.21 | 211-361 / 435-438 | 151 | 4 | 0.21 | 0.32 | 0.35 | True |
| main | 127 | rfm | non_product | 5 | 1.85 | 145-434 / 472-665 | 290 | 194 | 1.40 | 179-366 / 435-577 | 188 | 143 | 0.96 | 1.15 | 0.99 | True |
| main | 131 | rfm | non_product | 5 | 1.84 | 145-434 / 471-667 | 290 | 197 | 1.48 | 179-366 / 435-576 | 188 | 142 | 1.09 | 1.38 | 1.53 | True |
| main | 136 | rfm | non_product | 5 | 1.83 | 145-434 / 470-666 | 290 | 197 | 1.25 | 179-365 / 435-516 | 187 | 82 | 1.10 | 1.11 | 1.06 | True |
| main | 147 | rfm | non_product | 3 | 1.87 | 146-434 / 471-561 | 289 | 91 | 1.14 | 179-253 / 435-437 | 75 | 3 | 1.17 | 0.83 | 0.80 | True |
| main | 149 | rfm | non_product | 3 | 1.88 | 408-434 / 470-560 | 27 | 91 | 0.21 | 180-254 / 435-704 | 75 | 270 | 1.25 | 0.87 | 0.80 | True |
| main | 151 | rfm | non_product | 3 | 1.88 | 432-434 / 470-560 | 3 | 91 | 0.22 | 179-253 / 435-437 | 75 | 3 | 1.26 | 0.79 | 0.83 | True |
| main | 160 | rfm | non_product | 5 | 1.85 | 216-434 / 472-668 | 219 | 197 | 1.21 | 181-369 / 435-1482 | 189 | 1048 | 1.22 | 1.31 | 1.69 | True |
| main | 161 | rfm | non_product | 6 | 1.81 | 217-434 / 470-705 | 218 | 236 | 1.57 | 181-415 / 435-1484 | 235 | 1050 | 1.98 | 1.64 | 1.78 | False |
| main | 163 | rfm | non_product | 6 | 1.79 | 216-434 / 471-680 | 219 | 210 | 1.49 | 180-387 / 435-1480 | 208 | 1046 | 1.33 | 1.59 | 1.88 | False |
| Olist | 7 | bgnbd_spend | cancellation | 155 | 2.11 | 98-4303 / 4373-4801 | 4206 | 429 | 2.24 | 3894-4372 / 4492-43710 | 479 | 39219 | 2.08 | 1.34 | 1.58 | False |
| Olist | 11 | bgnbd_spend | cancellation | 155 | 2.11 | 98-4305 / 4373-4804 | 4208 | 432 | 2.13 | 3895-4372 / 4495-43710 | 478 | 39216 | 2.09 | 1.41 | 1.64 | False |
| Olist | 15 | bgnbd_spend | cancellation | 155 | 2.11 | 98-4305 / 4373-4803 | 4208 | 431 | 2.20 | 3895-4372 / 4494-43710 | 478 | 39217 | 2.08 | 1.42 | 1.54 | False |
| Olist | 17 | bgnbd_spend | cancellation | 155 | 2.11 | 98-4307 / 4373-4806 | 4210 | 434 | 2.21 | 3896-4372 / 4497-43710 | 477 | 39214 | 2.07 | 1.38 | 1.69 | False |
| Olist | 21 | bgnbd_spend | cancellation | 151 | 1.41 | 110-4322 / 4373-4932 | 4213 | 560 | 1.81 | 3954-4372 / 4490-43710 | 419 | 39221 | 1.89 | 1.31 | 1.50 | False |
| Olist | 24 | bgnbd_spend | cancellation | 151 | 1.41 | 111-4325 / 4373-4935 | 4215 | 563 | 1.76 | 3956-4372 / 4493-43710 | 417 | 39218 | 1.87 | 1.25 | 1.39 | False |
| Olist | 27 | bgnbd_spend | cancellation | 151 | 1.41 | 112-4328 / 4373-4937 | 4217 | 565 | 1.76 | 3959-4372 / 4496-43710 | 414 | 39215 | 1.87 | 1.39 | 1.52 | False |
| Olist | 32 | bgnbd_spend | cancellation | 118 | 2.00 | 4062-4372 / 4431-43710 | 311 | 39280 | 2.22 | 108-4364 / 4373-4661 | 4257 | 289 | 2.22 | 1.40 | 1.16 | False |
| Olist | 35 | bgnbd_spend | cancellation | 118 | 2.00 | 4063-4372 / 4434-43710 | 310 | 39277 | 2.21 | 108-4366 / 4373-4664 | 4259 | 292 | 2.22 | 1.41 | 1.19 | False |
| Olist | 38 | bgnbd_spend | cancellation | 118 | 2.00 | 4063-4372 / 4433-43710 | 310 | 39278 | 2.22 | 108-4366 / 4373-4663 | 4259 | 291 | 2.25 | 1.21 | 1.19 | False |
| Olist | 40 | bgnbd_spend | cancellation | 118 | 2.00 | 4064-4372 / 4436-43710 | 309 | 39275 | 2.24 | 108-4368 / 4373-4666 | 4261 | 294 | 2.26 | 1.35 | 1.14 | False |
| Olist | 43 | bgnbd_spend | cancellation | 114 | 1.41 | 4034-4372 / 4490-43710 | 339 | 39221 | 1.77 | 119-4351 / 4373-4756 | 4233 | 384 | 1.80 | 1.26 | 1.17 | False |
| Olist | 45 | bgnbd_spend | cancellation | 114 | 1.41 | 4036-4372 / 4493-43710 | 337 | 39218 | 1.78 | 121-4354 / 4373-4759 | 4234 | 387 | 1.79 | 1.19 | 1.25 | False |
| Olist | 47 | bgnbd_spend | cancellation | 114 | 1.41 | 4039-4372 / 4496-43710 | 334 | 39215 | 1.76 | 122-4357 / 4373-4761 | 4236 | 389 | 1.76 | 1.25 | 1.15 | False |

## R4-2 선택 조건

orig_n_gt1 = 원래 기준 무작위 2,000회 중 |ΔC| > 1%p 추출 수, orig_cond_tail = 그 안에서 실제 이상 비율(20개 미만이면 판정 불가). q95<1 = 무작위 95% 분위가 1%p 미만이라 1%p 초과로 고르면 자동으로 초과하는 교체.

| unit | transition_id | method | rule | actual_abs_delta | orig_q95 | orig_n_gt1 | orig_cond_tail | q95_lt1 |
|---|---|---|---|---|---|---|---|---|
| main | 1 | bgnbd | non_product | 1.833 | 0.153 | 27 | 0.444 | True |
| main | 2 | bgnbd | cancellation | 2.772 | 0.210 | 52 | 0.462 | True |
| main | 3 | bgnbd | cancellation | 2.881 | 0.570 | 96 | 0.208 | True |
| main | 4 | bgnbd | non_product | 1.724 | 0.212 | 51 | 0.725 | True |
| main | 127 | rfm | non_product | 1.846 | 1.404 | 179 | 0.318 | False |
| main | 131 | rfm | non_product | 1.843 | 1.476 | 175 | 0.286 | False |
| main | 136 | rfm | non_product | 1.827 | 1.248 | 172 | 0.285 | False |
| main | 147 | rfm | non_product | 1.867 | 1.139 | 112 | 0.250 | False |
| main | 149 | rfm | non_product | 1.879 | 0.207 | 60 | 0.200 | True |
| main | 151 | rfm | non_product | 1.877 | 0.225 | 56 | 0.411 | True |
| main | 160 | rfm | non_product | 1.853 | 1.210 | 125 | 0.496 | False |
| main | 161 | rfm | non_product | 1.806 | 1.568 | 135 | 0.585 | False |
| main | 163 | rfm | non_product | 1.794 | 1.493 | 147 | 0.497 | False |
| Olist | 7 | bgnbd_spend | cancellation | 2.110 | 2.238 | 738 | 0.198 | False |
| Olist | 11 | bgnbd_spend | cancellation | 2.110 | 2.135 | 703 | 0.154 | False |
| Olist | 15 | bgnbd_spend | cancellation | 2.110 | 2.198 | 709 | 0.172 | False |
| Olist | 17 | bgnbd_spend | cancellation | 2.110 | 2.208 | 674 | 0.194 | False |
| Olist | 21 | bgnbd_spend | cancellation | 1.413 | 1.814 | 542 | 0.607 | False |
| Olist | 24 | bgnbd_spend | cancellation | 1.413 | 1.759 | 507 | 0.625 | False |
| Olist | 27 | bgnbd_spend | cancellation | 1.413 | 1.760 | 501 | 0.591 | False |
| Olist | 32 | bgnbd_spend | cancellation | 2.000 | 2.218 | 729 | 0.307 | False |
| Olist | 35 | bgnbd_spend | cancellation | 2.000 | 2.207 | 764 | 0.258 | False |
| Olist | 38 | bgnbd_spend | cancellation | 2.000 | 2.223 | 763 | 0.283 | False |
| Olist | 40 | bgnbd_spend | cancellation | 2.000 | 2.242 | 722 | 0.307 | False |
| Olist | 43 | bgnbd_spend | cancellation | 1.413 | 1.775 | 628 | 0.729 | False |
| Olist | 45 | bgnbd_spend | cancellation | 1.413 | 1.779 | 618 | 0.736 | False |
| Olist | 47 | bgnbd_spend | cancellation | 1.413 | 1.758 | 626 | 0.756 | False |

- main: 큰 변화 13개 중 q95<1 6개, 조건부 비교 가능 13개, 그중 조건부 꼬리 < 0.05 0개
- Olist: 큰 변화 14개 중 q95<1 0개, 조건부 비교 가능 14개, 그중 조건부 꼬리 < 0.05 0개

## R4-3 최대 고객 기여 제거 (명단·분모 고정)

| unit | transition_id | method | rule | delta_signed | max_customer | max_customer_side | max_customer_share_of_total_pct | H | delta_rem |
|---|---|---|---|---|---|---|---|---|---|
| main | 1 | bgnbd | non_product | 1.833 | 12415 | entrant | 1.879 | 0.882 | -0.046 |
| main | 2 | bgnbd | cancellation | -2.772 | 17450 | leaver | 2.860 | 0.883 | 0.088 |
| main | 3 | bgnbd | cancellation | -2.881 | 17450 | leaver | 2.860 | 0.900 | -0.021 |
| main | 4 | bgnbd | non_product | 1.724 | 12415 | entrant | 1.879 | 0.858 | -0.155 |
| main | 127 | rfm | non_product | 1.846 | 12415 | entrant | 1.879 | 0.813 | -0.034 |
| main | 131 | rfm | non_product | 1.843 | 12415 | entrant | 1.879 | 0.812 | -0.036 |
| main | 136 | rfm | non_product | 1.827 | 12415 | entrant | 1.879 | 0.806 | -0.052 |
| main | 147 | rfm | non_product | 1.867 | 12415 | entrant | 1.879 | 0.907 | -0.012 |
| main | 149 | rfm | non_product | 1.879 | 12415 | entrant | 1.879 | 0.912 | 0.000 |
| main | 151 | rfm | non_product | 1.877 | 12415 | entrant | 1.879 | 0.911 | -0.002 |
| main | 160 | rfm | non_product | 1.853 | 12415 | entrant | 1.879 | 0.816 | -0.026 |
| main | 161 | rfm | non_product | 1.806 | 12415 | entrant | 1.879 | 0.777 | -0.073 |
| main | 163 | rfm | non_product | 1.794 | 12415 | entrant | 1.879 | 0.767 | -0.085 |
| Olist | 7 | bgnbd_spend | cancellation | 2.110 | 95535 | entrant | 1.556 | 0.534 | 0.555 |
| Olist | 11 | bgnbd_spend | cancellation | 2.110 | 95535 | entrant | 1.556 | 0.534 | 0.555 |
| Olist | 15 | bgnbd_spend | cancellation | 2.110 | 95535 | entrant | 1.556 | 0.534 | 0.555 |
| Olist | 17 | bgnbd_spend | cancellation | 2.110 | 95535 | entrant | 1.556 | 0.534 | 0.555 |
| Olist | 21 | bgnbd_spend | cancellation | 1.413 | 95535 | entrant | 1.556 | 0.703 | -0.143 |
| Olist | 24 | bgnbd_spend | cancellation | 1.413 | 95535 | entrant | 1.556 | 0.703 | -0.143 |
| Olist | 27 | bgnbd_spend | cancellation | 1.413 | 95535 | entrant | 1.556 | 0.703 | -0.143 |
| Olist | 32 | bgnbd_spend | cancellation | -2.000 | 95535 | leaver | 1.556 | 0.556 | -0.444 |
| Olist | 35 | bgnbd_spend | cancellation | -2.000 | 95535 | leaver | 1.556 | 0.556 | -0.444 |
| Olist | 38 | bgnbd_spend | cancellation | -2.000 | 95535 | leaver | 1.556 | 0.556 | -0.444 |
| Olist | 40 | bgnbd_spend | cancellation | -2.000 | 95535 | leaver | 1.556 | 0.556 | -0.444 |
| Olist | 43 | bgnbd_spend | cancellation | -1.413 | 95535 | leaver | 1.556 | 0.703 | 0.143 |
| Olist | 45 | bgnbd_spend | cancellation | -1.413 | 95535 | leaver | 1.556 | 0.703 | 0.143 |
| Olist | 47 | bgnbd_spend | cancellation | -1.413 | 95535 | leaver | 1.556 | 0.703 | 0.143 |

- main: 큰 변화 13개 중 최대 고객 기여를 빼면 |ΔC| ≤ 1%p 13개, 남은 |ΔC| 최대 0.16%p, 최대 고객 [12415, 17450]
- Olist: 큰 변화 14개 중 최대 고객 기여를 빼면 |ΔC| ≤ 1%p 14개, 남은 |ΔC| 최대 0.55%p, 최대 고객 [95535]
- 전체 고유 교체에서 최대 고객을 빼고도 |ΔC| > 1%p인 수: {'main': '0/164', 'Olist': '0/146'}

## R4-4 순위 이동 경로

r1 = A 그대로, r2 = 이 고객 특징만 B(나머지·모수·분위 경계 A), r3 = 모든 특징 B·모수/경계 A 고정, r4 = 모두 B로 재적합·재계산. 선정 = 순위 ≤ k.

| unit | customer | method | a | b | k | r1_A | r2_own_fixed | r3_all_fixed | r4_B_refit |
|---|---|---|---|---|---|---|---|---|---|
| main | 17450 | bgnbd | delete/exclude/none/keep | match/exclude/none/keep | 434 | 245 | 531 | 523 | 523 |
| main | 12415 | bgnbd | match/include/none/keep | match/exclude/none/keep | 434 | 211 | 756 | 750 | 748 |
| main | 12415 | rfm | match/include/none/keep | match/exclude/none/keep | 434 | 253 | 559 | 557 | 559 |
| Olist | 95535 | bgnbd_spend | all/exclude/none/keep | delivered/exclude/none/keep | 4372 | 4662 | 4662 | 4503 | 4209 |

## R4-5 Holm 보정 묶음

- 부트스트랩 유효 반복 1989회. 항상 0인 효과 6개 = 설계상 0(날짜 기반 두 방법의 삭제→부호 합산) 2개 + 이 자료에서 관찰된 0 4개.
- 원시: 동등(TOST p<0.05) 26/30, 0 차이(p<0.05) 2/30.
- Holm 30개 묶음: 동등 26/30, 0과 다름 0/30
- Holm 28개 묶음: 동등 26/30, 0과 다름 0/30
- Holm 24개 묶음: 동등 26/30, 0과 다름 0/30
- 동등 판정이 꼬리 건수 몇 개에 달린 효과(원시 p_tost 0 초과 0.05 미만): bgnbd_spend S1 delete→match (꼬리 2건, Holm30 0.0090); bgnbd_spend S1 signed→match (꼬리 2건, Holm30 0.0090); bgnbd_spend S2 include→exclude (꼬리 2건, Holm30 0.0090); past_sales S1 delete→signed (꼬리 10건, Holm30 0.0251); purchase_days S1 delete→match (꼬리 1건, Holm30 0.0055); purchase_days S1 signed→match (꼬리 1건, Holm30 0.0055); purchase_days S2 include→exclude (꼬리 8건, Holm30 0.0241)

| method | rule | always_zero | structural_by_design | n_le_m1 | n_ge_p1 | n_le0 | n_ge0 | p_tost | p_tost_holm30 | p_tost_holm28 | p_zero | p_zero_holm30 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| bgnbd | S1 delete→match | False | False | 1292 | 2 | 1557 | 433 | 0.6496 | 1.0000 | 1.0000 | 0.4354 | 1.0000 |
| bgnbd | S1 delete→signed | True | True | 0 | 0 | 1989 | 1989 | 0.0000 | 0.0000 | nan | 1.0000 | 1.0000 |
| bgnbd | S1 signed→match | False | False | 1292 | 2 | 1557 | 433 | 0.6496 | 1.0000 | 1.0000 | 0.4354 | 1.0000 |
| bgnbd | S2 include→exclude | False | False | 1222 | 2 | 1380 | 610 | 0.6144 | 1.0000 | 1.0000 | 0.6134 | 1.0000 |
| bgnbd | S3 none→cap | True | False | 0 | 0 | 1989 | 1989 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 1.0000 |
| bgnbd | S4 keep→drop | True | False | 0 | 0 | 1989 | 1989 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 1.0000 |
| bgnbd_spend | S1 delete→match | False | False | 0 | 2 | 493 | 1496 | 0.0010 | 0.0090 | 0.0090 | 0.4957 | 1.0000 |
| bgnbd_spend | S1 delete→signed | False | False | 0 | 0 | 457 | 1532 | 0.0000 | 0.0000 | 0.0000 | 0.4595 | 1.0000 |
| bgnbd_spend | S1 signed→match | False | False | 0 | 2 | 1110 | 879 | 0.0010 | 0.0090 | 0.0090 | 0.8839 | 1.0000 |
| bgnbd_spend | S2 include→exclude | False | False | 0 | 2 | 95 | 1894 | 0.0010 | 0.0090 | 0.0090 | 0.0955 | 1.0000 |
| bgnbd_spend | S3 none→cap | False | False | 0 | 0 | 1614 | 378 | 0.0000 | 0.0000 | 0.0000 | 0.3801 | 1.0000 |
| bgnbd_spend | S4 keep→drop | False | False | 0 | 0 | 497 | 1492 | 0.0000 | 0.0000 | 0.0000 | 0.4997 | 1.0000 |
| past_sales | S1 delete→match | False | False | 0 | 0 | 33 | 1956 | 0.0000 | 0.0000 | 0.0000 | 0.0332 | 0.9653 |
| past_sales | S1 delete→signed | False | False | 0 | 10 | 32 | 1957 | 0.0050 | 0.0251 | 0.0251 | 0.0322 | 0.9653 |
| past_sales | S1 signed→match | False | False | 0 | 0 | 1689 | 300 | 0.0000 | 0.0000 | 0.0000 | 0.3017 | 1.0000 |
| past_sales | S2 include→exclude | False | False | 0 | 0 | 156 | 1833 | 0.0000 | 0.0000 | 0.0000 | 0.1569 | 1.0000 |
| past_sales | S3 none→cap | False | False | 0 | 0 | 201 | 1804 | 0.0000 | 0.0000 | 0.0000 | 0.2021 | 1.0000 |
| past_sales | S4 keep→drop | False | False | 0 | 0 | 279 | 1710 | 0.0000 | 0.0000 | 0.0000 | 0.2805 | 1.0000 |
| purchase_days | S1 delete→match | False | False | 0 | 1 | 484 | 1510 | 0.0005 | 0.0055 | 0.0055 | 0.4867 | 1.0000 |
| purchase_days | S1 delete→signed | True | True | 0 | 0 | 1989 | 1989 | 0.0000 | 0.0000 | nan | 1.0000 | 1.0000 |
| purchase_days | S1 signed→match | False | False | 0 | 1 | 484 | 1510 | 0.0005 | 0.0055 | 0.0055 | 0.4867 | 1.0000 |
| purchase_days | S2 include→exclude | False | False | 8 | 0 | 1546 | 451 | 0.0040 | 0.0241 | 0.0241 | 0.4535 | 1.0000 |
| purchase_days | S3 none→cap | True | False | 0 | 0 | 1989 | 1989 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 1.0000 |
| purchase_days | S4 keep→drop | True | False | 0 | 0 | 1989 | 1989 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | 1.0000 |
| rfm | S1 delete→match | False | False | 0 | 0 | 1498 | 491 | 0.0000 | 0.0000 | 0.0000 | 0.4937 | 1.0000 |
| rfm | S1 delete→signed | False | False | 0 | 0 | 1876 | 113 | 0.0000 | 0.0000 | 0.0000 | 0.1136 | 1.0000 |
| rfm | S1 signed→match | False | False | 0 | 0 | 215 | 1774 | 0.0000 | 0.0000 | 0.0000 | 0.2162 | 1.0000 |
| rfm | S2 include→exclude | False | False | 1224 | 0 | 1480 | 509 | 0.6154 | 1.0000 | 1.0000 | 0.5118 | 1.0000 |
| rfm | S3 none→cap | False | False | 0 | 0 | 1722 | 398 | 0.0000 | 0.0000 | 0.0000 | 0.4002 | 1.0000 |
| rfm | S4 keep→drop | False | False | 0 | 0 | 1424 | 567 | 0.0000 | 0.0000 | 0.0000 | 0.5701 | 1.0000 |

- BG/NBD 수렴 실패 반복 11개(번호 [254, 287, 691, 805, 812, 888, 1185, 1192, 1266, 1376, 1679]): 해당 반복은 모든 방법·효과에서 통째로 제외, 재시도 없음(code/36). 중복 추출 고객은 복사본마다 다른 동점 해시를 갖는 독립 복사본으로 처리.
- 실패 반복에서 17450 추출 횟수 평균 1.00(전체 1.04), 12415 평균 1.27(전체 0.98); 17450이 0회인 비율 실패 0.36 vs 전체 0.35.

## R4-6 표 10 검산 (예산 20%)

| unit | scope | pairs | no_change_pairs | events | budget | hits | recall | precision | recall_replacements | per_method_hits | per_method_recall | per_method_detail |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| main | all | 300 | 74 | 40 | 60.000 | 40.000 | 1.000 | 0.667 | 0.065 | 24.000 | 0.600 | bgnbd:12.0슬롯/28건→12.00; bgnbd_spend:12.0슬롯/0건→0.00; past_sales:12.0슬롯/0건→0.00; purchase_days:12.0슬롯/0건→0.00; rfm:12.0슬롯/12건→12.00 |
| main | unique | 164 | 0 | 13 | 32.800 | 13.000 | 1.000 | 0.396 | 0.000 | 8.600 | 0.662 | bgnbd:0.8슬롯/4건→0.80; bgnbd_spend:11.8슬롯/0건→0.00; past_sales:11.6슬롯/0건→0.00; purchase_days:0.8슬롯/0건→0.00; rfm:7.8슬롯/9건→7.80 |
| Olist | all | 300 | 87 | 16 | 60.000 | 0.000 | 0.000 | 0.000 | 0.500 | 0.000 | 0.000 | bgnbd:12.0슬롯/0건→0.00; bgnbd_spend:12.0슬롯/16건→0.00; past_sales:12.0슬롯/0건→0.00; purchase_days:12.0슬롯/0건→0.00; rfm:12.0슬롯/0건→0.00 |
| Olist | unique | 146 | 0 | 14 | 29.200 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | bgnbd:0.6슬롯/0건→0.00; bgnbd_spend:11.2슬롯/14건→0.00; past_sales:9.0슬롯/0건→0.00; purchase_days:0.6슬롯/0건→0.00; rfm:7.8슬롯/0건→0.00 |

## R4-7 사실 확인

- 주 기간 평가 매출 합 ΣY = £6,579,794.3520 (원고 £6,579,794), 고객 4334명, 음수 고객 0명.
- Olist 95535 학습기간 주문: 112.00 (2건 합계, 화폐 단위는 Olist 원자료 BRL; 주문별 56.00·56.00은 report_49).
- 이동창 무작위 비교: code/48·52는 주 기간·Olist만 계산(창은 미실시). 큰 변화가 있는 창: report_47 1절(w2010-06은 0개).

## R4-8 RQ4 대량 주문 삭제 세부

- 대량 주문 삭제가 적용된 실행 28회, 1%p 넘는 하락 실행 11회의 서로 다른 삭제 조건 4개: {'iqr=3': 5, 'iqr=1.5': 3, 'pct=99': 2, 'z=3|pct=99': 1}

| param | runs | loss_gt1 | worst_pp | models |
|---|---|---|---|---|
| iqr=1.5 | 3 | 3 | -12.20 | gemma |
| iqr=3 | 5 | 5 | -7.74 | gemma |
| pct=99 | 2 | 2 | -3.39 | gemma |
| z=3|pct=99 | 1 | 1 | -1.82 | gemma |
| max=576 | 4 | 0 | -0.54 | gemini,gemma |
| max=500 | 1 | 0 | -0.54 | gemma |
| pct=99.9 | 7 | 0 | -0.53 | claude,gemma |
| max=1000 | 4 | 0 | -0.31 | gemma |
| pct=99.95 | 1 | 0 | -0.31 | gemini |

- 1%p 넘게 떨어진 실행×방법 47개 중 기준 명단에 17450이 있던 것 20개(방법: {'past_sales': 10, 'bgnbd_spend': 10}), 그중 원래 명단에서 17450이 빠진 것 18개 → 원고의 '18 of the 20' 분모 = 이 20개.
- 같은 47개 중 되돌림으로 17450이 돌아온 경우 26개(기준 명단에 없던 방법 포함).

