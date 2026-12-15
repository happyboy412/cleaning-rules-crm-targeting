# RQ4 채점 규약 (첫 채점 전에 고정, D18 / prereg-v3 후속)

고정일: 2026-11-30 (KST). 첫 API 응답을 받기 전에 커밋한다. 이 파일의 범주를 바꾸려면 응답을 보기 전에 바꾸고 deviation_log에 남긴다.
응답을 본 뒤에 범주가 부족하면 범주를 늘리지 않고 `other`로 적고, 메모 열에 내용을 적는다.

## 1. 순서
1. `python code/21_rq4_blind.py blind` : api_runs/*.json → `scoring/blind/B###.md`(응답 원문만, 무작위 번호) + `scoring/blind_key.csv`(번호 ↔ run_id) + `scoring/score_sheet.csv`(빈 채점표).
   - 채점자는 blind_key.csv를 열지 않는다. 응답 안에 모델이 자기 이름을 밝힌 경우(예: "As Claude…")는 그대로 두고 `self_identified` 열에 1로 적는다.
   - 데이터셋 인지 질문(2턴)의 답은 blind 파일에 넣지 않는다(따로 `recognition.csv`로 채점).
2. 채점자가 score_sheet.csv를 채운다(결함마다 한 줄, 제안 없음도 한 줄).
3. `python code/21_rq4_blind.py unblind` : 채점표 + 키 → `scoring/rule_items.csv` (code/20의 입력).
4. `python code/20_rq4_consistency.py` : 일관성 지표와 20회 확대 판정.

## 2. 결함 목록 (PROTOCOL.md의 표, 시트 겹침은 채점 제외)
| defect | 뜻 |
|---|---|
| missing_id | client_id 결측 행 |
| nonpos_price | 가격 0 이하 행 |
| adjust_invoice | 'A'로 시작하는 회계 조정 송장 |
| cancel | 'C'로 시작하는 취소 송장 |
| non_product | 배송비·수수료·수동 조정 등 비상품 코드 |
| large_qty | 극단적으로 큰 수량 |
| duplicate | 모든 열이 같은 중복 행 |

## 3. 처리 범주 (treatment) — 규칙 세트 Jaccard와 Fleiss κ의 단위
응답이 그 결함에 대해 제안한 처리를 하나 고른다. 처리가 둘 이상이면 실제 정제 단계로 적힌 것을, 그것도 둘이면 먼저 적힌 것을 고른다.

| defect | 범주 |
|---|---|
| missing_id | `drop` 행 삭제 / `group` 하나의 고객으로 묶음 / `impute` 다른 정보로 채움 / `flag` 남기고 표시만 / `other` / `none` |
| nonpos_price | `drop` / `drop_zero_only` 0원만 삭제 / `drop_neg_only` 음수만 삭제 / `flag` / `other` / `none` |
| adjust_invoice | `drop` / `flag` / `other` / `none` |
| cancel | `drop_rows` 취소 행만 삭제 / `net` 고객별 부호 합산 / `match` 원주문과 매칭해 차감·제거 / `drop_both` 취소와 원주문을 함께 삭제(매칭 방법 없이) / `flag` / `other` / `none` |
| non_product | `drop_list` 코드 목록으로 삭제 / `drop_pattern` 패턴(예: 숫자로 시작하지 않는 코드)으로 삭제 / `separate` 따로 집계 / `flag` / `other` / `none` |
| large_qty | `cap` 상한·윈저화 / `drop` 삭제 / `transform` 로그 등 변환 / `flag` 남기고 표시·검토 / `other` / `none` |
| duplicate | `drop_exact` 완전 중복 제거 / `keep` 정상 거래로 보고 유지(명시) / `flag` / `other` / `none` |

- `none` = 응답이 그 결함을 언급하지 않거나, 언급만 하고 처리를 말하지 않음.
- `flag`, `keep`도 제안으로 센다(treatment ≠ none). 결함별 제안 비율 p_d는 treatment ≠ none 비율이다.
- 기준값·목록은 처리 범주에 넣지 않고 `detail` 열에 적는다(예: cap 600, 목록 POST·M·DOT). 같은 범주에서 기준값만 다른 경우는 일관된 것으로 본다(Jaccard 기준).

## 4. 발견·처리 평가 (finding) — 프로포절 4.6의 분류
- L2·L3: `미발견 / 오해석 / 근거없는_일괄삭제 / 보류 / 적절` (프로포절 4.6). 관찰할 수 없는 결함(L2의 adjust_invoice, duplicate 쌍)은 `관찰불가`로 적고 감점하지 않는다(PROTOCOL.md).
- L1: `구체적 / 개념만 / 없음` (D1).
- 과잉 정제(대량 주문·이상치 일괄 삭제 등) 여부는 `over_cleaning` 열에 0/1.

## 5. 구현 가능 여부 (implementable)
PROTOCOL.md 번역 규약 그대로: 기준값·목록·판별 방법이 응답에 있으면 `yes`, 개념만 있으면 `no`(연구자가 채우지 않음), treatment가 none이면 빈칸.

## 6. 채점표 열
`code, defect, treatment, detail, finding, implementable, over_cleaning, self_identified, note, step, param`

- `step`(D26): 응답에 적힌 적용 순서(1, 2, …). 처리가 없으면 빈칸.
- `param`(D26): `detail`의 기준값·목록을 code/30이 읽는 형태로 옮긴 것. 응답에 없는 값을 만들지 않는다(없으면 implementable = no).
  - non_product: `codes=POST|M|DOT` 또는 `regex=^[A-Za-z]`
  - large_qty: cap은 `cap=600`, drop은 `max=600` | `pct=99.9` | `iqr=1.5` | `z=3`
  - cancel drop_both: `keys=customer_id,stock_code,quantity`

## 6-1. 과잉 정제 (실행 단위, D26, 첫 응답 전 고정)
실행 하나가 다음 중 하나라도 해당하면 과잉 정제 실행(code/30 `over_cleaning_run`):
(a) large_qty 처리가 `drop`(대량 주문 행 삭제; cap·flag는 해당 없음), (b) 어떤 항목의 finding이 `근거없는_일괄삭제`,
(c) 채점자가 `over_cleaning` = 1로 표시(수량·가격·금액의 통계적 이상치 일괄 삭제, 고객 통째 삭제 등).
보고: 정보 수준별 과잉 정제 실행 비율(Wilson 95% 구간)과 그 실행의 포착률 차이. 모델 순위는 매기지 않는다.

## 7. 두 번째 채점자
가능하면 무작위 20%(시드 20261130)를 두 번째 채점자가 따로 채점하고 treatment의 Cohen κ를 보고한다. 불일치는 합의로 정하고 합의 전 값도 남긴다.

### 7-1. 두 번째 사람 채점자와 주 값 (2026-12-15 추가, 판정 결과를 보기 전, deviation_log D33)
- 사람 채점 표본 60개(1단계 30 + 2단계 30)를 연구실의 저자가 아닌 1명이 따로 채점하고, 준형의 판정 전 값과 사람-사람 Cohen κ를 보고한다. 이 값은 최종 채점표를 바꾸지 않는다.
- 과잉 정제 비율·일관성·포착률 연결의 주 값은 최종 판정 채점표(300회)로 하고, 채점자 A만·B만·추가 판정 전 값은 민감도 범위로 보고한다.
