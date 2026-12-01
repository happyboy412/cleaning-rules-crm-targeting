# 참고문헌 서지 확인 (2026-11-26)

웹 페이지(출판사·학회·기관 저장소·RePEc 등)에서 저자, 연도, 제목, 권호, 쪽수, DOI를 대조했다. 실행 환경에서 Crossref API와 일부 출판사 페이지는 막혀 있었다.
"확인 필요"는 어떤 페이지에서도 그 항목을 확인하지 못했다는 뜻이며, 틀렸다는 뜻은 아니다. 원고 제출 전에 도서관 DB나 원문 PDF로 직접 확인할 것.

| 문헌 | 결과 | 고친 것 / 남은 것 | 확인한 곳 |
|---|---|---|---|
| Ascarza (2018) JMR | 저널·권(55)·호(1)·DOI 10.1509/jmr.16.0163 확인 | **쪽수 80–98 확인 필요** | AMA 수상 소식 페이지 2곳 |
| Bendinelli et al. (2025) | 저자 3명(Tommaso Bendinelli, Artur Dox, Christian Holz)·제목·ICLR 2025 Workshops: FM-Wild 일치 (2026-11-30 확인) | 확인 완료 | mlanthology.org, arXiv 2503.06664v1 |
| Chen (2012) 데이터 | 기존과 같음 | – | UCI DOI |
| Chen, Sain, & Guo (2012) | 저자·권호·쪽수 일치 | DOI 10.1057/dbm.2012.17 추가 | LSBU 저장소, Sciencegate |
| Coussement et al. (2014) | 저자·67(1)·2751–2758 일치 | DOI 10.1016/j.jbusres.2012.09.024 추가 | IDEAS, EconPapers |
| Crone et al. (2006) | 저자·173(3)·781–800 일치 | DOI 10.1016/j.ejor.2005.07.023 추가 (Unpaywall이 같은 논문 pii로 연결함을 확인, DOI 문자열은 출판사 페이지에서 직접 보지 못함) | IDEAS, IAOR, Unpaywall |
| Devriendt et al. (2018) Big Data | 6(1)·13–41 확인 | DOI 10.1089/big.2017.0104 추가 | researchr BibTeX |
| Fader et al. (2005a) Marketing Science | 24(2)·275–284 일치 | 제목 앞부분 따옴표 표기 확인, DOI 10.1287/mksc.1040.0098 추가 | IDEAS |
| Fader et al. (2005b) JMR | 42(4)·415–430 확인 | DOI 10.1509/jmkr.2005.42.4.415 추가 | INFORMS 참고문헌 목록, Bohrium |
| Lemmens & Gupta (2020) | 39(5)·956–973 확인 | 새로 추가, DOI 10.1287/mksc.2020.1229 | 에라스뮈스대 Pure |
| Li et al. (2021) CleanML | 저자 6명·ICDE 2021 일치 | **제목 고침**: ICDE 판 제목은 "A **Benchmark** for Evaluating …"(arXiv 판은 "A Study for …"). **쪽수·DOI 확인 필요** | Chu Data Lab 페이지, arXiv |
| Mohammed et al. (2025) | 저자 9명·132·102549·DOI 일치 | – | UvA DARE, HPI |
| Narayan et al. (2022) PVLDB | 16(4)·738–746·2022·DOI 일치 | – | 논문 PDF 첫 쪽 |
| Simonsohn et al. (2020) | 4(11)·1208–1214·DOI 일치 | 호(11) 추가 | IDEAS |
| Steegen et al. (2016) | 11(5)·702–712·DOI 일치 | DOI 추가 | 논문 PDF 첫 쪽 |
| Venkatesan & Kumar (2004) JM | 68(4)·106–125 확인 | 새로 추가. **DOI 확인 필요** | INFORMS 참고문헌 목록, 중국 학술 DB |
| Wübben & von Wangenheim (2008) JM | 제목만 확인 | **권호 72(3)·쪽수 82–93·DOI 확인 필요** (저장소 페이지가 막힘) | – |

## 후보로 검토했으나 넣지 않은 것
- 없음. Ascarza (2018), Lemmens & Gupta (2020), Devriendt et al. (2018)는 서론의 가치 기반 대 업리프트 문단에 인용함. 내용(주장) 요약은 초록 수준에서 쓴 것이므로 원문을 읽고 인용 문장이 맞는지 확인할 것.

## 2026-11-30 재확인
- Bendinelli et al. (2025): 확인 완료(위 표).
- Ascarza (2018) 쪽수, Li et al. (2021) ICDE 쪽수·DOI, Venkatesan & Kumar (2004) DOI, Wübben & von Wangenheim (2008) 권호·쪽수·DOI: 다시 찾았으나 이 실행 환경에서 출판사 페이지(doi.org, SAGE), Crossref API, 대학 저장소(econbiz, mediaTUM, City 저장소)가 모두 막혀 확인하지 못함. **준형 님이 학교 도서관 DB(Web of Science·Scopus)나 Google Scholar에서 확인 필요.** 표시된 [확인 필요] 표기는 원고에 그대로 둠.

## 2026-12-01 준형 님 확인 결과 반영 (도서관 DB·원문 확인, 2026-11-30 전달)
위 표의 "확인 필요" 항목은 모두 준형 님 확인으로 해소됨. 참고문헌(code/docs/refs.txt)은 아래 서지로 확정(원고 반영 커밋 b4c4002, 추가 4건은 2026-12-01).

| 문헌 | 확인 결과 | 상태 |
|---|---|---|
| Ascarza (2018) JMR 55(1) | 쪽수 80–98 일치, DOI 10.1509/jmr.16.0163 | 확정 |
| Li et al. (2021) CleanML, ICDE | 쪽수 13–24, DOI 10.1109/ICDE51399.2021.00009. 제목은 "CleanML: A **study** for evaluating …"이 맞음(IEEE Xplore 제목 2026-12-01 확인). 위 표의 '제목 고침(Benchmark)' 판단은 틀렸음 | 확정 |
| Venkatesan & Kumar (2004) JM 68(4), 106–125 | DOI 10.1509/jmkg.68.4.106.42728 | 확정 |
| Wübben & von Wangenheim (2008) JM | 72(3), 82–93, DOI 10.1509/jmkg.72.3.082 | 확정 |
| Pham & Oh (2021) JCP | 원고판 표기 21(1)은 오기, 출판본 31(1), 163–176, DOI 10.1002/jcpy.1209 | 확정 |
| Salminen et al. (2023) J Marketing Analytics | 저자 4인(Salminen, Mustak, Sufyan, Jansen), 11(4), 677–692 | 확정 |
| Inala et al. (2024) arXiv:2409.18475 | 멀티버스 분석 언급 문장 p. 10, 4.2절(Hypothesis exploration)에 있음(준형 님 확인). **저자는 9인**(Inala, Wang, Drucker, Ramos, Dibia, Riche, Brown, Marshall, Gao; arXiv 초록 페이지 2026-12-01 확인). 전달받은 4인 표기(Inala, Ramos, Jang, Wang)와 달라 arXiv 표기를 씀 | 확정(저자 표기 수정) |
| Fröberg & Rosengren (2020) SSRN 3772725 | 작업 논문, 원문 확보(준형 님). SSRN 페이지는 이 환경에서 접근 불가 | 확정(준형 님 확인 기준) |
| Olbrich & Lindenbeck (2016) IMTC 15th, Venice, pp. 1–9 | 원문 확보(준형 님). DOI 없음 | 확정(준형 님 확인 기준) |
| Lindenbeck & Olbrich (2019) AMS WMC 2018 프로시딩, Springer, pp. 55–67 | 쪽수 일치. **DOI는 …02568-7_17이 맞음**(전달받은 _16은 같은 책의 다른 장 "New Dimensions of Postpurchase Behavior …"으로 연결됨; Springer 장 페이지 2026-12-01 확인). 초록: 독일 보험사 고객 자료, 행동 자료가 인구통계 자료보다 예측력이 높음 | 확정(DOI 수정) |

원고 인용 위치(2026-12-01 추가 4건): 서론 1문단(Fröberg & Rosengren), 서론 1문단 끝(Lindenbeck & Olbrich, Olbrich & Lindenbeck), 서론 3문단 LLM 문장(Inala et al.). Fröberg & Rosengren과 Olbrich & Lindenbeck(2016)은 원문을 이 환경에서 읽지 못해 제목 수준의 중립적 문장으로만 인용함 → 원문과 맞는지 준형 님 최종 확인 권장.

### 2026-12-01 원문 대조 완료 (준형 님, 원문 PDF)
- Fröberg & Rosengren (2020): 원문 p. 2 초록, pp. 5–6. 오프라인 소매(식료품·뷰티·약국)에서 관리자 휴리스틱과 자동화 머신러닝의 단기 고객 가치 예측 비교 → 서론 문장과 일치.
- Lindenbeck & Olbrich (2019): 초록 "behavioral data achieve better predictability than demographic data" → 서론 문장과 일치, 저자 순서·연도 일치.
- Olbrich & Lindenbeck (2016): 제목·초록·결론(pp. 1, 6–7), 과거 매출을 단순 합산하지 않고 코호트별로 세분해 보아야 한다는 주장 → 서론 문장과 일치.
- 결론: 서론 인용 문장 수정 없음. 위 '제목 수준 인용' 주의 사항은 해소됨.
