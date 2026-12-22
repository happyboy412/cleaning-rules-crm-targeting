# 일자별 수정 기록 (한국 시간 기준)

수업 제출이나 논문 부록 B를 쓸 때 이 파일에서 날짜별로 가져다 쓰면 됩니다.
- 무엇을 왜 바꿨는지는 etc/deviation_log.md(D1~), 코드 이력은 git log에 더 자세히 있습니다.
- 커밋 해시는 로컬 git 저장소(프로젝트 폴더) 기준이며 GitHub에 올려도 그대로 유지됩니다.
- 시점 표기: "주 지표 전/후" = 24개 시나리오 × 5개 방법의 포착률·Jaccard를 처음 계산한 2026-11-25 18:15 KST(커밋 0a6c964) 기준.

---

## 2026-11-25 (수)

| 시각(KST) | 한 일 | 이유 | 파일 | 커밋 | 주 지표 전/후 |
|---|---|---|---|---|---|
| 16:06 | 사전 고정: 프로포절(최종 피드백 6개 반영본), 사전 예측표, rules_config.py, AI 실험 규약을 커밋하고 태그 prereg-v1을 붙임 | 평가기간 결과를 보기 전에 정했다는 증거 | etc/202232044_임준형_프로포절.docx, code/rules_config.py, etc/ai_experiment/PROTOCOL.md | d10cdbd (태그 prereg-v1) | 전 |
| 16:20 | 비상품(S2) 코드 최종 목록 확정(PADS, SP1002, DCGS*는 상품으로 판정) | 프로포절에 "프로파일링으로 확정"으로만 되어 있었음. 학습기간 자료만 보고 정함 | code/rules_config.py | 8e9903f | 전 |
| 16:20 | 24개 정제 시나리오 학습기간 데이터 생성 코드(05)와 검증 19개 항목 | 4.1~4.2 규칙 적용 | code/05_make_scenarios.py, output/scenarios_check.md | 8e9903f | 전 |
| 17:55 | 수정 기록 D1~D7: L1 채점 방식, L2 표본 200→1,000행, 상한 600 근거 문장, 상한 가설 수치화, RFM 5분위 동점 처리, 68명 U 유지와 U' 민감도 추가, 용어 | 리뷰 대응 | etc/deviation_log.md, code/rules_config.py, etc/ai_experiment/PROTOCOL.md, code/06_review_checks.py | 56d3a78 | 전 |
| 18:15 | 평가 실적 Y, 5개 방법 상위 10% 선정, Jaccard·포착률(주 지표) 산출 | 4.3~4.4 | code/07_targets_and_metrics.py, output/metrics.csv, output/metrics_report.md | 0a6c964 | 이 시점이 주 지표 산출 |
| 18:15 | D8: BG/NBD를 R CLVTools 대신 Python으로 구현(같은 모형, lifetimes와 결과 일치 확인). 동점 해시 seed, 기준일, Y 계산 세부 명시 | 실행 환경에서 CRAN 접속이 막혀 CLVTools 설치 불가 | code/bgnbd.py, code/cleaning.py, etc/deviation_log.md | 0a6c964 | 정한 것은 전, 커밋은 결과와 함께 |

## 2026-11-26 (목)

| 시각(KST) | 한 일 | 이유 | 파일 | 커밋 | 주 지표 전/후 |
|---|---|---|---|---|---|
| 00:41 | 부트스트랩 200회 신뢰구간, 분해 회귀(주효과 5 + 이원 상호작용 9), 사양 곡선, 민감도 분석(타깃 5%·20%, 평가기간 상위 고객 1~2명 제외, U', 상한 144) | 4.5 | code/08_bootstrap_and_sensitivity.py, output/inference_report.md, output/figures/spec_curve.png | ad6fc80 | 후 |
| 00:41 | D9: BG/NBD 수렴 판정 기준 변경(경계 해를 수렴으로 인정) | 부트스트랩 1차 실행에서 200회 중 55회가 빠졌는데, 실패가 아니라 명단이 같은 경계 해였음 | code/bgnbd.py, etc/deviation_log.md | ad6fc80 | 후 (주 지표 값은 바뀌지 않음) |
| 00:41 | 선정 코드를 공통 함수(targeting.py)로 정리, 05에 상한 값 인자 추가(144 민감도용) | 08이 같은 선정 절차를 쓰도록 | code/targeting.py, code/07_targets_and_metrics.py, code/05_make_scenarios.py | ad6fc80 | 후 (07·05 결과가 같음을 해시로 확인) |
| 00:53 | 프로포절 개정(D10): 개정일, 3절 표본 수치, 비상품 칸, 4.5 민감도·도구·사전 등록, 4.6 정보 수준·채점, 부록 A(비상품 목록), 부록 B(변경 9건 표). 초안 중 기록과 다른 5곳(R→Python, 정규화 안 함, U' 시점, 부트스트랩 이미 산출, 커밋 순서)을 고침. 태그 prereg-v2 | 사전 고정 뒤 바뀐 것을 문서에 반영하고, RQ4 본 실험 전에 고정 | etc/202232044_임준형_프로포절.docx, etc/deviation_log.md, etc/proposal_revision_check_20261126.md | 69ca938 (태그 prereg-v2) | 후 (결과 값은 바뀌지 않음) |
| 01:08 | 교체 고객 분석: 기준 대비 들어오고 나간 고객의 취소율·구매 규모·비상품 비중·구매 간격 비교 | 4.4 | code/09_replacement_analysis.py, output/replacement_report.md | 6e11ae3 | 후 |
| 01:08 | 추가 분석 3개: 첫 관측 2010-03 이후 고객만, BG/NBD × Gamma-Gamma, 무작위 삭제 대조 100회 | 4.5 '여유가 있으면' | code/10_extra_analyses.py, output/extra_analyses.md | 6e11ae3 | 후 |
| 01:08 | AI 실험 L2·L3 프롬프트(표본 1,000행, seed 20261125)와 L2 표본 결함 기록, PROTOCOL.md에 반영 | RQ4 본 실험 준비 | code/11_make_llm_prompts.py, etc/ai_experiment/L2_prompt.txt, L3_prompt.txt, L2_sample_defects.md | 6e11ae3 | RQ4 실행 전 |
| 01:08 | D11: 위 세 작업의 구현 세부 기록 | 구현 명세 | etc/deviation_log.md | 6e11ae3 | 후 |
| 12:41 | 탐색적 분석 D12: 취소 후 재주문 고객 수·비율, 다음 해 매출, 상위 10% 명단 포함률, 규모(총구매액 10분위) 보정 비교 | 교수님 미팅(2026-11-26) 숙제 3 | code/12_cancel_reorder.py, output/cancel_reorder.md, etc/deviation_log.md | bf298e6 | 후 (탐색적, 주 분석 불변) |
| 13:32 | D13 표현 통일: 프로포절의 '사후 매출 포착 성능'을 '다음 해 고매출 고객 구분 성능'(포착률·적중률)으로 6곳 바꿈 | 교수님 미팅(2026-11-26) 피드백 | etc/202232044_임준형_프로포절.docx, etc/deviation_log.md | 161dbb5 | 후 (단어만, 값 불변) |
| 13:32 | D13 정제 변동의 크기: 포착률 범위를 £·교체 인원으로 바꾸고 방법 차이·표본 변동과 비교. 원고 파일을 처음 만들고 2장 용어, 4.1절 작성 | 교수님 미팅 피드백 "변동이 충분히 큰가" | code/13_variation_magnitude.py, output/variation_magnitude.md, 202232044_임준형_Manuscript.docx | 161dbb5 | 후 (새 추정 없음) |
| 16:27 | 연구 전체 설명서 작성: 배경, 선행연구, 기간 분할, 규칙 4개·24개 시나리오, 방법 5개, 지표, RQ, 분석 방법, 결과, 변동 크기, 재주문, AI 실험, 사전 고정, 한계, 용어집, 예상 질문 (타깃 5% 정정 포함) | 준형 님 요청(연구 이해용) | etc/202232044_임준형_연구설명.docx | a6e206c | 후 (설명 문서, 값 불변) |
| 16:57 | D14 계획서 보강: 1절에 가치 기반 선정 대 업리프트 문단, 5절에 한계 2행(증분 매출 미측정, 기간 분할 1회), 참고문헌 교정(DOI·호수, CleanML 제목, 새 문헌 4편) | 교수님 미팅 피드백(인트로 근거) | etc/202232044_임준형_프로포절.docx, etc/reference_check_20261126.md | 6ddc8e2 | 후 (분석 계획·값 불변) |
| 16:57 | D14 원고 초안: 서론, 자료와 방법, 결과 4.1~4.6(방법별 성능, 명단 안정성, 규칙 효과·분해 회귀·사양 곡선, 교체 고객, 민감도, 변동 크기), 한계, 참고문헌. "모든 규칙 효과 구간이 0 포함" 표현 정정 | 원고 작성 | 202232044_임준형_Manuscript.docx, etc/deviation_log.md | 6ddc8e2 | 후 (새 분석 없음) |
| 19:46 | D15 LLM 실험 전 전체 점검: 파이프라인 재실행(결과 동일), 09·12 금액 반올림(병렬 합산 오차), pandas 독립 재계산 17항목 모두 일치 | 준형 님 요청 "LLM 전에 위에서부터 오류 찾고 검증" | code/09_replacement_analysis.py, code/12_cancel_reorder.py, code/14_audit_independent_check.py, output/audit_independent_check.md | f3bb19a | 후 |
| 19:46 | D15 RQ1 보완: 규칙 하나만 바꿨을 때 교체 인원·Jaccard·적중률 차이, 아무 두 시나리오 사이 최대 교체(과거 매출 23명) | RQ1 "어떤 규칙이 명단을 가장 많이 바꾸나"에 직접 답하는 표가 없었음 | code/15_rq1_rule_list_change.py, output/rq1_rule_list_change.md | f3bb19a | 후 |
| 19:46 | D15 문서 정정: 원고 0.01%p → 0.02%p, '최대 18명'에 '기준 대비' 추가, 표 3 추가(표 번호 이동), 설명서 같은 곳 수정 | 숫자 대조 결과 | 202232044_임준형_Manuscript.docx, etc/202232044_임준형_연구설명.docx | f3bb19a | 후 |
| 19:46 | D15 RQ4 계획 변경: ChatGPT L1 run1 제외, 대화형 18회 모두 새로 실행. 한 장 절차서·기록 양식·PROTOCOL 갱신, 프로포절 4.5·부록 B 반영, 프롬프트 누설 점검 기록 | 준형 님 "L1부터 다시 18번" | etc/ai_experiment/실험절차_한장.docx, RUN_TEMPLATE.md, PROTOCOL.md, L1_chatgpt_free_run1.md, etc/202232044_임준형_프로포절.docx | f3bb19a | 후 |
| 22:58 | D16 기간 분할 민감도: 12개월 학습·6개월 평가 7개 창(한 달씩 이동). 주 분석 기간으로 같은 함수가 metrics.csv를 그대로 재현함을 먼저 확인 | 교수님 제안 ③ | code/16_window_slide.py, output/window_slide.md | 6b2547b | 후 |
| 22:58 | D16 독립 데이터: CDNOW·Olist·Complete Journey 다운로드(SHA-256 기록), 명세를 결과 전에 커밋, 같은 5개 방법으로 재현 분석 | 교수님 제안 ①(SCI용 독립 데이터) | code/17_download_external.py, code/18_external_replication.py, etc/external_replication_spec.md, output/external/ | 47ab61f, e66897c, 6b2547b | 후 |
| 22:58 | D16 RQ4 확대 설계안(API, 4개 모델 × 3수준 × 10회, 비용 추정), 무료 웹 18회 보류 | 교수님 제안 ② | etc/ai_experiment/RQ4_v3_design.md, PROTOCOL.md | 6b2547b | 후 |
| 23:23 | 연구 설명서 갱신: 실험 전 점검(D15), 교수님 SCI 제안과 기간 분할·독립 데이터 결과(12장 신설), RQ4 API 설계(13.5), 사전 고정 v3 계획, D14~D16, 할 일, 예상 질문 7개 추가 (19 → 24쪽) | 준형 님 요청 | etc/202232044_임준형_연구설명.docx | de8a062 | 후 |

## 2026-11-27 (금)

| 시각(KST) | 한 일 | 이유 | 파일 | 커밋 | 주 지표 전/후 |
|---|---|---|---|---|---|
| 10:58 | D17 계획서·원고에 D16 결과 반영: 기간 분할 7개 창(원고 4.7, 표 8·9), 독립 데이터 3종(4.8, 표 10), RQ4 API 설계(4.9, 모델 후보·미확정), 한계·사전 등록 문장 갱신 | 준형 님 요청(수정 내용이 문서에 반영됐는지) | etc/202232044_임준형_프로포절.docx, 202232044_임준형_Manuscript.docx, etc/deviation_log.md | fd315b9 | 후 |
| 11:03 | 원고 생성 스크립트(make_manuscript.js)와 참고문헌 목록을 저장소에 보관. 저장소 사본으로 만든 원고 본문이 실제 원고와 같음을 확인 | 원고를 나중에 다시 만들 수 있게(코드 보관 규칙) | code/docs/make_manuscript.js, code/docs/refs.txt | 01256e7, 285b47c | 해당 없음 |

## 2026-11-30 (월)

| 시각(KST) | 한 일 | 이유 | 파일 | 커밋 | 주 지표 전/후 |
|---|---|---|---|---|---|
| 00:35 | D18 지도교수 확인 반영: 독립 자료 구성 확정(CJ 주 재현, CDNOW·Olist 부록), Complete Journey 이용 조건 확인 기록, RQ4 설계 확정(4종 × 3수준 × 10회, 20회 확대 기준 사전 고정), API 실행기·일관성 지표 코드, 계획서·원고 갱신, 태그 prereg-v3 | 지도교수 피드백 | etc/data_license_check.md, etc/ai_experiment/RQ4_v3_design.md, rq4_config.json, plan_stage1.csv, code/19·20, 프로포절, Manuscript, code/docs/make_manuscript.js | fd6aa5e (prereg-v3) | 해당 없음(RQ4 실행 전) |
| 00:44 | Manuscript.docx 본문·표를 Google Docs "Manuscript" 문서에 올림(그림은 자리 표시 문단, Word 파일에 있음). Word 원고가 원본이고 Google 문서는 진행 확인용 사본 | 지도교수 요청(진행 상황 확인) | code/docs/gdoc/make_gdoc_requests.py | 1f8c54e | 해당 없음 |
| 01:34 | 준형 님이 dunnhumby 웹사이트 문의 양식으로 Complete Journey 학술지 게재 가능 여부를 문의(접수 확인, 답변 대기). 문의 기록을 이용 조건 파일에 추가, 원고 3.6 문장을 "서면으로 확인하고 있다" → "2026-11-30 문의 양식으로 물었고 답변을 기다리고 있다"로 수정(Word·Google 문서 모두) | 이용 조건 확인 진행 기록 | etc/data_license_check.md, code/docs/make_manuscript.js, Manuscript | ba799c8 | 해당 없음 |
| 01:38 | dunnhumby 자동 접수 확인 메일 수신 기록(실질 답변 아님). RQ4 실행기 dry-run 3회 정상(키 없이 확인) | 이용 조건 확인 진행 기록 | etc/data_license_check.md | f69c161 | 해당 없음 |
| 01:55 | RQ4 채점 규약 고정(첫 응답 전): 결함 7개별 처리 범주, 발견·처리 5범주, 구현 가능 여부, 채점표 열. 응답 가리기·되돌리기 코드 code/21(모의 120회로 blind → 채점 → 2단계 번호 유지 → unblind → code/20 확대 판정까지 selftest 통과) | API 키 없이 할 수 있는 준비(결제 전) | etc/ai_experiment/scoring/README.md, code/21_rq4_blind.py | 426483e | 해당 없음 |
| 02:20 | 원고 5장 논의 작성(5.1~5.5, 5.6 RQ4는 실행 뒤): 방법 선택 우선, 방법별 주의 규칙, 자료 특성, 보고 관행, 취소 후 재주문(탐색적). 새 분석 없음(기존 결과 인용만). 참고문헌 재확인: Bendinelli et al. 확인 완료, 나머지 4건은 출판사·Crossref 접근이 막혀 미확인으로 남김. Google 문서에도 반영하고 업로드 때 생긴 오타 2곳(컸다·컸고) 고침. 원고 15쪽 | 원고 진행(키 없이 가능한 작업) | code/docs/make_manuscript.js, code/docs/refs.txt, etc/reference_check_20261126.md, Manuscript | 3e6b08d | 해당 없음 |
| 02:55 | 준형 님 선행연구 검색 정리의 서지·인용 용도 검토(원고·기존 파일 수정 없음, 검토 결과만 기록). 11/30 액션 아이템 초안 작성(메시지로 전달) | 준형 님 요청 | etc/literature_review_check_20261130.md | f6d94f5 | 해당 없음 |
| 03:35 | 준형 님이 올린 원문 PDF 8편으로 선행연구 미확인 항목 재확인(사양 곡선·수치·인용 주장), 검토 파일 3절 추가. 원고 수정 없음 | 준형 님 요청 | etc/literature_review_check_20261130.md | d2b0d03 | 해당 없음 |
| 11:50 | 준형 님 확인 서지로 참고문헌 교체(Ascarza·Li·Venkatesan·Wübben 확정, 11편 추가). 원고 서론 선행연구·연구 공백 문단 보강, 3.7 Pham & Oh 문장, 3.8 선행연구 검색 신설, 5.5 Petersen & Kumar 연결(Word·Google 문서 동일). 프로포절 선행연구·공백 문단과 참고문헌 수정. 연구설명 문서 11/27 이후 변경 반영(prereg-v3, dunnhumby 문의, RQ4 준비, 선행연구 검색, 남은 일) | 준형 님 요청 | code/docs/make_manuscript.js, code/docs/refs.txt, 원고, 프로포절, 연구설명 | b4c4002 |

## 2026-12-01 (화)

| 시각(KST) | 한 일 | 이유 | 파일 | 커밋 | 주 지표 전/후 |
|---|---|---|---|---|---|
| 09:50 | 준형 님 확인 서지 반영 마무리: 앞서 빠진 4편(Fröberg & Rosengren 2020, Inala et al. 2024, Lindenbeck & Olbrich 2019, Olbrich & Lindenbeck 2016)을 원고 서론·참고문헌과 프로포절에 추가. Inala 저자 9인(arXiv), Lindenbeck DOI _17로 정정. 참고문헌 점검 기록에 준형 님 확인 결과 표 추가 | 준형 님 요청(확인 서지 반영) | code/docs/make_manuscript.js, code/docs/refs.txt, 프로포절, etc/reference_check_20261126.md | 836f2f0 | 해당 없음 |
| 09:50 | 원고 초록·7장 결론 작성(RQ4 문장은 자리 표시), Google 문서 Manuscript에 같은 내용 반영과 그림 2개 삽입(Drive 폴더에 그림 PNG 2개 업로드), Word와 Google 문서 본문 문단 170개 일치 확인 | 원고 마무리 | Manuscript(Word·Google 문서) | 836f2f0 | 해당 없음 |
| 09:50 | D19 독립 자료 3종 전체 파이프라인 부트스트랩 200회(선정 재적합 포함). 원표본 결과가 18과 같음을 먼저 확인. CJ BG/NBD 비상품 제외 −1.19%p [−2.01, −0.03]만 구간이 0 밖. 원고 4.8 문단 추가 | 연구 설명서 '남은 일' 항목 | code/22_external_bootstrap.py, output/external/external_bootstrap*.{md,csv}, etc/deviation_log.md | 836f2f0 | 주 분석 변화 없음 |
| 09:50 | 연구 설명서 12/1 기준 갱신(초록·결론, 부트스트랩 결과, 추가 서지, 남은 일), dunnhumby 재문의 영문 초안(12/7 이후 준형 님 발송용, 미발송) | 준형 님 요청 | etc/202232044_임준형_연구설명.docx, etc/dunnhumby_followup_draft.md | 836f2f0 | 해당 없음 |
| 10:21 | 서론 추가 인용 3건(Fröberg & Rosengren 2020, Lindenbeck & Olbrich 2019, Olbrich & Lindenbeck 2016) 원문 PDF 대조 결과 기록(모두 일치, 원고 수정 없음) | 준형 님 원문 대조 | etc/reference_check_20261126.md | c1dd7a1 | 해당 없음 |
| 10:38 | 기존 산출물 점검·수정: 원고 3.7 수정 기록 범위 D1~D19로 정정, 없는 부록 참조를 계획서 부록 B로 정정, 4.6 짧은 이력 고객 포착률 범위 5.6~9.1%p로 정확히 기재, 5.2·초록·결론에 CJ BG/NBD 부트스트랩 구간(0 미포함) 반영, 부록 A(비상품 코드 목록·행 수) 추가. 원고 4.9에 RQ4 결과 표 틀(표 11~13)과 그림 3 자리 추가(값은 API 실행 뒤). Google 문서 Manuscript 동기화와 Word와 일치 확인 | 준형 님 요청(점검·교정, RQ4 사전 준비) | code/docs/make_manuscript.js, Manuscript(Word·Google 문서) | ecb369a | 수치 변화 없음 |
| 10:38 | 공개 저장소 정리: README(코드 00~22, 자료 받는 법, 원자료 미배포, API 키는 환경 변수만), MIT LICENSE 추가 | 준형 님 요청(GitHub 공개) | README.md, LICENSE | ecb369a | 해당 없음 |
| 10:41 | Google Drive 폴더에 최신 파일 업로드: Code(분석 코드 24개·원고 생성 스크립트·참고문헌·README), Codebook(codebook.md), Input_data(다운로드·SHA-256 기록), Other Materials(연구설명, 12/1 개정 프로포절). 업로드 기록 문서 작성 | 준형 님 요청(Drive 정리) | etc/drive_sync.md | 809132d | 해당 없음 |
| 10:51 | GitHub 공개 저장소(happyboy412/cleaning-rules-crm-targeting)에 전체 이력 업로드. 공개 전 개인 미팅 메모 2개를 모든 커밋에서 제외(커밋 번호 변경, 대응표 etc/commit_map.md). 이전 이력은 etc/.history_before_public_20261201.bundle로 로컬 보관(비공개). 사전 고정 표시는 저장소의 prereg-v1~v3 브랜치로 올림 | 준형 님 요청(GitHub 공개) | .gitignore, etc/commit_map.md | 159608e | 해당 없음 |
| 11:39 | 영문 원고 작성(상위 학술지 일반 기준: 기여 명시, 선행연구 장 분리, 구조적 불변성 명제, 실무 시사점, 데이터·코드 공개, AI 사용 선언 초안). 한국어 원고와 같은 결과 CSV에서 표·숫자를 읽어 생성, 표 14개 숫자 한국어판과 일치 확인. 영어 그림 2개는 저장된 결과로 다시 그림(새 계산 없음) | 준형 님 요청(가장 높은 수준 학술지 기준 영문판) | code/docs/make_manuscript_en.js, code/23_figures_en.py, output/figures/*_en.png, 202232044_임준형_Manuscript_EN.docx | bd1bdd8 | 수치 변화 없음 |
| 12:47 | D20 동등성 검정(사후 결정, Δ = 1%p, 민감도 0.5·2%p, TOST·95% 구간). 22에 복제값 저장 추가 후 재실행(구간 변화 0). Online Retail II 26/30 동등, 동등 아님 4개 = BG/NBD 취소·비상품, RFM 비상품. CDNOW 10/10, Olist 26/30, CJ 8/10. 원고 4.3·표 4(†)·5장·한계 반영 | 지도교수 답변 ③(2026-12-01) | code/22_external_bootstrap.py, code/24_equivalence.py, output/equivalence.{csv,md}, output/external/external_bootstrap_reps.csv | 2c1dc6e | 주 분석 값 변화 없음 |
| 12:47 | D21 독립 자료 구성 변경(CDNOW 주 재현, Olist 부록·S1 부분 재현, CJ 추가 자료), Olist CC BY-NC-SA 4.0 명시. Olist S1 효과 15개 −0.31~+1.76%p, 0 밖 없음, 13/15 동등 → 부분 재현·한계 서술. 원고(한국어·영문·Google 문서), 계획서(탐색 분석 항목·부록 B D20·D21·한계 표), README 반영 | 지도교수 답변 ①② | code/docs/make_manuscript*.js, Manuscript(Word·EN·Google 문서), etc/202232044_임준형_프로포절.docx, README.md, etc/data_license_check.md, etc/deviation_log.md | 2c1dc6e | 수치 변화 없음 |
| 12:47 | RQ4 소량 호출 검증 명령(smoke) 추가: 연구 프롬프트 없이 모델별 중립 문장 1회, 결과는 smoke_runs/(분석 제외). 가짜 응답으로 점검 완료, 키 미도착으로 실제 호출 없음 | 지도교수 지시(예산 확정 전 소량 검증) | code/19_rq4_api_runner.py, etc/ai_experiment/SMOKE_TEST.md | 2c1dc6e | 해당 없음 |
| 15:40 | D22 타깃 비율 5·10·20% 부트스트랩 동등성(08과 같은 복제, 10% 값 08과 일치 확인). ±1%p 동등 28/26/26개, 동등 아님은 비상품·취소 처리뿐. 원고 4.5 문단·부록 B(예상 질문 9개) 추가 | 준형 님 요청(심사 대비) | code/25_sensitivity_equivalence.py, output/sensitivity_equivalence.{csv,md} | 0c6e832 | 주 분석 값 변화 없음 |
| 15:40 | 핵심 메시지 정비(초록·서론 기여·결론·영문 Highlights 85자 이내): "정제 영향은 대부분 ±1%p 안, 관리할 것은 방법별 소수 규칙". 한·영 표 15개 숫자 대조(라벨 차이만), Google 문서 Manuscript 동기화 후 Word와 996개 문단·셀 일치 확인 | 준형 님 요청 | code/docs/make_manuscript*.js, Manuscript(Word·EN·Google 문서), 계획서 | 0c6e832 | 수치 변화 없음 |
| 15:40 | RQ4 실행 전 점검(건식 120회, 20·21 자체 시험 통과, 모델 후보표)과 비용 추정(1단계 약 $15, 20회 약 $31). 투고 부속 자료 초안(커버레터 틀·Highlights·그래픽 초록 안) | 준형 님 요청 | code/26_rq4_cost_estimate.py, etc/ai_experiment/{RQ4_readiness,cost_estimate}.md, etc/submission/ | 0c6e832 | 해당 없음 |
| 16:30 | D23 독립 검증: 01→05→07·08을 원본 엑셀부터 별도 폴더에서 재실행(metrics.csv·부트스트랩 복제 완전 일치), 명세만으로 새로 구현한 code/27로 포착률 30개 차이 0, code/28로 규칙 효과·TOST 30개 일치와 판정 안정성 확인. 원고 4.5(한·영·Google 문서) 타깃 비율 동등성 문장 사실 오류 정정, 계획서·연구설명 옛 커밋 번호 교체, 발견 목록 작성(해석 변경 권고는 확인 대기) | 준형 님 요청(완성 전 오류 점검) | code/27_verify_from_excel.py, code/28_verify_equivalence_mc.py, output/verification/, etc/review_independent_20261201.md, code/docs/make_manuscript*.js, Manuscript(Word·EN·Google 문서), 계획서, 연구설명, README.md | d5f28c3 | 수치 변화 없음 |
| 17:30 | D23 권고 6건 반영: 설계상 0인 효과 6개 구분(24개 중 20개 병기), 다중 비교 명시·단일 구간 근거 삭제, BG/NBD 취소 효과 10% 명단 한정, 한계에 사전 고정이 제3자 등록이 아님을 명시, 사전 등록 보고 항목 3.5 추가, 방법·자료 인용 6편 추가, 초록 단축(한 939자·영 232단어). 한·영 원고·Google 문서 동기화와 Word 대조 일치 | 준형 님 판단 위임 후 확정 | code/docs/make_manuscript*.js, code/docs/refs.txt, Manuscript(Word·EN·Google 문서), etc/deviation_log.md, etc/review_independent_20261201.md | 7a5563a | 수치 변화 없음 |
| 23:50 | D24 교수님 피드백 반영: 핵심 메시지를 "평균은 작지만 특정 방법-규칙 조합·이력이 짧은 고객에서는 큼 → 관리 우선순위"로 한·영 초록·기여·결론·Highlights·5.4 재정비. 이력이 짧은 고객 부트스트랩 구간(탐색적 명시)과 독립 자료 확인(CDNOW·CJ 분석 불가, Olist 동등 아님 4/30 모두 취소·비상품). 허용 범위 표 4a(0.5·1·2%p)·근거 방법 절 선제시·같은 규칙 문장. ECRA 형식(초록 231단어, 키워드 7, 서론 전자상거래 문단, 익명 본문·제목 페이지·커버레터·점검표) | 지도교수 피드백 2건, 목표 학술지 ECRA 결정 | code/29_short_history.py, code/docs/make_ecra_submission.py, code/docs/make_manuscript(_en).js, output/short_history.*, etc/submission/ECRA/, README.md, etc/deviation_log.md | 0ad061e | 후(탐색적) |

## 2026-12-02 (수)

| 시각(KST) | 한 일 | 이유 | 파일 | 커밋 | 주 지표 전/후 |
|---|---|---|---|---|---|
| 00:30 | D25 이력 짧은 고객·동등 아님 효과 표현 수위 조정(점추정·구간 명시, 한계 항목 추가), 영문판 심사 시각 보완(지도교수 언급 삭제 등), RQ4 실행기 freeze·mock-test 추가(모의 120회 통과), 교수님 확인 요청 문서 | 준형 님 요청(미팅 전 보완) | code/19_rq4_api_runner.py, code/docs/make_manuscript(_en).js, code/docs/make_ecra_submission.py, etc/ai_experiment/RQ4_readiness.md, etc/submission/ECRA/, etc/deviation_log.md | 239ecbe | 후(수치 변화 없음) |
| 00:20 | 나머지 자료 정합: 계획서 부록 B에 D25 행 추가(D1~D25), 연구설명에 D20~D25 변경 요약 추가, 이전 투고부속자료 초안에 'ECRA 파일로 대체' 표시, ECRA 점검표에 저장소 공개 전환 순서 기록 | 준형 님 확인 요청 | etc/202232044_임준형_프로포절.docx, etc/202232044_임준형_연구설명.docx, etc/submission/202232044_임준형_투고부속자료_초안.docx, etc/submission/ECRA/ECRA_checklist.md | 27532e0 | 후(수치 변화 없음) |
| 00:55 | D26 원고 전문 비공개: 원고 docx·투고 파일·원고 생성 스크립트를 저장소 전체 이력에서 제거하고 GitHub 덮어씀(준형 님 승인), 원자료·키·미팅 기록 재점검(없음), GitHub 통계 조회 0·내려받기 0 확인. RQ4를 포착률·과잉 정제 위험 중심으로 재설계(모델 순위 없음, 수준별 보고, 부록 C 등급별), code/30 추가(기준 규칙 완전 재현 검증), 모델 5종(Fable 5.2·Sonnet 5.5·GPT 최상위·Gemini 최상위·Gemma), 비용 재추정, 초록에서 Complete Journey 근거 삭제(영 228단어), 영문 교정은 최종본 1회 | 지도교수 피드백 2~4번(12/02), 모델 구성 변경 지시 | code/30_rq4_capture_link.py, code/19·21·26, etc/ai_experiment/, .gitignore, README.md, etc/commit_map.md, etc/deviation_log.md, (로컬·Drive) 원고 docx·생성 스크립트 | 04da4d3 | 후(수치 변화 없음) |
| 14:00 | 지도교수 일정상 미팅 없음. 12/02 완료 항목·12/03 예정 항목·교수님 확인 요청(저자 구성, API 충전 금액, OpenAI 모델명, 영문 교정, 심사 중 저장소 처리) 정리. 12/03 계획: 키 등록 → 모델 ID 고정 → 소량 점검 → RQ4 1단계 150회 → 채점·code/20·30 → 원고 4.9·5.6·초록 | 준형 님 요청(미팅 취소) | (프로젝트 공유 폴더) action_items_2026-12-02_12-03.md | b75adfb 이후 | 후(수치 변화 없음) |
| 23:25 | ECRA 게재 논문 2편 인용 추가: Morisada, Miwa, & Dahana (2019)를 서론 가치 기반 선정 근거(등급제용 CLV 세그먼트)로, Chen, Kuo, Wu, & Tang (2009)를 서론 RFM 소개에 추가. 권·호·쪽·DOI는 Crossref로 확인, 초록은 Semantic Scholar로 확인(Chen 2009 초록은 출판사 비공개로 제목 기준 서술). 이어서 Tian, Yan, Zhou, & Yan (2025, ECRA 72, 101509)을 5.5 취소 후 재주문 해석(구매 후 사건을 잡음이 아닌 행동 신호로)에 추가(Crossref 확인, 초록 비공개로 제목 기준 서술). 참고문헌 38→41편, 한·영·익명본 재생성, Google 문서 반영(Word와 1,035개 문단·셀 일치) | 준형 님 제안 후보(목표 학술지 인용 보강) | (로컬·Drive) 원고 docx·생성 스크립트·refs.txt, etc/submission/ECRA/ECRA_checklist.md | 16642ef·이 커밋 | 후(수치 변화 없음) |
| 14:30 (12/03) | RQ4 실행 전 재점검: .env를 .gitignore에 등록, code/19가 저장소 루트 .env 자동 읽기(값 출력 없음), 출력 잘림 기록(turn1_stop·turn1_truncated, 재시도 없음), 생성 없는 입력 한도 점검 명령 check-limits 추가, mock-test 150회 재통과. 현행 실행 절차서 작성(실험절차_API_2026-12-04.md, 예전 대화형 절차서 폐기 표시). 12/03 액션 아이템 작성(API 3사 가입·결제·키 발급 완료, 실험은 12/04 진행) | 준형 님 요청(실험 절차 재확인, 실험 12/04) | .gitignore, code/19_rq4_api_runner.py, etc/ai_experiment/실험절차_API_2026-12-04.md, etc/ai_experiment/RQ4_readiness.md | 이 커밋 | 후(수치 변화 없음, 실험 조건 변화 없음) |

## 2026-12-04 (금)

| 시각(KST) | 한 일 | 이유 | 파일 | 커밋 | 주 지표 전/후 |
|---|---|---|---|---|---|
| 11:10 | D27 RQ4 실행 준비: 저장소를 준형 님 PC로 받음(git 없어 zip), .env를 저장소 루트로 옮김(값은 열지 않음, .gitignore 등록 확인), SDK 최신화, list-models 확인 후 모델 ID 고정(Fable 5.2·Sonnet 5.5·GPT-6.2 Astra·Gemini 4 Carbon·Gemma 4 31B), smoke 5종 통과(비용 약 $0.02), check-limits 통과, 비용 재추정(10회 상한 약 $78). code/19 Google 목록 조회 오류 수정, code/26 토큰 추정 실측값으로 교체 | 준형 님 요청(RQ4 실행) | code/19_rq4_api_runner.py, code/26_rq4_cost_estimate.py, etc/ai_experiment/rq4_config.json, etc/ai_experiment/cost_estimate.md, etc/ai_experiment/smoke_runs/, etc/deviation_log.md | (git 설치 후) | 해당 없음(본 실행 전) |
| 16:25 | D28 RQ4 1단계 150회 완료(Claude Fable 5.2·Sonnet 5.5·GPT-6.2 Astra·Gemini 4 Carbon 각 30, Gemma 4 31B 30은 OpenRouter/Parasail). Gemma 분당 한도로 호출 경로 변경, Anthropic 잔액 부족으로 Claude 1시간 보류 후 충전·이어 감, 잘림 2회 기록. 실행 기록 api_runs_log.md, 이어 돌리기 code/19b 추가. Git 설치·GitHub 업로드, Drive Code 폴더 갱신 | 준형 님 요청(RQ4 실행) | code/19_rq4_api_runner.py, code/19b_rq4_resume_loop.py, etc/ai_experiment/{rq4_config.json,api_runs/,api_runs_log.md,smoke_runs/}, etc/deviation_log.md, etc/drive_sync.md | 이 커밋 | 해당 없음(채점 전) |
| 17:30 | RQ4 응답 150개 가리기(code/21 blind, 모델 이름 숨김, 번호 시드 20261130), 사람 채점 표본 30개(20%, 같은 시드, L1 11·L2 8·L3 11)와 채점용 엑셀·안내서 작성(code/21b). 채점 방식(LLM 1차+사람 20% 검증 vs 사람 전부)은 지도교수 확인 대기, 채점은 시작하지 않음 | 준형 님 요청(남은 분석 진행) | code/21b_rq4_human_sample.py, etc/ai_experiment/scoring/{blind/,blind_key.csv,blind_level.csv,score_sheet.csv,recognition.csv,human_sample_codes.csv,score_sheet_human.csv,사람채점_RQ4.xlsx,사람채점_안내.md} | 이 커밋 | 해당 없음(채점 전) |

## 2026-12-05 (토)

| 23:45 | BG/NBD R 교차 검증 준비(탐색용, 원고 미반영): BG/NBD 입력이 다른 4개 시나리오(s01·s05·s17·s21)의 고객 요약(x, t_x, T)·구매일 기록·Python 결과를 내보내는 code/31 작성, R 스크립트 code/r/bgnbd_crosscheck.R 작성(CLVTools·BTYD·base R optim으로 다시 적합해 모수·52주 기대값·상위 434명 일치율 비교). 클라우드 R 4.3.3에서 base R 부분 실행: 4개 시나리오 모두 상위 434명 100% 일치(bgnbd·bgnbd_spend), 기대값 최대 차이 2.4e-4, Python 모수로 R 공식 계산 시 차이 2.3e-9 이하. CLVTools·BTYD는 클라우드에서 CRAN 차단으로 준형 님 PC RStudio에서 실행 예정. 고객 단위 CSV는 output/eval/r_check/(gitignore)와 PC 바탕화면 R_BGNBD_check에만 둠 | 준형 님 요청(R로 해보기만), D8 후속 확인 | code/31_export_for_r.py, code/r/bgnbd_crosscheck.R | 이 커밋 | 후(수치 변화 없음) |
| 23:55 | R 교차 검증 결과(준형 님 PC, R 4.6.0, CLVTools 0.12.1, BTYD 2.4.3): CLVTools가 구매일 기록으로 직접 만든 x·t.x·T.cal이 Python 입력과 4개 시나리오 전 고객 완전 일치. base R은 모수·명단 동일. BTYD는 (a, b) 능선의 다른 지점에서 멈춤(로그우도 0.0~0.2 낮음), 상위 434명 100%(bgnbd), 99.77~100%(bgnbd_spend). CLVTools는 a→0, b→∞ 경계(이탈 없는 극한)로 가서 로그우도 1.7~3.5 낮음, 상위 434명 99.08~99.31%(3~4명 차이), bgnbd_spend 98.16~99.08%. 네 도구 중 Python 해의 로그우도가 가장 높음 → Python 구현 문제 없음, 차이는 최적화 종료 지점 차이. 원고 미반영 | 준형 님 PC 실행 결과 해석 | output/verification/r_crosscheck_log_20261205.txt | 이 커밋 | 후(수치 변화 없음) |
| 00:10 (12/06) | D29 R 교차 검증 결과 원고 반영: 3.4 BG/NBD 도구 문장 끝에 CLVTools·BTYD 재적합 결과 한 문장, 부록 B 표 B1에 "직접 구현한 BG/NBD가 결과를 바꾸지 않았나?" 1행, 참고문헌 Bachmann et al.(2025, CLVTools)·Dziurzynski et al.(2021, BTYD) 추가(41→43편). 한·영·익명본 재생성(의도한 곳 외 변화 없음 대조), Google 문서 반영(Word와 1,040개 문단·셀 일치) | 준형 님 요청("넣어줘") | etc/deviation_log.md, (로컬·Drive) 원고 docx·생성 스크립트·refs.txt | 이 커밋 | 후(수치 변화 없음) |
## 2026-12-09 (수)

| 시각(KST) | 한 일 | 이유 | 파일 | 커밋 | 주 지표 전/후 |
|---|---|---|---|---|---|
| 05:00 | D29 채점 기준서 v1 고정(LLM 채점 전), 채점 LLM 2개(gpt-6.1-terra, deepseek-v4-pro-0813 via Alibaba)로 응답 150개 독립 채점(실행기 code/31). 형식 오류 A 9개·B 7개 응답(1회 재요청 후에도 목록 밖 범주 → 사람 판정). 비용 A 약 $2.0, B 약 $2.9. 판정 전 일치도: treatment κ 0.818(일치율 84.1%), finding κ 0.803, implementable κ 0.605, over_cleaning κ 0.560. 불일치 323줄(응답 134개) 판정용 엑셀 작성(code/31b) | 지도교수 답변(채점 방식 3), 준형 님 확인 | code/31_rq4_llm_scoring.py, code/31b_rq4_adjudication_sheet.py, etc/ai_experiment/scoring/{채점기준서_v1.md,llm_runs/,score_sheet_A.csv,score_sheet_B.csv,agreement_report.md,disagreements.csv,불일치판정_RQ4.xlsx}, etc/deviation_log.md | 이 커밋 | 해당 없음(판정 전) |

## 2026-12-10 14:25
- 사람 채점 표본 30개 한국어 직역본 만들어 Drive(Other Materials)에 올림(D30, gpt-6.2-sol, 실험·채점 모델과 다름). 채점은 영어 원문 기준.
- 채점 방법 시범은 표본 밖 응답 B037로만 설명(블라인드 유지).

## 2026-12-11 14:50
- 사람 채점 210줄 입력 완료(준형). 형식 점검에서 6칸 수정 요청.
- Drive 시트의 B596·B873 행(135~141, 191~197) 평가 드롭다운이 L3 목록으로 바뀌어 관찰불가가 빠져 있었음(올린 파일은 정상, Google 시트 쪽에서 바뀜). 값은 같은 범주라 다른 칸 영향 없음. 11행의 관찰불가 칸을 복사해 붙이는 방법으로 안내. 최종 값은 31b human에서 목록 검사함.

## 2026-12-12 14:00
- 불일치 판정 수정본 323줄 반영, 최종 채점표·사람 κ·일관성·과잉 정제·포착률 계산(D31). 네 채점표 민감도 비교 완료.
- 사전 규칙상 20회 확대 조건 해당. 교수님 확인 대기.

## 2026-12-13 15:00
- RQ4 2단계 비용 추정(전체 약 $75, 3개 조건 약 $14), plan_stage2.csv와 건식 점검 준비. 유료 실행 없음, 교수님 답 대기.

## 2026-12-13 15:30 (ECRA 투고 서류)

| 시각(KST) | 한 일 | 이유 | 파일 | 커밋 | 주 지표 전/후 |
|---|---|---|---|---|---|
| 15:30 | ECRA 공식 Guide for Authors 확인(분량 한도 없음, 첫 투고 참고문헌 양식 자유, Highlights 별도 파일, 생성형 AI 선언은 원고 참고문헌 앞, 부록 표 번호 Table B.1 형식, 표 음영 피하기, 그림 별도 파일 300 dpi, 연구 데이터 Option C). 투고 부속 서류(커버레터·제목 페이지·Highlights·그림 2개)와 점검표 갱신, 익명 원고 다시 생성(본문 숫자 변화 없음, AI 선언 절 추가·표 번호·머리행 음영만 바뀜). RQ4 문장은 자리 표시 | 투고 형식 맞춤 | 로컬 전용: etc/submission/ECRA/*, code/docs/make_ecra_submission.py, code/docs/make_manuscript_en.js, Manuscript_EN.docx. 저장소: .gitignore(etc/submission/ 전체 제외, 점검표 추적 해제) | (이 행의 커밋) | 후 (결과 값 변화 없음) |

## 2026-12-14 (월)

| 시각(KST) | 한 일 | 이유 | 파일 | 커밋 | 주 지표 전/후 |
|---|---|---|---|---|---|
| 10:10 | D32 원고 일관성 점검(RQ4 제외) 반영: 4.4 대형 고객 2명→1명(5.2·결론·부록 B 포함), 4.2 276쌍 설명, 초록·결론 비상품 방향을 구매일 기반 방법으로 한정, 영문 Highlights 2번, 영문 자료 공개 tags→branches, D1~D32, 3.7 시제, 그림 1 캡션 위치. 덮여 사라진 R 교차 검증 기록(옛 D29)을 D32로 복원. 한·영·익명본·Highlights·커버레터 재생성 | 준형 님 요청(점검 목록 전부 수정) | (로컬·Drive) 원고 docx·생성 스크립트·투고 파일, etc/deviation_log.md | 이 커밋 | 수치 변화 없음 |
| 10:30 | 심사자(ECRA) 관점 원고 점검: 예상 지적 R1~R11·RQ4·마이너 M1~M8과 대응안 정리, 교수님 확인 요청 7개 항목 작성. 원고 수정 없음 | 투고 전 대비, 준형 님 동의 | (공유 폴더) paper/review/심사자관점_점검_2026-12-14.md, 교수님_질문_2026-12-14.md | 없음 | 변화 없음 |
| 12:20 | 부트스트랩 200회 → 2,000회 확인 계산(결과 산출 뒤 점검, 원고 미반영). 같은 시드라 처음 200회는 기존과 일치, 수렴 실패 11회 제외 1,989회 사용. 동등성 판정 ±0.5·±1·±2%p 모두 변화 없음(23·26·26/30), 0 제외 구간 1→2/30(과거 매출 취소 삭제→매칭 +0.23%p [+0.02, +0.58], 동등). 심사 대비 선제 수정안(초록·본문 문장) 작성 | 심사 대비(준형 님 요청) | code/36_bootstrap_more_reps.py, output/bootstrap_more/; (공유 폴더) paper/review/선제수정안_2026-12-14.md | 이 커밋 | 동등 26/30 → 26/30 |
| 13:15 | D34 심사 대비 문장 보완 반영(초록 수위·'재현' 표현·0단계 이유·규칙 공간 한계·부록 D 변경 요약 표·부록 B 2행·부트스트랩 2,000회 확인 문장). 한·영·익명본·Highlights 재생성, Google 문서 Manuscript 반영(Word 문단과 전부 일치 확인), Drive 교체. 영문 초록 231→235단어 | 심사 대비(준형 님 판단 위임) | (로컬·Drive) 원고 docx·생성 스크립트·투고 파일, etc/deviation_log.md | 이 커밋 | 수치 변화 없음 |

| 시각 | 한 일 | 이유 | 파일 | 커밋 | 주 지표 전/후 |
|---|---|---|---|---|---|
| 10:10 | D35 지도교수 의견 반영: 초록 이력 짧은 고객 수치 1개+95% 구간, BG/NBD 취소 효과를 대형 고객 1명 사례로 서술(4.4·5.2·6·7·부록 B), 취소 자료 탐색 결과 한계 문장, 원고 본문 D번호·코드 경로 정리, 부록 B 강건성 점검 형식 | 교수님 12/15 회의록 댓글 | make_manuscript(_en).js(로컬·Drive), 원고 한·영·익명본, Google 문서 Manuscript | 이 커밋 | 계산값 변화 없음, 영문 초록 235→231단어, 동등 판정 26/30 그대로 |

## 2026-12-15 (화)

| 시각(KST) | 한 일 | 비고 |
|---|---|---|
| 00:45~02:25 | RQ4 2단계 사람 채점 제출·확인·확정(210줄, 형식 문제 0줄), scoring/locked/에 보관 | D33 |
| 02:30 | 빠뜨린 기준서 10절 단계 발견: 두 LLM 같고 사람만 다른 83줄 추가 판정 시트(추가판정_RQ4_사람표본) | D33 |
| 10:20 | 지도교수 회의록 댓글 반영: 과잉 정제 주 값(최종 판정표)·민감도 범위를 판정 결과 보기 전에 고정 | 70b649f |
| 10:15~10:30 | 두 번째 사람 채점자 자료(60개 420줄, 모델 가림) 만들어 Drive '두번째채점자_RQ4' 폴더에 올림, 사람 간 κ 코드(code/40) | d285a9c |
| 10:20 | 300회 최종 집계 코드(code/39) 시험 통과(임시 판정 값으로, 결과 폴더는 건드리지 않음). 코드 Drive 동기화 | a3b2d9e |
| 16:25 | 원고 2차 일관성 점검(RQ4 절 제외, GBM·초록·BG/NBD 취소 서술 반영 뒤): 숫자↔결과 파일(output/gbm 포함), 표·그림 번호, 참고문헌 44편, 한·영 대조, Word=Google 문서 문단 1,178개 일치 확인. 고친 것: 한국어판 표 3 주석 마침표 두 개, 영문판 Table E.2 아래 "다섯 방법 값은 주 분석과 같음" 주석 추가(한국어판과 맞춤), 익명본(ECRA 투고용)에서 표·그림 주석 전체가 빠지던 문제 수정(머리 안내문만 빼고 주석 유지 → Table 5 †·* 기호 설명 등 복원). 계산값 변화 없음. 원고 생성 스크립트는 로컬·Drive에만 | 이 커밋 |

| 시각(KST) | 한 일 | 이유 | 파일 | 커밋 | 주 지표 전/후 |
|---|---|---|---|---|---|
| 10:25 | D40 머신러닝 선정 방법 GBM 1종 탐색적 추가(교수님 12/15 피드백). 학습기간 안 앞 6개월 특징 → 뒤 6개월 매출로 학습(평가기간 미사용, match 시나리오는 특징 창 재정제로 내부 누수 차단), 24개 시나리오·같은 U·k·Y, 부트스트랩 200회(08과 같은 표본), 동등성 Δ=0.5·1·2%p. 기준 포착률 59.57%(과거 매출 61.04%), 범위 폭 1.66%p, 규칙 효과 6/6 Δ=1%p 동등, 최소 Jaccard 0.722 | 지도교수 피드백(ML 한계 문단 대신 GBM 탐색 분석) | code/37_gbm_exploratory.py, output/gbm/, etc/deviation_log.md | 이 커밋 | 주 지표 변화 없음(5개 방법 그대로, GBM 별도 보고) |
| 10:50 | D40 원고 반영(한·영·익명본): 4.5 GBM 문단(결과 본 뒤 추가, 탐색적), 5.1 한 문장, 부록 B '머신러닝 선정 방법' 행, 부록 D 표에 D40, 부록 E(방법 설명·표 E1·E2), 참고문헌 Friedman(2001)·Pedregosa et al.(2011) 추가(43→45편). 본문에는 D번호·코드 경로를 넣지 않음. Google 문서 Manuscript·Drive 반영 | 지도교수 피드백 | (로컬·Drive) 원고 docx·생성 스크립트·refs.txt, etc/drive_sync.md | 이 커밋 | 주 지표 변화 없음 |
## 2026-12-16 (수)

| 시각(KST) | 한 일 | 비고 |
|---|---|---|
| 11:20 | 2단계 불일치 판정·추가판정·추가판정2 확정본 형식 검사(문제 0) 뒤 RQ4 300회 최종 집계(code/39). 주 값은 최종 판정표, A·B·추가 판정 전은 민감도 범위 | f1f83c6, D33 |
| 12:00 | D41: RQ4 최종 집계 점검 중 허용 목록 정규식(`^\d{5}...`)을 지울 패턴으로 적용한 오류 발견·수정(code/30) 뒤 재계산(최종 1회 −45.08 → +0.03%p, B 판정표 21회 등; 표 13 L3 최소값만 바뀜, 과잉 정제·Jaccard 변화 없음, 1%p 넘는 하락 11회 모두 대량 주문 삭제). RQ4 결과를 한·영·익명본·Google 문서 원고, 커버레터, 투고 점검표·답안에 반영 | 준형 님 요청(원고 반영). 파일: code/30, output/rq4/, deviation_log D41, drive_sync |
| 14:20 | D42: 외부 심사 의견 대응. 추가 분석 3건(code/41: 대형 고객 2명 제외 → |효과|<1%p 26→30/30, 부트스트랩 2,000회 본표+Holm → 동등 26/30 불변·0 제외 2→0, 취소 매칭 방식 3종 → 최대 0.11%p 차이) 결과를 탐색적·민감도로 원고에 반영, 문장 정정 11건, 참고문헌 48편. 한·영·익명본·커버레터·Highlights 다시 생성, Google 문서 부분 반영 뒤 Word 문단과 일치 확인. 교수님 질문 6개 정리 | 준형 님 요청. 파일: code/41, output/reviewer_checks/, deviation_log D42, drive_sync |
| 22:55 | D43: 외부 AI 2차 심사 자료 4종 대조(원고 미수정), 받은 점검 코드 실행(code/42 + code/external): 한 규칙만 다른 쌍 300개 중 > 1%p 40개, 학습기간 최대 교체 고객 매출로 정렬 시 상위 20%에 40개 모두. 평가 매출 1~50위 한 명씩 제외 → 3·4위만 효과를 움직임 | 주 지표 변화 없음 |
| 23:10 | D44: 외부 심사 2차 의견 원고 정정 4건(점추정 표기, Holm p값 해상도, 한 쌍 vs 평균 효과, 부록 D 시점·역할 표) 한·영·익명본·Google 문서 반영(문단 일치 확인). 선정 비율 1~30% 곡선·BG/NBD 모수 고정 점검(code/43, 원고 미반영). Marx 2020·Jain 2025 서지, prereg-v1 시각 확인 | 주 지표 변화 없음 |
| 23:33 | D45: 위험 탐지·이력 짧은 고객 차이 검정 지표·판정 기준을 적용 전에 문서로 고정(etc/risk_audit_definitions.md, 커밋 214dd33) | 주 지표 변화 없음 |
| 00:35 | D45: 생성형 AI 선언문에 외부 AI 점검(ChatGPT Astra 6.3 Pro) 문장 추가(한·영·익명본·Google 문서). 고정한 지표로 창 7개(code/44: 재현됨, 단 큰 변화는 모든 창에서 같은 고객 2명)·Olist(code/45: 재현 안 됨, 학습 매출 평범한 고객 1명)·초기/후기 고객 차이(code/46: RFM 취소 차이 −8.33%p, 95% −22.40 ~ +0.84, 차이 확인 못 함) 실행. 원고 미반영 | 주 지표 변화 없음 |

## 2026-12-17 (목)

| 시각(KST) | 한 일 | 비고 |
|---|---|---|
| 14:30 | D46: 외부 심사 3차 추가 분석 8개 지표 정의를 계산 전에 고정(etc/review3_analyses_definitions.md, 커밋 9671194) | 주 지표 변화 없음 |
| 14:50 | D46: 추가 분석 8개 실행(code/47~50): 큰 변화 40쌍 = 고유 교체 13개·고객 2명, 주 기간 큰 변화는 무작위 교체보다 이례적·Olist는 아님, RQ4 대량 주문 삭제만 되돌리면 1%p 하락 11 → 0회. 원고 미반영 | 주 지표 변화 없음 |

## 2026-12-18 (금)

| 시각(KST) | 한 일 | 비고 |
|---|---|---|
| 02:10 | D47: CDNOW 명단 쌍 분해·무작위 교체 비교 기준을 계산 전에 고정(etc/cdnow_audit_definitions.md, 커밋 469eed3) | 주 지표 변화 없음 |
| 02:11 | D47: CDNOW 점검 실행(code/51, 커밋 8e7453b): 명단 바뀐 쌍 6/20, 큰 변화 0개(최대 0.06%p), 자료별 요약 표 생성 | 주 지표 변화 없음 |
| 02:35 | D47: 교수님 12/17 결정 반영 원고 재구성(제목, 초록 첫·끝 문장, 기여·4~5장 구성, 표 부호 방향 통일, 분해 식, 참고문헌 2편, AI 선언 범위) 한·영·익명본·커버레터·Highlights·제목 페이지 재생성 | 계산값 변화 없음(표 부호 표기만) |
| 02:55 | D47: Google 문서 Manuscript 부분 반영(문단 280개·표 25개 Word와 일치 확인, 그림 F1 이미지는 수동 삽입 필요), Drive 파일 교체 | - |
| 10:30 | D48: 외부 심사 4차 대응 점검 지표를 계산 전에 고정(etc/review4_analyses_definitions.md, 커밋 9645f6b) | 주 지표 변화 없음 |
| 10:40 | D48: code/52 실행(무작위 교체 4가지 기준·선택 조건·최대 고객 기여 제거·순위 경로 4단계·Holm 30/28/24·표 10 검산·RQ4 삭제 조건). 영국 큰 교체 4가지 기준 모두 초과 10/13(원래 기준 13/13 재현), 최대 고객 기여를 빼면 영국 13/13·Olist 14/14가 1%p 이하, Holm 후 동등 26/30 불변. 순위 경로 첫 실행 오류(전역 기준일) 찾아 고침 | 주 지표 변화 없음, 원고 미반영, 커밋 f6da62b |
| 15:00 | D49: 허용 범위 민감도 정의 고정(커밋 39ff0f6) 뒤 code/53 실행: ±0.5 동등 23/30(Holm 15), ±1·±2 26/30(Holm 26) | 주 지표 변화 없음 |
| 15:10 | D49: 4차 심사 대응 원고 반영(그림 1 순위 경로 교체 code/54, 부록 G 신설, RQ4 논의 4.6에 합침, 문장 정정 14건, 참고문헌 3편) 한·영·익명본·커버레터·Highlights·제목 페이지 재생성, Google 문서 부분 반영 | 계산값 변화 없음, 영문 초록 246단어 |

## 2026-12-21 (월)

| 시각(KST) | 한 일 | 비고 |
|---|---|---|
| 11:14 | 교수님 회의록 댓글: 4차 점검 결정 1건 안 A 승인(최대 고객 기여 제거를 4.3 중심 근거로, 무작위 비교는 보조) | - |
| 11:40 | D50: 4.3 재서술, 표 5 열 교체, 부록 표 G6 신설, 초록·기여·논의·부록 B/D·Highlights·커버레터 수정. 한·영·익명본·커버레터·Highlights 재생성, Google 문서 Manuscript 부분 반영(문단 1,563개·표 26개 Word와 일치 확인), Drive 파일 교체 | 계산값 변화 없음, 영문 초록 248단어 |


## 2026-12-22 (화)

| 시각(KST) | 한 일 | 비고 |
|---|---|---|
| 10:50 | 외부 AI 5차 심사(27쪽) 대조 시작, 점검 정의 etc/review5_definitions.md 계산 전 커밋 | c4afac6 |
| 11:00 | D52: code/55(잔차 상한·무작위 교체 잔차·Holm 전체 표·표 7 재현), code/56(BG/NBD 구현 4종 핵심 고객·Olist 초기값 12개), code/57(사람 간 일치도 코드, 최종 시트 대기) | 영국 13/13은 s·H에서 따라 나옴(상한 0.57%p), 무작위 큰 교체도 92~100% 한 명 몫; 구현 4종 핵심 고객 판정 같음; Holm ±0.5 15 재현 (0032283) |
| 11:10 | D53: 5차 점검 문장·표 정정 15건 한·영·익명본·Google 문서 반영(일치 291문단 확인), Drive 원고 파일 교체 | 원고·생성 스크립트는 Drive만 |
| 11:20 | D54: dunnhumby 게재 허락 미회신으로 Complete Journey 원고 제외(결과·표·참고문헌·투고 파일), 비상품 효과 수위 조정, Google 문서 289문단 일치 확인 | 원고·생성 스크립트는 Drive만 |
| 12:40 | D55: 4.3절 안 C(고객 순위 경로 중심, 최대 고객 기여 제거·무작위 교체는 보조) 한·영·익명본·Google 문서(289문단 일치, 그림 1 위치 이동)·Highlights·커버레터 반영, Drive 원고 파일 교체 | 원고·생성 스크립트는 Drive만 |
| 12:45 | D55 추가: 연구비 문장 삭제(제목 페이지 Funding 절, 영문판 안내 자리), 투고 답안 8절은 카드 출처 확인 뒤 답하도록 정리 | 원고·투고 파일은 Drive만 |
| 13:10 | 제목 페이지 제1저자 줄에 ORCID 추가(안내 문구 삭제), 투고 답안·점검표 반영. 익명 원고엔 넣지 않음 | 투고 파일은 Drive만 |

## 2026-12-23 (수)

| 시각(KST) | 작업 | 비고 |
|---|---|---|
| 02:00 | 큰 변화 전 쌍 순위 경로 계산(code/58, 정의 커밋 22257f8 뒤): 영국 40/40 자기 기록, Olist 16/16 재적합, 두 방향 모두 → 4.3 설명과 일치 | output/reviewer_checks/review6/ |
| 02:40 | D56: 6차 점검 추천 문장 23개 + 4.3 전 쌍 문장을 한·영·익명본·Google 문서에 반영(Google 문서 Word와 일치 확인) | 원고·생성 스크립트는 Drive만 |
