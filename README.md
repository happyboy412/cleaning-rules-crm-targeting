# 프로젝트 폴더 안내 (202232044 임준형)

- input_data/: 원본 데이터. online_retail_II.xlsx (UCI 원본, 수정 금지), download_log.txt (출처·시각·SHA-256)
- code/: 분석 코드. 번호 순서대로 실행합니다. 모든 데이터 처리는 코드로만 합니다(엑셀에서 손으로 고치지 않음).
  - 00_download_data.py: UCI에서 원본 다운로드
  - 01_profile_online_retail.py: 기초 프로파일링 → output/profile_report.md
  - 02_make_ai_sample.py: AI 실험 예비 실행(2026-11-25)용 20행 익명 샘플 → etc/ai_experiment/pilot_20rows/
  - 03_extreme_qty_candidates.py: S3 극단 수량 기준 후보 비교 → output/s3_extreme_qty_candidates.md
  - 04_population_nk.py: 0단계 고정 전처리 뒤 분석 대상 U, N, k 계산 → output/population_nk.md
  - 06_review_checks.py: 사전 고정 뒤 리뷰 대응 수치 → output/review_checks.md (etc/deviation_log.md의 근거)
  - 05_make_scenarios.py: 24개 정제 시나리오의 학습기간 데이터 생성과 검증 → output/scenarios/ (커밋 안 함, 다시 실행해 만듦), output/scenarios_manifest.csv, output/scenarios_check.md
  - 07_targets_and_metrics.py: 평가 실적 Y, 24개 시나리오 × 5개 방법 상위 10% 선정, Jaccard·포착률 → output/metrics.csv, output/metrics_report.md, output/eval/
  - 08_bootstrap_and_sensitivity.py: 부트스트랩 200회 신뢰구간, 분해 회귀, 사양 곡선, 민감도 분석 → output/inference_report.md, bootstrap_ci.csv, rule_effects.csv, decomposition.csv, sensitivity.csv, figures/spec_curve.png
  - 09_replacement_analysis.py: 교체 고객 분석 → output/replacement_report.md
  - 10_extra_analyses.py: 첫 관측 2010-03 이후 고객, Gamma-Gamma, 무작위 삭제 대조 → output/extra_analyses.md
  - 12_cancel_reorder.py: 탐색적 분석, 취소 후 재주문 고객 → output/cancel_reorder.md
  - 13_variation_magnitude.py: 정제 변동의 크기를 금액·교체 인원·방법 차이·표본 변동과 비교(새 분석 없음) → output/variation_magnitude.md, figures/variation_magnitude.png
  - 14_audit_independent_check.py: 실험 전 점검. pandas만으로 원본 적재·모집단·고객별 순매출과 구매일 수·Y·명단·BG/NBD(lifetimes)를 따로 다시 계산해 파이프라인 결과와 대조 → output/audit_independent_check.md (엑셀을 다시 읽어 몇 분 걸림)
  - 16_window_slide.py: 기간 분할 민감도(12개월 학습·6개월 평가, 한 달씩 7개 창). --check로 주 분석 재현 확인 → output/window_slide.md
  - 17_download_external.py: 독립 데이터(CDNOW, Olist, Complete Journey) 다운로드 → input_data/external/ (SHA-256 기록)
  - 18_external_replication.py: 독립 데이터 재현 분석(명세 etc/external_replication_spec.md) → output/external/external_replication.md
  - 15_rq1_rule_list_change.py: RQ1 보완. 규칙 하나만 다른 시나리오 쌍끼리 명단 교체 인원·Jaccard·적중률 차이, 아무 두 시나리오 사이 최대 교체 → output/rq1_rule_list_change.md, .csv, rq1_max_swap_any_pair.csv
  - 11_make_llm_prompts.py: AI 실험 L2·L3 프롬프트 → etc/ai_experiment/L2_prompt.txt, L3_prompt.txt
  - bgnbd.py, cleaning.py, targeting.py: BG/NBD 적합 함수, 취소 매칭 함수 (05·07이 가져다 씀)
  - rules_config.py: 사전 고정한 정제 규칙 값(S2 비상품 코드 목록, 0단계 공통 제외, S3 수량 상한 600, 적용 순서, 기준 시나리오). 다른 코드가 가져다 씀
- codebook/: 변수 설명 (codebook.md)
- output/: 코드가 만든 결과 (다시 실행하면 같은 결과가 나옴)
- etc/: 기타 파일 (프로포절, AI 실험 기록, 수정 기록 deviation_log.md, 일자별 기록 daily_log.md 등)
- Manuscript: 논문 파일 하나만 유지하며 계속 수정

실행 (프로젝트 폴더에서):
    pip install duckdb pandas openpyxl pyarrow scipy matplotlib
    python code/00_download_data.py
    python code/01_profile_online_retail.py input_data/online_retail_II.xlsx
    python code/02_make_ai_sample.py
    python code/03_extreme_qty_candidates.py
    python code/04_population_nk.py
    python code/05_make_scenarios.py
    python code/05_make_scenarios.py 144   # 수량 상한 144 민감도용
    python code/07_targets_and_metrics.py
    python code/08_bootstrap_and_sensitivity.py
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
    python code/06_review_checks.py

## 원고
- 202232044_임준형_Manuscript.docx: 원고 초안. 이 파일 하나만 계속 고쳐 씀(버전 파일 만들지 않음).
