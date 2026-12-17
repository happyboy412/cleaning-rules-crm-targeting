# CDNOW 명단 쌍 분해·무작위 교체 비교: 기준 (적용 전 고정, D47)

- 고정 시각: 이 파일을 커밋한 시점. 아래 결과는 모두 이 커밋 뒤에 계산함.
- 계기: 교수님 2026-12-17 22:39 KST 답(회의록 7장 댓글) ③ — 명단 쌍 분해와 무작위 교체 비교를 CDNOW에도 적용(적용 가능한 규칙만), 기준은 계산 전 커밋, 영국·Olist와 같은 표. 큰 변화 쌍이 없으면 그 사실만 보고.
- 성격: 결과를 본 뒤 추가한 탐색적·기술 분석. 이미 본 결과: CDNOW 규칙 효과 평균(output/external/cdnow_rule_effects.csv, 10개 모두 |평균 차이| ≤ 0.07%p), 영국·창 7개·Olist의 분해·무작위 교체 결과(D45·D46).

## 1. 자료와 시나리오 (code/18·22와 같음, 바꾸지 않음)
- CDNOW 학습 1997-01-01~1997-09-30, 평가 1997-10-01~1998-06-30, U = 학습기간 구매 고객 전부, k = ⌈0.1·U⌉, 금액 0 이하 행 제외(0단계).
- 적용 가능한 규칙 = S3 수량 상한(none / cap, 학습 행 수량 99.9% 분위)과 S4 중복(keep / drop). 취소(S1)·비상품(S2)은 해당 기록이 없어 적용 안 함 → 시나리오 4개 × 방법 5개 = 명단 20개.
- 명단 = targeting.select(주 분석과 같은 정렬·동점 해시). 포착률이 output/external/cdnow_metrics.csv와 같은지 먼저 확인(차이 < 1e-9, 다르면 멈춤).
- 입력: train_revenue = 기준 시나리오(none·keep) 학습 순매출(음수 → 0), next_revenue = 평가 매출 Y(음수 → 0).

## 2. 한 규칙만 다른 쌍 (외부 코드 그대로)
- code/external/targeting_audit.py의 compare()·audits()를 고치지 않고 불러 씀. 그 코드는 규칙 4개(3·2·2·2 수준)를 요구하므로 모듈 변수 RULES만 ("cap", "duplicates")로 바꿔 호출(계산식은 같음).
  → 방법마다 쌍 4개, 모두 20쌍. 지표 = delta_pp, replacements, transition_id, max_share_of_g(H), gross_train_pp, max_train_pp 등 외부 코드 그대로.
- 큰 변화 = |delta_pp| > 1. 0.5·2%p 기준 수도 같이 냄. 고유 교체 조합 = transition_id. peak 고객 = 큰 변화 쌍 교체 고객 중 평가 매출 최대(code/audit_extra.decomposition).

## 3. 무작위 교체 비교 (code/48과 같은 절차)
- 대상: 명단이 바뀐 고유 교체 조합 전부(대표 쌍 = transition_id마다 처음 나온 쌍).
- A 명단 순위(select와 같은 정렬)에서 실제 나간 고객의 A 안 순위 범위, 들어온 고객의 A 밖 순위 범위 안에서 같은 수를 비복원 무작위 교체, 2,000회, 시드 [20261217, 조합 번호, 2].
- 지표: |포착률 변화| 무작위 중앙값·95% 분위, p_upper(무작위 ≥ 실제 비율), 1%p 초과 확률, H. 주 보고 = 큰 변화 조합(있으면), 보조 = 바뀐 조합 전부 중 실제가 95% 분위를 넘는 비율. 검정 아님, 보정 없음.

## 4. 사전 탐지(학습기간 최대 교체 고객 매출 정렬)
- 20쌍뿐이라 예산 20% = 4쌍. 큰 변화 쌍이 3개 미만이면 risk_audit_definitions.md 4절대로 '판정 불가'로만 적음.

## 5. 세 자료 비교 표
output/reviewer_checks/cross_dataset_table.csv: 단위(영국 주 기간, Olist, CDNOW)마다 적용 규칙 수, 쌍 수, 명단이 바뀐 쌍, 고유 교체 조합, 큰 변화 쌍(>1%p), 큰 변화 고유 조합, 영향(peak) 고객 수,
큰 변화 조합 중 무작위 95% 분위 초과 수, 바뀐 조합 전체 중 95% 분위 초과 비율, 최대 |delta_pp|, 사전 탐지 recall(20%, max_train_pp) 또는 '판정 불가'. 영국·Olist 값은 기존 결과 파일(audit, audit_olist, review3)에서 읽음(다시 계산하지 않음).

## 결과 위치
output/reviewer_checks/audit_cdnow/ (input/은 고객 ID가 들어 git 제외). 코드 code/51_audit_cdnow.py. 다음 코드 번호 52.
