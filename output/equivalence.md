# 규칙 효과의 동등성 검정 (D20, 사후 결정)

판정: TOST = 90% 부트스트랩 구간이 [−Δ, +Δ] 안(α = 0.05). 95% = 95% 구간이 [−Δ, +Δ] 안. 주 한계 Δ = 1%p.

| 자료 | 효과 수 | 0을 포함하지 않음(95%) | TOST 동등 Δ=0.5 | Δ=1 | Δ=2 | 95% 구간 동등 Δ=1 |
|---|---|---|---|---|---|---|
| OnlineRetailII | 30 | 1 | 23 | 26 | 26 | 26 |
| CDNOW | 10 | 0 | 10 | 10 | 10 | 10 |
| Olist | 30 | 0 | 15 | 26 | 29 | 23 |
| CompleteJourney | 10 | 1 | 6 | 8 | 10 | 8 |

## Δ = 1%p에서 동등으로 판정되지 않은 효과

| 자료 | 방법 | 규칙 | 추정(%p) | 90% 구간 | 95% 구간 |
|---|---|---|---|---|---|
| OnlineRetailII | bgnbd | S1 delete→match | -2.83 | [-6.90, +0.10] | [-8.33, +0.19] |
| OnlineRetailII | bgnbd | S1 signed→match | -2.83 | [-6.90, +0.10] | [-8.33, +0.19] |
| OnlineRetailII | bgnbd | S2 include→exclude | -1.80 | [-5.28, +0.18] | [-5.60, +0.26] |
| OnlineRetailII | rfm | S2 include→exclude | -1.84 | [-3.53, +0.09] | [-3.76, +0.12] |
| Olist | bgnbd_spend | S1 all→delivered | +1.76 | [-0.60, +1.33] | [-0.68, +1.76] |
| Olist | past_sales | S1 all→delivered | +0.66 | [+0.03, +1.13] | [-0.13, +1.21] |
| Olist | past_sales | S2 include→exclude | -0.55 | [-1.98, +0.27] | [-2.12, +0.44] |
| Olist | rfm | S2 include→exclude | +0.80 | [-0.82, +2.99] | [-0.87, +3.10] |
| CompleteJourney | bgnbd | S2 include→exclude | -1.19 | [-1.77, -0.34] | [-2.01, -0.03] |
| CompleteJourney | purchase_days | S2 include→exclude | -1.08 | [-1.74, -0.07] | [-1.91, +0.08] |
