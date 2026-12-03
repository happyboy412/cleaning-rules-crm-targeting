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

## 모델 후보 4종 → D26에서 5종으로 변경(아래 D26 절) (최종 ID는 키 확보 후 `19 list-models`로 확정, 응답 보기 전 frozen=true 커밋)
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

## 추가 점검 (2026-12-01 밤, D25)
| 항목 | 결과 |
|---|---|
| 키 없이 전체 경로 점검 | `19 mock-test` 추가: 가짜 SDK로 회사별 호출 함수(Anthropic·OpenAI·Google 2종)를 거쳐 plan_stage1 120회를 임시 폴더에 기록 → 필수 기록 항목(설정, 프롬프트·설정 SHA-256, 시작 시각 UTC·KST, 응답 모델 버전, SDK, 1·2턴 원문) 누락 0 → `21 blind`로 가린 응답 120개 생성까지 통과. 실제 api_runs 폴더는 건드리지 않음 |
| 모델 ID·실행일 고정 | `19 freeze --ids claude=…,gpt=…,gemini=…,gemma=…` 추가: 4종 ID 기입, frozen=true, 고정 시각(UTC·KST)을 rq4_config.json에 기록. 응답을 보기 전에 실행하고 바로 커밋 |
| 요청 설정 검사 | 가짜 SDK가 요청마다 확인: Claude는 adaptive thinking·effort 지정·temperature 미전송, OpenAI는 store=false, Google 2종은 temperature 1.0 |

### 위험: Gemma 입력 길이
- L2·L3 프롬프트는 각각 약 86,000·88,000자(표본 CSV 포함)로 수만 토큰 규모. Gemini API의 Gemma는 분당 입력 토큰 한도가 작게 걸려 있을 수 있어 L2·L3 요청이 거절될 가능성 있음(한도 수치는 키 확보 뒤 콘솔에서 확인).
- 대응(응답 보기 전에 정하고 수정 기록에 남김): ① `19 smoke --models gemma`가 아니라 실제 L2 길이로 1회 시험해야 확인 가능하므로, frozen 전 L2 프롬프트 1회 호출을 "길이 점검"으로만 하고 응답은 분석에서 제외 ② 거절되면 같은 Gemma 가중치를 다른 호스팅(예: Vertex AI, 저가 추론 API)으로 호출하는 경로 추가 ③ 그래도 안 되면 공개 모델을 다른 계열로 바꾸는 것은 교수님 확인 필요.

## 실행 당일 순서 (키 받은 뒤, 약 30분)
1. 환경 변수 3개 등록 → `python code/19_rq4_api_runner.py list-models`
2. 모델 ID 결정 → `freeze --ids ...` → `git commit`(수정 기록 D번호)
3. `smoke` (모델당 1회, 약 $0.3) → 실패 시 설정만 고치고 다시 freeze
4. `run --stage 1 --dry-run` → `run --stage 1` (120회)
5. `python code/21_rq4_blind.py blind` → 채점 → `unblind` → `python code/20_rq4_consistency.py`

## D26 (2026-12-02): 보고 원칙·모델 5종·포착률 연결
- 보고: 모델 우열 비교 아님. 정보 수준별(모델 합산)로 ① 반복 간 일관성(Jaccard·Fleiss κ, code/20) ② L1→L3 변화 ③ 과잉 정제 제안 비율과 그 실행의 포착률 차이(code/30). 등급(최상위·중간·공개 가중치)별 값은 원고 부록 C(탐색적).
- 모델: claude_top = claude-fable-5-2, claude_mid = claude-sonnet-5-5, gpt_top·gemini_top = 실행일 각 사 최상위(list-models로 확인 후 freeze), gemma. 1단계 150회.
- 실행 순서: list-models → `freeze --ids claude_top=claude-fable-5-2,claude_mid=claude-sonnet-5-5,gpt_top=…,gemini_top=…,gemma=…` → 커밋(수정 기록 D번호) → smoke → `run --stage 1 --dry-run` → run → 21 blind → 채점(step·param 포함) → 21 unblind → 20 → 30.
- 비용(상한): 10회 Anthropic 약 $24.6, OpenAI 약 $22(가정), Google 약 $9.8. 회사당 $20이면 Anthropic·OpenAI가 모자랄 수 있음 → 충전액은 교수님 확인. 실행 전 각 콘솔 사용 한도 설정.
- 검증: code/30 --selftest(연구자 기준 규칙 → 기준 포착률 완전 재현), code/19 mock-test 150회, code/21 --selftest 통과.

## 12/03 실행 전 재점검
- 현행 실행 절차: `실험절차_API_2026-12-04.md`(예전 `실험절차_한장.docx`는 대화형 18회용으로 폐기).
- `.env`(키 3개)를 .gitignore에 등록, code/19가 저장소 루트 `.env`를 자동으로 읽음(값 출력 없음, 기존 환경 변수 우선).
- code/19에 출력 잘림 기록(`turn1_stop`, `turn1_truncated`) 추가: 잘려도 재시도하지 않고 기록만 함(조건 불변).
- code/19 `check-limits` 추가: 생성 없이 L1~L3 토큰 수와 입력 한도 비교(Gemma 입력 한도 위험 사전 확인).
- 충전액: Anthropic $30, OpenAI $25, Google $20 → 10회 상한 추정(각 $24.6, $22, $9.8) 안.
- 실행 순서: list-models → freeze → 커밋 → smoke → check-limits → dry-run → run --limit 5 → run.

