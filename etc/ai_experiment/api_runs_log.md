# RQ4 1단계 실행 기록 (시작·멈춤·이어 감)

이어 갈 때도 모델 ID·설정·프롬프트는 rq4_config.json(frozen) 그대로. 응답이 저장된 run은 다시 하지 않음.

- 2026-12-04 02:26:02 UTC / 11:26:02 KST: 실행 시작(이미 저장된 응답 5개)
- 2026-12-04 02:28:34 UTC / 11:28:34 KST: 일시적 오류로 멈춤, 60초 뒤 같은 설정으로 이어 감(1번째): 오류로 멈춤: L2_gemma_r06 ClientError: 429 RESOURCE_EXHAUSTED. {'error': {'code': 429, 'message': 'You exceeded your current quota, please check your plan and billing details. For more information on this error, head to: https://aistudio.google.com/docs/rate-limits. To monitor your current usage, head to / 저장된 응답 7개
- 2026-12-04 02:29:36 UTC / 11:29:36 KST: 일시적 오류로 멈춤, 120초 뒤 같은 설정으로 이어 감(2번째): 오류로 멈춤: L2_gemma_r06 ClientError: 429 RESOURCE_EXHAUSTED. {'error': {'code': 429, 'message': 'You exceeded your current quota, please check your plan and billing details. For more information on this error, head to: https://aistudio.google.com/docs/rate-limits. To monitor your current usage, head to / 저장된 응답 7개
- 2026-12-04 02:31:37 UTC / 11:31:37 KST: 일시적 오류로 멈춤, 240초 뒤 같은 설정으로 이어 감(3번째): 오류로 멈춤: L2_gemma_r06 ClientError: 429 RESOURCE_EXHAUSTED. {'error': {'code': 429, 'message': 'You exceeded your current quota, please check your plan and billing details. For more information on this error, head to: https://aistudio.google.com/docs/rate-limits. To monitor your current usage, head to / 저장된 응답 7개
- 2026-12-04 02:35:38 UTC / 11:35:38 KST: 일시적 오류로 멈춤, 480초 뒤 같은 설정으로 이어 감(4번째): 오류로 멈춤: L2_gemma_r06 ClientError: 429 RESOURCE_EXHAUSTED. {'error': {'code': 429, 'message': 'You exceeded your current quota, please check your plan and billing details. For more information on this error, head to: https://aistudio.google.com/docs/rate-limits. To monitor your current usage, head to / 저장된 응답 7개
- 2026-12-04 02:43:39 UTC / 11:43:39 KST: 일시적 오류로 멈춤, 900초 뒤 같은 설정으로 이어 감(5번째): 오류로 멈춤: L2_gemma_r06 ClientError: 429 RESOURCE_EXHAUSTED. {'error': {'code': 429, 'message': 'You exceeded your current quota, please check your plan and billing details. For more information on this error, head to: https://aistudio.google.com/docs/rate-limits. To monitor your current usage, head to / 저장된 응답 7개
- 2026-12-04 02:48 UTC / 11:48 KST: 연구자가 반복 대기를 중단. 원인: Gemma(gemma-4-31b-it)는 Gemini API Tier 1에서 분당 입력 16,000토큰 한도라 L2·L3 프롬프트(약 5.5만 토큰)를 한 번에 보낼 수 없음(대기로 해결 안 됨). L2_gemma_r06은 응답 없이 실패(error.json 보존). Gemma는 처리 방법을 정할 때까지 보류하고 나머지 4종을 같은 순서·설정으로 이어 감.
- 2026-12-04 02:48:32 UTC / 11:48:32 KST: 실행 시작(이미 저장된 응답 7개, 보류 모델 gemma)
- 2026-12-04 03:05:01 UTC / 12:05:01 KST: 실행 시작(이미 저장된 응답 17개, 보류 모델 claude_top,claude_mid,gpt_top,gemini_top)
- 2026-12-04 03:16:51 UTC / 12:16:51 KST: 1단계 끝(저장된 응답 52개)
- 2026-12-04 03:17 UTC / 12:17 KST: (위 '1단계 끝'은 Gemma 전용 실행의 끝) Gemma 30회 완료, 전부 Parasail에서 응답, 잘림 0. 다른 4종은 계속 실행 중.
- 2026-12-04 06:04:01 UTC / 15:04:01 KST: 멈춤(사람 확인 필요): 오류로 멈춤: L1_claude_top_r09 BadRequestError: 400 Your credit balance is too low to access the Anthropic API. Please go to Plans & Billing to upgrade or purchase credits. (request_id: req_011ChgBQCgVStbum6Td4yocA, path: /v1/messages, type: invalid_request_error) / 저장된 응답 129개
- 2026-12-04 06:58 UTC / 15:58 KST: Anthropic 잔액 부족으로 Claude 2종만 보류하고 GPT·Gemini를 같은 순서·설정으로 이어 감(L1_claude_top_r09는 응답 없이 실패, error.json 보존). Claude는 충전 후 이어 감.
- 2026-12-04 06:58:01 UTC / 15:58:01 KST: 실행 시작(이미 저장된 응답 129개, 보류 모델 gemma,claude_top,claude_mid)
- 2026-12-04 07:02 UTC / 16:02 KST: Anthropic 충전 확인(smoke claude_mid 통과), Claude 2종 남은 11회를 같은 순서·설정으로 이어 감.
- 2026-12-04 07:02:12 UTC / 16:02:12 KST: 실행 시작(이미 저장된 응답 130개, 보류 모델 gemma,gpt_top,gemini_top)
- 2026-12-04 07:17:39 UTC / 16:17:39 KST: 1단계 끝(저장된 응답 148개)
- 2026-12-04 07:20:10 UTC / 16:20:10 KST: 1단계 끝(저장된 응답 150개)
