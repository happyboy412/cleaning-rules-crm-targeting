# RQ4 사람 20% 검증 일치도 (판정 전 값)

사람 채점 줄 210

## 사람 vs 채점자 A

| 열 | 결함 | n | 일치율 | Cohen κ |
|---|---|---|---|---|
| treatment | 전체 | 210 | 0.719 | 0.675 |
| treatment | missing_id | 30 | 1.000 | 1.000 |
| treatment | nonpos_price | 30 | 0.767 | 0.662 |
| treatment | adjust_invoice | 30 | 0.700 | 0.519 |
| treatment | cancel | 30 | 0.367 | 0.131 |
| treatment | non_product | 30 | 0.867 | 0.682 |
| treatment | large_qty | 30 | 0.700 | 0.323 |
| treatment | duplicate | 30 | 0.633 | 0.267 |
| finding | 전체 | 210 | 0.795 | 0.712 |
| finding | missing_id | 30 | 0.833 | 0.708 |
| finding | nonpos_price | 30 | 0.767 | 0.656 |
| finding | adjust_invoice | 30 | 0.833 | 0.796 |
| finding | cancel | 30 | 0.833 | 0.708 |
| finding | non_product | 30 | 0.833 | 0.714 |
| finding | large_qty | 30 | 0.633 | 0.527 |
| finding | duplicate | 30 | 0.833 | 0.769 |
| implementable | 전체 | 210 | 0.733 | 0.223 |
| implementable | missing_id | 30 | 0.800 | 0.000 |
| implementable | nonpos_price | 30 | 0.833 | 0.493 |
| implementable | adjust_invoice | 30 | 0.500 | 0.112 |
| implementable | cancel | 30 | 0.733 | 0.000 |
| implementable | non_product | 30 | 0.733 | 0.344 |
| implementable | large_qty | 30 | 0.767 | 0.173 |
| implementable | duplicate | 30 | 0.767 | 0.195 |
| over_cleaning | 전체 | 210 | 0.976 | 0.603 |
| over_cleaning | missing_id | 30 | 0.967 | 0.000 |
| over_cleaning | nonpos_price | 30 | 0.967 | 0.000 |
| over_cleaning | adjust_invoice | 30 | 1.000 | 1.000 |
| over_cleaning | cancel | 30 | 1.000 | 1.000 |
| over_cleaning | non_product | 30 | 0.900 | 0.366 |
| over_cleaning | large_qty | 30 | 1.000 | 1.000 |
| over_cleaning | duplicate | 30 | 1.000 | 1.000 |

## 사람 vs 채점자 B

| 열 | 결함 | n | 일치율 | Cohen κ |
|---|---|---|---|---|
| treatment | 전체 | 210 | 0.748 | 0.707 |
| treatment | missing_id | 30 | 1.000 | 1.000 |
| treatment | nonpos_price | 30 | 0.833 | 0.758 |
| treatment | adjust_invoice | 30 | 0.533 | 0.243 |
| treatment | cancel | 30 | 0.500 | 0.297 |
| treatment | non_product | 30 | 0.767 | 0.532 |
| treatment | large_qty | 30 | 0.933 | 0.748 |
| treatment | duplicate | 30 | 0.667 | 0.307 |
| finding | 전체 | 210 | 0.895 | 0.841 |
| finding | missing_id | 30 | 0.967 | 0.931 |
| finding | nonpos_price | 30 | 0.833 | 0.732 |
| finding | adjust_invoice | 30 | 0.767 | 0.720 |
| finding | cancel | 30 | 0.967 | 0.931 |
| finding | non_product | 30 | 0.933 | 0.872 |
| finding | large_qty | 30 | 0.933 | 0.895 |
| finding | duplicate | 30 | 0.867 | 0.812 |
| implementable | 전체 | 210 | 0.848 | 0.390 |
| implementable | missing_id | 30 | 0.933 | 0.000 |
| implementable | nonpos_price | 30 | 0.900 | 0.531 |
| implementable | adjust_invoice | 30 | 0.500 | 0.232 |
| implementable | cancel | 30 | 1.000 | 1.000 |
| implementable | non_product | 30 | 0.833 | 0.485 |
| implementable | large_qty | 30 | 0.967 | 0.651 |
| implementable | duplicate | 30 | 0.800 | 0.224 |
| over_cleaning | 전체 | 210 | 0.981 | 0.592 |
| over_cleaning | missing_id | 30 | 1.000 | 1.000 |
| over_cleaning | nonpos_price | 30 | 1.000 | 1.000 |
| over_cleaning | adjust_invoice | 30 | 1.000 | 1.000 |
| over_cleaning | cancel | 30 | 1.000 | 1.000 |
| over_cleaning | non_product | 30 | 0.867 | 0.000 |
| over_cleaning | large_qty | 30 | 1.000 | 1.000 |
| over_cleaning | duplicate | 30 | 1.000 | 1.000 |

## 사람 vs 최종값(불일치 판정 반영)

| 열 | 결함 | n | 일치율 | Cohen κ |
|---|---|---|---|---|
| treatment | 전체 | 210 | 0.767 | 0.729 |
| treatment | missing_id | 30 | 1.000 | 1.000 |
| treatment | nonpos_price | 30 | 0.800 | 0.712 |
| treatment | adjust_invoice | 30 | 0.733 | 0.558 |
| treatment | cancel | 30 | 0.400 | 0.167 |
| treatment | non_product | 30 | 0.900 | 0.746 |
| treatment | large_qty | 30 | 0.933 | 0.748 |
| treatment | duplicate | 30 | 0.600 | 0.221 |
| finding | 전체 | 210 | 0.790 | 0.707 |
| finding | missing_id | 30 | 0.800 | 0.662 |
| finding | nonpos_price | 30 | 0.767 | 0.656 |
| finding | adjust_invoice | 30 | 0.867 | 0.836 |
| finding | cancel | 30 | 0.833 | 0.708 |
| finding | non_product | 30 | 0.800 | 0.669 |
| finding | large_qty | 30 | 0.633 | 0.527 |
| finding | duplicate | 30 | 0.833 | 0.769 |
| implementable | 전체 | 210 | 0.714 | 0.207 |
| implementable | missing_id | 30 | 0.767 | 0.000 |
| implementable | nonpos_price | 30 | 0.833 | 0.493 |
| implementable | adjust_invoice | 30 | 0.500 | 0.111 |
| implementable | cancel | 30 | 0.733 | 0.000 |
| implementable | non_product | 30 | 0.633 | 0.252 |
| implementable | large_qty | 30 | 0.767 | 0.173 |
| implementable | duplicate | 30 | 0.767 | 0.195 |
| over_cleaning | 전체 | 210 | 0.976 | 0.603 |
| over_cleaning | missing_id | 30 | 0.967 | 0.000 |
| over_cleaning | nonpos_price | 30 | 0.967 | 0.000 |
| over_cleaning | adjust_invoice | 30 | 1.000 | 1.000 |
| over_cleaning | cancel | 30 | 1.000 | 1.000 |
| over_cleaning | non_product | 30 | 0.900 | 0.366 |
| over_cleaning | large_qty | 30 | 1.000 | 1.000 |
| over_cleaning | duplicate | 30 | 1.000 | 1.000 |

