# 거래 데이터 정제 규칙이 CRM 타깃 고객 선정에 미치는 영향

How transaction-data cleaning rules change CRM target lists: a multiverse analysis of UCI Online Retail II, replicated on CDNOW (main independent replication), with Olist and dunnhumby The Complete Journey as supplementary data, plus an exploratory test of cleaning rules proposed by LLMs.

임준형(가천대학교). 이 저장소에는 분석 코드, 사전 고정(사전 등록) 기록, 수정 기록, 집계 결과가 있습니다.

## 연구 요약
- 정제 규칙 4개(S1 취소 처리 3수준, S2 비상품 코드, S3 수량 상한 600, S4 중복)를 조합한 24개 시나리오와 선정 방법 5개(과거 매출, 과거 구매일 수, RFM, BG/NBD, BG/NBD × 과거 지출)로 학습기간 상위 10% 명단을 만듭니다. 그 명단이 다음 해 고매출 고객을 얼마나 잘 구분하는지는 다음 해 매출 포착률로 비교합니다.
- 분석 계획은 결과를 계산하기 전에 git 태그로 고정했습니다. `prereg-v1`이 최초 계획, `prereg-v2`가 개정 계획서, `prereg-v3`가 독립 자료 구성과 RQ4 설계입니다. 고정 뒤의 변경은 모두 `etc/deviation_log.md`(D1~)에, 날짜별 작업은 `etc/daily_log.md`에 기록했습니다.

## 자료 (원자료는 이 저장소에 없음)
원자료는 재배포하지 않습니다. 아래 코드가 공식 배포처에서 자료를 내려받고 SHA-256을 기록합니다(`input_data/download_log.txt`, `input_data/external/download_log.txt`).

| 자료 | 받는 곳 | 코드 | 이용 조건 |
|---|---|---|---|
| Online Retail II (주 자료) | UCI Machine Learning Repository, https://doi.org/10.24432/C5CG6D | `code/00_download_data.py` | CC BY 4.0 |
| CDNOW (독립 재현 주 자료) | Fader, Hardie & Lee(2005)의 공개 자료 | `code/17_download_external.py` | 배포처 조건을 따름 |
| Olist (부록, 취소 규칙 부분 재현) | Olist 공개 자료 | `code/17_download_external.py` | CC BY-NC-SA 4.0(Kaggle 공개본). 비상업적 학술 이용 |
| The Complete Journey (추가 자료, 게재 허락 확인 중) | dunnhumby Source Files | `code/17_download_external.py` | dunnhumby 조건을 따름. 원자료와 고객 단위 결과는 올리지 않음(집계 지표만). 확인 기록: `etc/data_license_check.md` |

`output/`의 고객 단위 파일(`*_customers.csv`)에는 Online Retail II(CC BY 4.0)의 고객 번호만 들어 있습니다.

## 실행
Python 3.11 이상에서 프로젝트 폴더를 기준으로 실행합니다. `lifetimes`는 14번 독립 재계산 점검에만 씁니다.

    pip install duckdb pandas openpyxl pyarrow scipy matplotlib lifetimes
    python code/00_download_data.py
    python code/01_profile_online_retail.py input_data/online_retail_II.xlsx
    python code/02_make_ai_sample.py
    python code/03_extreme_qty_candidates.py
    python code/04_population_nk.py
    python code/05_make_scenarios.py
    python code/05_make_scenarios.py 144   # 수량 상한 144 민감도용
    python code/06_review_checks.py
    python code/07_targets_and_metrics.py
    python code/08_bootstrap_and_sensitivity.py   # 부트스트랩 200회
    python code/09_replacement_analysis.py
    python code/10_extra_analyses.py
    python code/11_make_llm_prompts.py
    python code/12_cancel_reorder.py
    python code/13_variation_magnitude.py
    python code/14_audit_independent_check.py
    python code/15_rq1_rule_list_change.py
    python code/16_window_slide.py --check && python code/16_window_slide.py
    python code/17_download_external.py
    python code/18_external_replication.py
    python code/22_external_bootstrap.py          # 독립 자료 부트스트랩 200회(복제값 external_bootstrap_reps.csv 포함)
    python code/24_equivalence.py                 # 규칙 효과 동등성 검정(±1%p, TOST·95% 구간)
    python code/25_sensitivity_equivalence.py     # 타깃 비율 5·10·20% 동등성(탐색적)
    python code/26_rq4_cost_estimate.py           # RQ4 비용 추정(API 호출 없음)
    python code/27_verify_from_excel.py input_data/online_retail_II.xlsx output/verification/verify_from_excel.csv  # 독립 검증: 명세만으로 재구현
    python code/28_verify_equivalence_mc.py output/verification/verify_equivalence_mc.csv  # 독립 검증: 규칙 효과·TOST 재계산
    python code/29_short_history.py               # 이력이 짧은 고객 규칙 효과 구간·독립 자료 확인(탐색적, D24)
    python code/30_rq4_capture_link.py --selftest # RQ4 규칙 → 포착률·과잉 정제 (기준 규칙 재현 점검, D26)

RQ4(LLM 실험)는 API 키가 있어야 실제로 호출됩니다. 키는 환경 변수 `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`에서만 읽으며, 코드나 기록에 남기지 않습니다.

    python code/19_rq4_api_runner.py list-models
    python code/19_rq4_api_runner.py smoke        # 소량 호출 검증(연구 프롬프트 없음, etc/ai_experiment/SMOKE_TEST.md)
    python code/19_rq4_api_runner.py mock-test    # 키 없이 회사별 호출 경로 120회 모의 점검(D25)
    python code/19_rq4_api_runner.py freeze --ids claude_top=...,claude_mid=...,gpt_top=...,gemini_top=...,gemma=...  # 모델 ID·고정 시각 기록(D25·D26)
    python code/19_rq4_api_runner.py plan --stage 1
    python code/19_rq4_api_runner.py run --stage 1 --dry-run
    python code/19_rq4_api_runner.py run --stage 1
    python code/21_rq4_blind.py blind         # 응답 가리기 → 채점표
    python code/21_rq4_blind.py unblind       # 채점표 + 가림 키 → 규칙 항목표
    python code/20_rq4_consistency.py         # 반복 일관성 지표와 20회 확대 판정
    python code/30_rq4_capture_link.py        # LLM 규칙 적용 포착률·과잉 정제 비율, 정보 수준별·등급별 요약(모델 순위 없음)

## 코드 목록 (`code/`)
- 00 원본 다운로드, 01 프로파일링, 02 AI 예비 실행용 20행 표본, 03 수량 상한 후보 비교, 04 분석 대상 U·N·k
- 05 24개 시나리오 생성·검증, 06 리뷰 대응 수치, 07 평가 실적·상위 10% 선정·Jaccard·포착률
- 08 부트스트랩 구간·분해 회귀·사양 곡선·민감도, 09 교체 고객, 10 추가 분석(늦게 처음 관측된 고객, Gamma-Gamma, 무작위 삭제 대조)
- 11 LLM 프롬프트(L2·L3), 12 취소 후 재주문(탐색적), 13 변동 크기 비교, 14 pandas만으로 독립 재계산해 대조
- 15 RQ1 규칙별 명단 교체, 16 기간 분할(학습 12개월·평가 6개월, 7개 창), 17 독립 자료 다운로드, 18 독립 자료 재현
- 19 RQ4 API 실행기, 20 RQ4 일관성 지표, 21 RQ4 응답 가리기, 22 독립 자료 전체 파이프라인 부트스트랩, 23 영문 원고용 그림(저장된 결과로 다시 그림), 24 규칙 효과 동등성 검정(사후 결정, D20), 25 타깃 비율별 동등성(D22), 26 RQ4 비용 추정, 30 RQ4 포착률·과잉 정제 연결(D26)
- 공통 모듈: `rules_config.py`(사전 고정 규칙 값), `cleaning.py`(취소 매칭), `targeting.py`(선정 방법·동점 처리), `bgnbd.py`(BG/NBD)
- 원고 생성 스크립트(결과 CSV를 읽어 원고 docx를 만드는 코드)는 원고 본문을 담고 있어 공개 저장소에 두지 않습니다(심사 전 원고 비공개).

## 폴더
- `codebook/`: 변수 설명
- `output/`: 코드가 만든 집계 결과와 그림. 대용량 중간 파일(`output/scenarios/`, `output/eval/`, `output/bootstrap/`, `*.parquet`)은 올리지 않으며 코드로 다시 만듭니다.
- `etc/`: 계획서, 수정 기록, 날짜별 기록, 자료 이용 조건 확인, 독립 자료 명세, 참고문헌 점검, AI 실험 규약·프롬프트·채점 규약(`ai_experiment/`)
- 원고·투고 파일은 심사 전이라 이 저장소에 올리지 않습니다. 원고의 모든 표·수치는 `output/`의 결과 파일과 위 코드로 다시 만들 수 있습니다.

## 라이선스
코드는 MIT 라이선스(`LICENSE`)를 따릅니다. 자료의 권리와 이용 조건은 각 배포처를 따릅니다.
