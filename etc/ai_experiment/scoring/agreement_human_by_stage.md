# RQ4 사람-LLM 일치도, 단계별 (불일치 판정 전 값)

사람 채점자는 1단계 채점과 불일치 판정을 마치고 기준 적용 의견을 받은 뒤 2단계를 채점했다(2단계 LLM 값은 가림). 그래서 단계를 나눠 적는다.

| 단계 | 비교 | 열 | n | 일치율 | Cohen κ |
|---|---|---|---|---|---|
| 1 | 사람 vs A | treatment | 210 | 0.719 | 0.675 |
| 1 | 사람 vs A | finding | 210 | 0.795 | 0.712 |
| 1 | 사람 vs A | implementable | 210 | 0.733 | 0.223 |
| 1 | 사람 vs A | over_cleaning | 210 | 0.976 | 0.603 |
| 1 | 사람 vs B | treatment | 210 | 0.748 | 0.707 |
| 1 | 사람 vs B | finding | 210 | 0.895 | 0.841 |
| 1 | 사람 vs B | implementable | 210 | 0.848 | 0.390 |
| 1 | 사람 vs B | over_cleaning | 210 | 0.981 | 0.592 |
| 1 | A vs B(같은 표본) | treatment | 210 | 0.833 | 0.810 |
| 1 | A vs B(같은 표본) | finding | 210 | 0.838 | 0.776 |
| 1 | A vs B(같은 표본) | implementable | 210 | 0.805 | 0.526 |
| 1 | A vs B(같은 표본) | over_cleaning | 210 | 0.986 | 0.660 |
| 2 | 사람 vs A | treatment | 210 | 0.748 | 0.710 |
| 2 | 사람 vs A | finding | 210 | 0.833 | 0.778 |
| 2 | 사람 vs A | implementable | 210 | 0.819 | 0.550 |
| 2 | 사람 vs A | over_cleaning | 210 | 0.957 | 0.289 |
| 2 | 사람 vs B | treatment | 210 | 0.729 | 0.690 |
| 2 | 사람 vs B | finding | 210 | 0.762 | 0.678 |
| 2 | 사람 vs B | implementable | 210 | 0.800 | 0.447 |
| 2 | 사람 vs B | over_cleaning | 210 | 0.995 | 0.855 |
| 2 | A vs B(같은 표본) | treatment | 210 | 0.852 | 0.832 |
| 2 | A vs B(같은 표본) | finding | 210 | 0.862 | 0.805 |
| 2 | A vs B(같은 표본) | implementable | 210 | 0.871 | 0.692 |
| 2 | A vs B(같은 표본) | over_cleaning | 210 | 0.962 | 0.319 |

두 LLM은 같고 사람만 다른 줄(10절: 사람이 다시 판정)

| 단계 | 줄 | 네 열 모두 LLM 합의인 줄 |
|---|---|---|
| 1 | 39 | 142 |
| 2 | 44 | 145 |

사람(판정 전) vs 최종값

| 단계 | 열 | n | 일치율 | Cohen κ |
|---|---|---|---|---|
| 1 | treatment | 210 | 0.848 | 0.821 |
| 1 | finding | 210 | 0.810 | 0.733 |
| 1 | implementable | 210 | 0.757 | 0.274 |
| 1 | over_cleaning | 210 | 0.990 | 0.870 |
| 2 | treatment | 210 | 0.962 | 0.955 |
| 2 | finding | 210 | 0.976 | 0.969 |
| 2 | implementable | 210 | 0.971 | 0.915 |
| 2 | over_cleaning | 210 | 1.000 | 1.000 |
