# RQ4 LLM 교차 채점 일치도 (판정 전 값)

## 채점자 A vs B

| 열 | 결함 | n | 일치율 | Cohen κ |
|---|---|---|---|---|
| treatment | 전체 | 1050 | 0.841 | 0.818 |
| treatment | missing_id | 150 | 0.953 | 0.906 |
| treatment | nonpos_price | 150 | 0.780 | 0.677 |
| treatment | adjust_invoice | 150 | 0.867 | 0.761 |
| treatment | cancel | 150 | 0.807 | 0.579 |
| treatment | non_product | 150 | 0.820 | 0.631 |
| treatment | large_qty | 150 | 0.787 | 0.581 |
| treatment | duplicate | 150 | 0.873 | 0.543 |
| finding | 전체 | 1050 | 0.861 | 0.803 |
| finding | missing_id | 150 | 0.887 | 0.784 |
| finding | nonpos_price | 150 | 0.893 | 0.819 |
| finding | adjust_invoice | 150 | 0.887 | 0.855 |
| finding | cancel | 150 | 0.907 | 0.818 |
| finding | non_product | 150 | 0.847 | 0.752 |
| finding | large_qty | 150 | 0.653 | 0.559 |
| finding | duplicate | 150 | 0.953 | 0.933 |
| implementable | 전체 | 1050 | 0.832 | 0.605 |
| implementable | missing_id | 150 | 0.880 | 0.465 |
| implementable | nonpos_price | 150 | 0.867 | 0.512 |
| implementable | adjust_invoice | 150 | 0.847 | 0.722 |
| implementable | cancel | 150 | 0.847 | 0.274 |
| implementable | non_product | 150 | 0.733 | 0.515 |
| implementable | large_qty | 150 | 0.747 | 0.404 |
| implementable | duplicate | 150 | 0.907 | 0.644 |
| over_cleaning | 전체 | 1050 | 0.977 | 0.560 |
| over_cleaning | missing_id | 150 | 0.967 | -0.011 |
| over_cleaning | nonpos_price | 150 | 0.980 | 0.390 |
| over_cleaning | adjust_invoice | 150 | 1.000 | 1.000 |
| over_cleaning | cancel | 150 | 0.973 | 0.000 |
| over_cleaning | non_product | 150 | 0.993 | 0.000 |
| over_cleaning | large_qty | 150 | 0.927 | 0.690 |
| over_cleaning | duplicate | 150 | 1.000 | 1.000 |

불일치 줄 323 / 1050 → disagreements.csv (준형 님이 채점기준서_v1로 판정)
