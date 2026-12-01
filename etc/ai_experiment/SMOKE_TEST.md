# RQ4 소량 호출 검증 절차 (2026-12-01, D21)

지도교수 지시(2026-12-01): API 예산 확정 전까지 소량 호출로 파이프라인만 검증.

원칙
- 연구 프롬프트(L1~L3)는 보내지 않음. 중립 문장("Reply with exactly one word: OK") 1회 × 모델 4종 = 최대 4회(각 2턴, 요청 8건).
- 결과는 `etc/ai_experiment/smoke_runs/`에 따로 저장, 분석·일관성 지표에 쓰지 않음. 본 실행 기록 `api_runs/`와 섞이지 않음.
- 키는 환경 변수(`ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`)로만 전달. 기록 파일에 키 없음.

순서 (키 도착 당일)
1. `python code/19_rq4_api_runner.py list-models` → GPT·Gemini·Gemma 모델 ID 확인, `rq4_config.json`에 기입(아직 frozen=false).
2. `python code/19_rq4_api_runner.py smoke` → 모델별 [통과]/[실패] 확인. 확인 항목: 키 인증, 모델 ID, 샘플링 설정(추론 강도·temperature·최대 출력 길이) 수용, 2턴 대화, 응답 모델 버전·토큰 수·시각·SDK 기록.
3. 실패 시 설정 수정 → 2 반복. 수정 내용은 deviation_log에 기록(본 응답을 보기 전이므로 사전 고정 원칙 위반 아님).
4. 전부 통과 → `run --stage 1 --dry-run`으로 120회 요청 내용 점검 → `frozen=true` 커밋(D번호 기록) → 예산 확정 뒤 `run --stage 1`.

가짜 응답으로 점검 완료(2026-12-01): 성공 3건·실패 1건 시나리오에서 기록 항목 판정과 실패 표시 정상.
