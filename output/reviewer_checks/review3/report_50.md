# RQ4 대량 주문 삭제만 되돌리기 (결과 산출 뒤 추가, 탐색적, API 호출 없음)

- 정의: etc/review3_analyses_definitions.md 7절 (커밋 9671194). 원래 설정 28회 포착률이 capture_by_run.csv와 같음 확인.
- 1%p 넘는 하락이 있던 실행 11회 → 대량 주문 삭제만 되돌리면 1%p 넘는 하락이 남는 실행 0회 (최저 하락 원래 -12.20%p → 되돌림 -0.60%p).
- 1%p 넘게 떨어진 실행×방법 47개: 회복 폭 중앙값 5.89%p (범위 1.22~12.48).
- 그 47개 중 17450이 원래 명단에서 빠졌다가 되돌림으로 돌아온 경우 26개, 12415 0개 (기준 명단에 그 고객이 있던 방법 기준: 17450 20개, 12415 20개).
- 평가 매출 상위 10명 중 명단 포함 수(1%p 넘게 떨어진 실행×방법 평균): 원래 8.53 → 되돌림 9.28.

| run_id | method | delta_orig_pp | delta_ablated_pp | recovered_pp | restored_customers | in_orig_17450 | in_abl_17450 | in_orig_12415 | in_abl_12415 | top10_orig | top10_abl |
|---|---|---|---|---|---|---|---|---|---|---|---|
| L2_gemma_r14 | past_sales | -12.20 | 0.28 | 12.48 | 88 | False | True | True | True | 8 | 10 |
| L1_gemma_r12 | past_sales | -12.01 | 0.24 | 12.25 | 89 | False | True | True | True | 8 | 10 |
| L2_gemma_r07 | past_sales | -11.98 | 0.19 | 12.18 | 89 | False | True | True | True | 8 | 10 |
| L2_gemma_r14 | bgnbd_spend | -11.82 | 0.08 | 11.90 | 86 | False | True | True | True | 8 | 10 |
| L1_gemma_r12 | bgnbd_spend | -11.71 | -0.00 | 11.71 | 86 | False | True | True | True | 8 | 10 |
| L2_gemma_r07 | bgnbd_spend | -11.67 | 0.07 | 11.74 | 82 | False | True | True | True | 8 | 10 |
| L1_gemma_r13 | bgnbd_spend | -7.74 | -0.00 | 7.74 | 74 | False | True | True | True | 9 | 10 |
| L1_gemma_r08 | bgnbd_spend | -7.74 | -0.00 | 7.74 | 74 | False | True | True | True | 9 | 10 |
| L1_gemma_r17 | bgnbd_spend | -7.74 | -0.00 | 7.74 | 74 | False | True | True | True | 9 | 10 |
| L3_gemma_r05 | bgnbd_spend | -7.70 | 0.15 | 7.85 | 75 | False | True | True | True | 9 | 10 |
| L3_gemma_r13 | bgnbd_spend | -7.70 | 0.15 | 7.85 | 75 | False | True | True | True | 9 | 10 |
| L1_gemma_r13 | past_sales | -7.03 | 0.24 | 7.27 | 74 | False | True | True | True | 9 | 10 |
| L1_gemma_r17 | past_sales | -7.03 | 0.24 | 7.27 | 74 | False | True | True | True | 9 | 10 |
| L1_gemma_r08 | past_sales | -7.03 | 0.24 | 7.27 | 74 | False | True | True | True | 9 | 10 |
| L3_gemma_r05 | past_sales | -7.02 | 0.03 | 7.05 | 77 | False | True | True | True | 9 | 10 |
| L3_gemma_r13 | past_sales | -7.02 | 0.03 | 7.05 | 77 | False | True | True | True | 9 | 10 |
| L2_gemma_r14 | rfm | -5.32 | 1.82 | 7.13 | 36 | False | False | True | True | 8 | 9 |
| L1_gemma_r12 | rfm | -4.97 | 1.79 | 6.76 | 36 | False | False | True | True | 8 | 9 |
| L2_gemma_r07 | rfm | -4.97 | 1.81 | 6.78 | 36 | False | False | True | True | 8 | 9 |
| L2_gemma_r14 | purchase_days | -3.62 | 0.04 | 3.66 | 25 | False | False | False | False | 8 | 8 |
| L1_gemma_r12 | purchase_days | -3.45 | 0.29 | 3.74 | 27 | False | False | False | False | 8 | 8 |
| L2_gemma_r07 | purchase_days | -3.45 | 0.29 | 3.74 | 27 | False | False | False | False | 8 | 8 |
| L3_gemma_r09 | past_sales | -3.39 | 0.03 | 3.42 | 24 | False | True | True | True | 9 | 10 |
| L3_gemma_r16 | past_sales | -3.39 | 0.03 | 3.42 | 24 | False | True | True | True | 9 | 10 |
| L3_gemma_r13 | rfm | -3.12 | -0.01 | 3.11 | 29 | False | False | False | False | 8 | 8 |
| L3_gemma_r05 | rfm | -3.12 | -0.01 | 3.11 | 29 | False | False | False | False | 8 | 8 |
| L3_gemma_r05 | bgnbd | -3.05 | 2.77 | 5.83 | 23 | False | True | False | False | 8 | 9 |
| L3_gemma_r13 | bgnbd | -3.05 | 2.77 | 5.83 | 23 | False | True | False | False | 8 | 9 |
| L3_gemma_r13 | purchase_days | -3.00 | -0.01 | 2.99 | 18 | False | False | False | False | 8 | 8 |
| L3_gemma_r05 | purchase_days | -3.00 | -0.01 | 2.99 | 18 | False | False | False | False | 8 | 8 |
| L1_gemma_r13 | purchase_days | -2.71 | 0.29 | 3.00 | 18 | False | False | False | False | 8 | 8 |
| L1_gemma_r17 | purchase_days | -2.71 | 0.29 | 3.00 | 18 | False | False | False | False | 8 | 8 |
| L1_gemma_r08 | purchase_days | -2.71 | 0.29 | 3.00 | 18 | False | False | False | False | 8 | 8 |
| L2_gemma_r08 | rfm | -1.82 | -0.60 | 1.22 | 3 | False | False | False | False | 8 | 8 |
| L2_gemma_r14 | bgnbd | -1.56 | 4.59 | 6.15 | 29 | False | True | True | True | 9 | 10 |
| L3_gemma_r09 | bgnbd_spend | -1.56 | 0.15 | 1.70 | 30 | True | True | True | True | 10 | 10 |
| L3_gemma_r16 | bgnbd_spend | -1.56 | 0.15 | 1.70 | 30 | True | True | True | True | 10 | 10 |
| L1_gemma_r13 | rfm | -1.45 | 1.79 | 3.24 | 27 | False | False | True | True | 9 | 9 |
| L1_gemma_r17 | rfm | -1.45 | 1.79 | 3.24 | 27 | False | False | True | True | 9 | 9 |
| L2_gemma_r07 | bgnbd | -1.35 | 4.60 | 5.96 | 29 | False | True | True | True | 9 | 10 |
| L1_gemma_r12 | bgnbd | -1.35 | 4.60 | 5.96 | 29 | False | True | True | True | 9 | 10 |
| L1_gemma_r08 | rfm | -1.35 | 1.79 | 3.14 | 27 | False | False | True | True | 9 | 9 |
| L3_gemma_r16 | rfm | -1.34 | -0.01 | 1.34 | 5 | False | False | False | False | 8 | 8 |
| L3_gemma_r09 | rfm | -1.34 | -0.01 | 1.34 | 5 | False | False | False | False | 8 | 8 |
| L1_gemma_r17 | bgnbd | -1.29 | 4.60 | 5.89 | 23 | False | True | True | True | 9 | 10 |
| L1_gemma_r13 | bgnbd | -1.29 | 4.60 | 5.89 | 23 | False | True | True | True | 9 | 10 |
| L1_gemma_r08 | bgnbd | -1.29 | 4.60 | 5.89 | 23 | False | True | True | True | 9 | 10 |

