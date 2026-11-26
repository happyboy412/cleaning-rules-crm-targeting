"""17. 독립 데이터 다운로드 (2026-11-26 교수님 제안 '독립 데이터 추가', 수정 기록 D16)

CDNOW: BG/NBD 문헌의 표준 자료(Fader, Hardie, & Lee, 2005a). 원 배포처(brucehardie.com)는 이 실행 환경에서
  접속이 막혀 있어, 같은 파일을 그대로 담아 배포하는 Python lifetimes 패키지 저장소 사본을 받는다.
Olist: 브라질 전자상거래 공개 자료(Olist, 2018). Olist 공식 GitHub 저장소(olist/work-at-olist-data)의 datasets 폴더.
실행: python code/17_download_external.py
결과: input_data/external/<자료>/<파일> (원본, 수정 금지), input_data/external/download_log.txt (출처·시각·바이트·SHA-256)
"""
import datetime
import hashlib
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "input_data" / "external"
SOURCES = {
    "cdnow": ("https://raw.githubusercontent.com/CamDavidsonPilon/lifetimes/master/lifetimes/datasets/",
              ["CDNOW_master.txt"],
              "Fader, Hardie, & Lee (2005a) 공개 자료. 학술 이용(원 배포처 brucehardie.com 조건)"),
    "olist": ("https://raw.githubusercontent.com/olist/work-at-olist-data/master/datasets/",
              ["olist_orders_dataset.csv", "olist_order_items_dataset.csv", "olist_order_payments_dataset.csv",
               "olist_customers_dataset.csv", "olist_products_dataset.csv"],
              "CC BY-NC-SA 4.0 (Olist, Brazilian E-Commerce Public Dataset)"),
}
log = []
for name, (base, files, lic) in SOURCES.items():
    (OUT / name).mkdir(parents=True, exist_ok=True)
    for f in files:
        target = OUT / name / f
        target.write_bytes(urllib.request.urlopen(base + f, timeout=300).read())
        b = target.read_bytes()
        log.append(f"source: {base + f}\nsaved: {name}/{f}\nbytes: {len(b)}\nsha256: {hashlib.sha256(b).hexdigest()}\n"
                   f"downloaded_at_utc: {datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')}\n"
                   f"license: {lic}\n")
(OUT / "download_log.txt").write_text("\n".join(log), encoding="utf-8")
print("\n".join(log))
