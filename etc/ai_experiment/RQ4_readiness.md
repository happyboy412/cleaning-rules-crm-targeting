# RQ4 실행 직전 점검 (2026-12-01, API 키 없이 확인 가능한 범위)

## 완료(확인함)
| 항목 | 결과 |
|---|---|
| 실행 계획 | plan_stage1.csv 120회(4모델 × L1~L3 × 10회, 시드 섞음), prereg-v3 커밋(6289e82)에 포함 |
| 요청 내용 건식 점검 | `19 run --stage 1 --dry-run` 120회 모두 생성, 프롬프트 SHA-256 앞자리 L1 74d47a0d, L2 64c3a68c, L3 8ab7bc0d |
| 일관성 지표·20회 확대 판정 | `20 --selftest` 통과 |
| 가리기·채점·되돌리기 | `21 --selftest` 통과(blind → 채점 → 2단계 추가 → unblind → 20 판정) |
| 소량 호출 검증 명령 | `19 smoke` 추가, 가짜 응답으로 통과·실패 판정 확인(SMOKE_TEST.md) |
| 비용 추정 | `26_rq4_cost_estimate.py` → cost_estimate.md: 1단계 약 $15, 20회 확대 시 약 $31, 권장 상한 약 $46 |
| Claude 설정 | claude-sonnet-5-5, adaptive thinking, effort high, temperature 미전송(이 모델은 기본값 외 temperature를 받지 않음). 서버 측 대체 모델(fallback)은 쓰지 않음(다른 모델 응답이 섞이면 조건이 바뀜) → 거절 응답은 그대로 기록 |

## 모델 후보 4종 (최종 ID는 키 확보 후 `19 list-models`로 확정, 응답 보기 전 frozen=true 커밋)
| key | 회사 | 후보 | 고정 설정 |
|---|---|---|---|
| claude | Anthropic | claude-sonnet-5-5 (확정) | effort high |
| gpt | OpenAI | 중간 등급 현행 추론 모델 | reasoning effort medium, temperature 받으면 1.0 |
| gemini | Google | Gemini 현행 Pro 등급 | temperature 1.0 |
| gemma | Google(공개 가중치) | Gemma 계열 지시형(Gemini API) | temperature 1.0 |
- 공개 가중치 대안: Gemma를 Gemini API로 쓸 수 없으면 Qwen·Llama 계열 지시형을 저가 API로 호출(실행기에 호출 경로 추가 필요, 응답 보기 전 결정·기록).
- 무료 등급 주의: 무료 등급은 입력이 서비스 개선에 쓰일 수 있음(각 회사 약관 확인). 공개 자료라 개인정보 문제는 없으나 기록에 남김.

## 남은 일(키·예산 필요)
1. [준형] API 키 3개(ANTHROPIC_API_KEY, OPENAI_API_KEY, GEMINI_API_KEY)를 클라우드 환경 변수로 등록, 콘솔 사용 한도 설정
2. `19 list-models` → rq4_config.json model_id 기입 → `19 smoke`(약 $0.3) → 실패 시 설정만 수정
3. `19 run --stage 1 --dry-run` 재확인 → frozen=true 커밋(수정 기록) → 교수님 예산 답변 뒤 `19 run --stage 1`
4. `21 blind` → 채점(두 번째 채점자 30%) → `21 unblind` → `20` 확대 판정
