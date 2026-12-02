# ECRA 투고 점검표 (D24, 2026-12-01)

목표 학술지: 1순위 Electronic Commerce Research and Applications(ECRA, Elsevier), 2순위 Expert Systems with Applications(ESWA).
공식 투고 안내 페이지(ScienceDirect·elsevier.com)는 이 환경에서 열리지 않아 2차 자료 기준으로 맞췄음. **투고 전 공식 Guide for Authors로 아래 "확인 필요" 항목 재확인할 것.**

## 파일 구성 (이중 익명 심사)
| 파일 | 내용 | 만드는 법 |
|---|---|---|
| Manuscript_anonymized.docx | 저자·소속·메모·작성 예정 상자·저장소 링크 뺀 본문 | `ANON=1 node code/docs/make_manuscript_en.js etc/submission/ECRA/Manuscript_anonymized.docx` |
| 202232044_임준형_ECRA_TitlePage.docx | 제목, 저자(공저자 확정 필요), 교신 저자, 저장소 링크, CRediT, 이해 상충, 연구비, 생성형 AI 사용 선언 | `python code/docs/make_ecra_submission.py` |
| 202232044_임준형_ECRA_CoverLetter.docx | ECRA 범위(전자상거래 데이터 분석·CRM) 적합성, 핵심 결과, 이중 익명 안내 | 같은 코드 |
| Highlights | 원고 안 5개(각 85자 이내). 투고 시스템에 별도 파일로 낼 경우 원고에서 복사 | 원고 |

## 형식 점검
| 항목 | 2차 자료 기준 | 현재 | 상태 |
|---|---|---|---|
| 초록 | 250단어 이내 | 231단어 | 충족 (RQ4 한 문장 추가 시 250 넘지 않게) |
| 키워드 | 1~7개 | 7개 | 충족 |
| Highlights | 3~5개, 각 85자(공백 포함) 이내 | 5개, 최대 81자 | 충족 |
| 참고문헌 | 첫 투고는 일관된 양식이면 허용(Your Paper Your Way) | 저자-연도(APA 유사) | 확인 필요 |
| 데이터·코드 공개 문구 | Data availability 문단 | 익명본은 링크 숨김, 제목 페이지에 실제 링크 | 충족 |
| 그래픽 초록 | 선택(권장) | 투고부속자료_초안.docx에 안 3개(로컬·Drive 보관) | 선택 |
| 분량 | 명시 한도 확인 못 함 | 본문+표+부록 약 11,500단어 | 확인 필요 |
| 생성형 AI 선언 | 별도 절 필요 | 제목 페이지에 초안 | 저자 확인 필요 |

## 투고 전 남은 일
- 공저자·교신 저자 이메일·ORCID 확정(제목 페이지·커버레터의 [To be completed]).
- RQ4 결과 반영(초록 한 문장, 5.6, 결론).
- Complete Journey 게재 허락 회신 반영(불허 시 해당 결과 삭제).
- 영문 교정: RQ4 결과까지 들어간 최종본으로 한 번만 받기(교수님 12/02 답변). 초록은 이미 228단어.
- ESWA로 옮길 경우: 범위를 "전문가 시스템·의사결정 지원"으로 커버레터 재작성, 하이라이트 형식은 같음, 분량 한도 재확인.
- (D25 심사 시각 점검) ECRA 게재 논문 인용 없음 → 전자상거래 고객 가치·반품/취소 관련 ECRA 논문 2~3편을 원문 확인 후 서론·논의에 추가.
  - 12/02 반영: Morisada, Miwa, & Dahana (2019, ECRA 33, 100822; 서론 가치 기반 선정 근거), Chen, Kuo, Wu, & Tang (2009, ECRA 8(5), 241–251; 서론 RFM 소개) 추가, 반품/취소 관련으로 Tian, Yan, Zhou, & Yan (2025, ECRA 72, 101509; 5.5 취소 후 재주문 해석) 추가(Crossref로 서지 확인, 참고문헌 41편)
- (D25) 익명 심사본에서 저장소 링크는 숨겼지만 공개 저장소 이름으로 저자 추정 가능 → 심사 중 익명 사본(anonymous GitHub 등) 사용 여부 결정.
- (D25) 영문판에서 "지도교수 제안" 표현 삭제(사후 추가 사실은 그대로 명시), 이력이 짧은 고객 결과는 "점추정 증가, 구간 넓음"으로 수위 조정, 한계에 별도 항목 추가.
- (12/02 결정, 교수님 답변 반영) GitHub 저장소는 공개 유지. 원고 전문·투고 파일·원고 생성 스크립트는 저장소에 올리지 않음(이력에서도 제거, D26). 익명 심사본에는 익명 사본 링크(anonymous GitHub 등) 사용.
