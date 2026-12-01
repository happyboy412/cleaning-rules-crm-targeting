# 외부 자료 이용 조건 확인 기록

## dunnhumby The Complete Journey (확인일: 2026-11-30, KST)
교수님 요청(2026-11-30): 학술 논문 게재가 허용되는지 먼저 확인하고, 약관 문구와 확인일을 방법 절에 남길 것.

확인한 곳과 문구(원문 그대로, 2026-11-30 조회):
1. dunnhumby 자료 소개 페이지 https://www.dunnhumby.com/source-files/
   - The Complete Journey 용도: "Academic research on the effects of direct marketing to customers"
   - 이 페이지에는 자료 자체의 라이선스·인용·재배포 조항이 따로 없음.
2. dunnhumby 웹사이트 이용 조건 https://www.dunnhumby.com/terms-and-conditions/ (날짜 표기 없음)
   - "(a) the material is used solely for research, personal or non-commercial purposes;"
   - "(b) the material is not modified or altered in anyway;"
   - "You are not permitted to copy, broadcast, download, store (in any medium), transmit, show or play in public, adapt or change in any way the content of this Web Site for any other purpose whatsoever without the prior written permission of dunnhumby."
   - 이 조건이 내려받는 자료 파일에도 적용되는지는 문서에 적혀 있지 않음.
3. R 패키지 completejourney 설명서(CRAN, 2025-11-25판) https://cran.r-project.org/web/packages/completejourney/vignettes/completejourney.html
   - "The Complete Journey would be ideal for academic research as it should enable one to study the effects of direct marketing to customers."
4. 우리가 받은 경로: PyPI completejourney-py 0.1.0 휠 안의 parquet(code/17_download_external.py, SHA-256은 input_data/external/download_log.txt).
   - 패키지 요약: "Data from R package completejourney". 받은 자료는 2,469가구·1,469,307행으로 R 패키지 설명서의 실제 자료 규모(2,469가구)와 같음.
   - 주의: 이 Python 패키지의 현재 문서 사이트(cunningjames.github.io/completejourney_py)는 "simulated data for educational purposes only", 학술 연구·학술지 게재에 부적합하다고 적고 있음(801가구로 설명). 우리가 받은 0.1.0 휠의 자료와 규모가 달라 문서가 다른 판을 설명하는 것으로 보이나, 확인되지 않음.

판단(2026-11-30):
- 연구 목적 사용은 dunnhumby 조건("solely for research, personal or non-commercial purposes")과 자료 소개("Academic research")에 맞음.
- **학술지 게재를 명시적으로 허용하거나 금지하는 문구는 찾지 못함.** 원자료 재배포는 서면 허가 없이 하지 않음(저장소에 자료를 올리지 않음: .gitignore의 input_data/external/*/*).
- 자료 출처를 제3자 Python 패키지가 아니라 dunnhumby(또는 R 패키지 completejourney)로 인용하고, 가능하면 dunnhumby 페이지에서 직접 받은 파일로 다시 계산해 같은지 확인(이 환경에서는 dunnhumby.com 내려받기가 막혀 있음).
- **남은 일(준형):** dunnhumby 문의처(자료 소개 페이지의 연락처)에 학술지 게재 가능 여부를 서면으로 묻고, 답을 이 파일에 기록. 답이 오기 전까지 원고에서는 Complete Journey를 '주 재현 자료(이용 조건 확인 중)'로 표기.

## 문의 기록
- 2026-11-30(KST) 준형: dunnhumby 웹사이트 Contact us 양식으로 Complete Journey 자료를 학술지 게재 논문에 써도 되는지 문의. 접수 확인 화면 문구: "Thank you. We’ve received your message and someone from our team will be in touch." **답변 대기 중.**
- 2026-11-30(KST) dunnhumby 자동 접수 확인 메일 수신(준형 님 이름으로 발송): "Your message has made it through to us. It will be reviewed by our team, and we will endeavor to respond in due course." 실질 답변 아님, 계속 대기.
- 답이 오면 날짜와 답 문구를 여기에 추가하고 원고 3.6을 고친다.

## 자료 구성 변경 (2026-12-01, 지도교수 안내, D21)
- dunnhumby 답을 기다리지 않고 CDNOW를 독립 재현 주 자료로 올림. Complete Journey는 게재 허락이 오면 추가 자료로 붙임(허락 전까지 원고에는 '추가 자료, 게재 허락 확인 중'으로 표기). Olist는 부록(경계 사례·주문 상태로 취소 규칙 부분 재현).

## CDNOW (참고)
- Fader, Hardie & Lee(2005)의 BG/NBD 논문 자료로 문헌에서 널리 쓰임. 받은 곳: lifetimes 패키지 저장소 사본(code/17). 원 배포처(brucehardie.com)는 이 환경에서 막혀 있어 조건 문구 미확인.

## Olist (참고)
- Olist가 공개한 자료(github.com/olist/work-at-olist-data). 같은 자료의 Kaggle 배포본(Brazilian E-Commerce Public Dataset by Olist)은 CC BY-NC-SA 4.0으로 배포됨.
- 2026-12-01 지도교수 안내: Olist는 이용 조건(CC BY-NC-SA)을 원고에 명시하면 됨 → 원고 3.6·영문 3.9, README에 명시(D21). 비상업 학술 이용·출처 표시·동일 조건 공유에 해당하며 원자료는 재배포하지 않음.
- 확인 권장: Kaggle 자료 페이지의 License 표기를 준형 님이 직접 한 번 확인(이 환경에서는 Kaggle 페이지를 열 수 없음).
