# 동등성 허용 범위 민감도 (결과 산출 뒤 추가, D49)

- 유효 반복 1989회, 효과 30개(항상 0 6개).

- ±0.5%p: 동등 원시 23/30, Holm 15/30 (항상 0 제외 9/24)
- ±1%p: 동등 원시 26/30, Holm 26/30 (항상 0 제외 20/24)
- ±2%p: 동등 원시 26/30, Holm 26/30 (항상 0 제외 20/24)
- ±1 대비 ±0.5에서 판정 바뀐 효과: bgnbd_spend S1 delete→match; bgnbd_spend S1 delete→signed; bgnbd_spend S2 include→exclude; past_sales S1 delete→match; past_sales S1 delete→signed; past_sales S1 signed→match; past_sales S2 include→exclude; purchase_days S1 delete→match; purchase_days S1 signed→match; purchase_days S2 include→exclude; rfm S1 delete→signed
- ±1 대비 ±2에서 판정 바뀐 효과: 없음

| method | rule | always_zero | mean | ci90_lo | ci90_hi | p_tost_0.5 | p_tost_1 | p_tost_2 | eq_0.5 | eq_holm_0.5 | eq_1 | eq_holm_1 | eq_2 | eq_holm_2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| bgnbd | S1 delete→match | False | -2.812 | -8.169 | 0.147 | 0.650 | 0.650 | 0.650 | False | False | False | False | False | False |
| bgnbd | S1 delete→signed | True | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | True | True | True | True | True | True |
| bgnbd | S1 signed→match | False | -2.812 | -8.169 | 0.147 | 0.650 | 0.650 | 0.650 | False | False | False | False | False | False |
| bgnbd | S2 include→exclude | False | -1.677 | -5.271 | 0.194 | 0.617 | 0.614 | 0.299 | False | False | False | False | False | False |
| bgnbd | S3 none→cap | True | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | True | True | True | True | True | True |
| bgnbd | S4 keep→drop | True | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | True | True | True | True | True | True |
| bgnbd_spend | S1 delete→match | False | 0.127 | -0.178 | 0.360 | 0.011 | 0.001 | 0.001 | True | False | True | True | True | True |
| bgnbd_spend | S1 delete→signed | False | 0.114 | -0.159 | 0.379 | 0.009 | 0.000 | 0.000 | True | False | True | True | True | True |
| bgnbd_spend | S1 signed→match | False | 0.013 | -0.124 | 0.069 | 0.001 | 0.001 | 0.001 | True | True | True | True | True | True |
| bgnbd_spend | S2 include→exclude | False | 0.203 | 0.001 | 0.358 | 0.007 | 0.001 | 0.001 | True | False | True | True | True | True |
| bgnbd_spend | S3 none→cap | False | -0.078 | -0.245 | 0.022 | 0.001 | 0.000 | 0.000 | True | True | True | True | True | True |
| bgnbd_spend | S4 keep→drop | False | 0.031 | -0.033 | 0.118 | 0.000 | 0.000 | 0.000 | True | True | True | True | True | True |
| past_sales | S1 delete→match | False | 0.251 | 0.049 | 0.509 | 0.056 | 0.000 | 0.000 | False | False | True | True | True | True |
| past_sales | S1 delete→signed | False | 0.371 | 0.075 | 0.718 | 0.229 | 0.005 | 0.000 | False | False | True | True | True | True |
| past_sales | S1 signed→match | False | -0.120 | -0.337 | 0.073 | 0.009 | 0.000 | 0.000 | True | False | True | True | True | True |
| past_sales | S2 include→exclude | False | 0.169 | -0.026 | 0.428 | 0.025 | 0.000 | 0.000 | True | False | True | True | True | True |
| past_sales | S3 none→cap | False | 0.061 | -0.000 | 0.166 | 0.000 | 0.000 | 0.000 | True | True | True | True | True | True |
| past_sales | S4 keep→drop | False | 0.047 | -0.018 | 0.140 | 0.000 | 0.000 | 0.000 | True | True | True | True | True | True |
| purchase_days | S1 delete→match | False | 0.077 | -0.043 | 0.346 | 0.023 | 0.001 | 0.000 | True | False | True | True | True | True |
| purchase_days | S1 delete→signed | True | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | True | True | True | True | True | True |
| purchase_days | S1 signed→match | False | 0.077 | -0.043 | 0.346 | 0.023 | 0.001 | 0.000 | True | False | True | True | True | True |
| purchase_days | S2 include→exclude | False | -0.195 | -0.652 | 0.151 | 0.112 | 0.004 | 0.001 | False | False | True | True | True | True |
| purchase_days | S3 none→cap | True | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | True | True | True | True | True | True |
| purchase_days | S4 keep→drop | True | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | True | True | True | True | True | True |
| rfm | S1 delete→match | False | -0.042 | -0.169 | 0.105 | 0.001 | 0.000 | 0.000 | True | True | True | True | True | True |
| rfm | S1 delete→signed | False | -0.131 | -0.282 | 0.009 | 0.005 | 0.000 | 0.000 | True | False | True | True | True | True |
| rfm | S1 signed→match | False | 0.088 | -0.026 | 0.226 | 0.001 | 0.000 | 0.000 | True | True | True | True | True | True |
| rfm | S2 include→exclude | False | -1.277 | -3.504 | 0.102 | 0.615 | 0.615 | 0.143 | False | False | False | False | False | False |
| rfm | S3 none→cap | False | -0.013 | -0.047 | 0.003 | 0.000 | 0.000 | 0.000 | True | True | True | True | True | True |
| rfm | S4 keep→drop | False | -0.013 | -0.063 | 0.032 | 0.001 | 0.000 | 0.000 | True | True | True | True | True | True |
