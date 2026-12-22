# 큰 변화 전 쌍의 순위 경로 (결과 산출 뒤 추가, 탐색적·기술)

- 정의: etc/review6_rank_paths_definitions.md (계산 전 커밋 22257f8). 대표 쌍 4개 재현 확인.

| unit | direction | method | rule | first_cross | pairs | transitions | customers | recross | refit_changes_selection | refit_move_min | refit_move_max |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Olist | a_to_b | bgnbd_spend | cancellation | refit | 16 | 14 | 95535 | 0 | 16 | -294 | 221 |
| Olist | b_to_a | bgnbd_spend | cancellation | refit | 16 | 14 | 95535 | 0 | 16 | -217 | 303 |
| main | a_to_b | bgnbd | cancellation | own | 16 | 2 | 17450 | 0 | 0 | -1 | 1 |
| main | a_to_b | bgnbd | non_product | own | 12 | 2 | 12415 | 0 | 0 | 1 | 1 |
| main | a_to_b | rfm | non_product | own | 12 | 9 | 12415 | 0 | 0 | -2 | 2 |
| main | b_to_a | bgnbd | cancellation | own | 16 | 2 | 17450 | 0 | 0 | -1 | 1 |
| main | b_to_a | bgnbd | non_product | own | 12 | 2 | 12415 | 0 | 0 | -4 | -2 |
| main | b_to_a | rfm | non_product | own | 12 | 9 | 12415 | 0 | 0 | -5 | 3 |
