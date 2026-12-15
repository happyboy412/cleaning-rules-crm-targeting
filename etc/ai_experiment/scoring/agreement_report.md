# RQ4 LLM 교차 채점 일치도 (판정 전 값)

## 채점자 A vs B

| 열 | 결함 | n | 일치율 | Cohen κ |
|---|---|---|---|---|
| treatment | 전체 | 2100 | 0.852 | 0.831 |
| treatment | missing_id | 300 | 0.947 | 0.893 |
| treatment | nonpos_price | 300 | 0.810 | 0.708 |
| treatment | adjust_invoice | 300 | 0.897 | 0.815 |
| treatment | cancel | 300 | 0.817 | 0.577 |
| treatment | non_product | 300 | 0.827 | 0.666 |
| treatment | large_qty | 300 | 0.783 | 0.562 |
| treatment | duplicate | 300 | 0.887 | 0.573 |
| finding | 전체 | 2100 | 0.860 | 0.801 |
| finding | missing_id | 300 | 0.900 | 0.811 |
| finding | nonpos_price | 300 | 0.887 | 0.807 |
| finding | adjust_invoice | 300 | 0.913 | 0.889 |
| finding | cancel | 300 | 0.900 | 0.806 |
| finding | non_product | 300 | 0.813 | 0.706 |
| finding | large_qty | 300 | 0.660 | 0.564 |
| finding | duplicate | 300 | 0.943 | 0.919 |
| implementable | 전체 | 2100 | 0.835 | 0.618 |
| implementable | missing_id | 300 | 0.900 | 0.553 |
| implementable | nonpos_price | 300 | 0.890 | 0.590 |
| implementable | adjust_invoice | 300 | 0.857 | 0.740 |
| implementable | cancel | 300 | 0.840 | 0.239 |
| implementable | non_product | 300 | 0.720 | 0.503 |
| implementable | large_qty | 300 | 0.757 | 0.349 |
| implementable | duplicate | 300 | 0.883 | 0.620 |
| over_cleaning | 전체 | 2100 | 0.977 | 0.548 |
| over_cleaning | missing_id | 300 | 0.970 | 0.295 |
| over_cleaning | nonpos_price | 300 | 0.983 | 0.279 |
| over_cleaning | adjust_invoice | 300 | 1.000 | 1.000 |
| over_cleaning | cancel | 300 | 0.957 | 0.000 |
| over_cleaning | non_product | 300 | 0.993 | 0.000 |
| over_cleaning | large_qty | 300 | 0.933 | 0.699 |
| over_cleaning | duplicate | 300 | 1.000 | 1.000 |

불일치 줄 645 / 2100 → disagreements.csv (준형 님이 채점기준서_v1로 판정)
