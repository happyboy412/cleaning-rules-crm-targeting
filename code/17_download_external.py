"""17. 독립 데이터 다운로드 (2026-11-26 교수님 제안 '독립 데이터 추가', 수정 기록 D16)

CDNOW: BG/NBD 문헌의 표준 자료(Fader, Hardie, & Lee, 2005a). 원 배포처(brucehardie.com)는 이 실행 환경에서
  접속이 막혀 있어, 같은 파일을 그대로 담아 배포하는 Python lifetimes 패키지 저장소 사본을 받는다.
Olist: 브라질 전자상거래 공개 자료(Olist, 2018). Olist 공식 GitHub 저장소(olist/work-at-olist-data)의 datasets 폴더.
Complete Journey: dunnhumby 공개 자료(2,469가구, 2017년 1년 식료품 구매). dunnhumby 배포 페이지는 이 환경에서 막혀 있어,
  같은 자료를 parquet로 담아 PyPI에 배포하는 completejourney-py 0.1.0 휠을 받아 transactions·products 파일을 꺼낸다.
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
# Complete Journey: PyPI 휠에서 꺼냄
import io, json, zipfile  # noqa: E401,E402
meta = json.loads(urllib.request.urlopen("https://pypi.org/pypi/completejourney-py/0.1.0/json", timeout=120).read())
whl = [u for u in meta["urls"] if u["filename"].endswith(".whl")][0]
wb = urllib.request.urlopen(whl["url"], timeout=300).read()
assert hashlib.sha256(wb).hexdigest() == whl["digests"]["sha256"]
(OUT / "completejourney").mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(io.BytesIO(wb)) as z:
    for f in ["transactions.parquet", "products.parquet"]:
        b = z.read(f"completejourney_py/data/{f}")
        (OUT / "completejourney" / f).write_bytes(b)
        log.append(f"source: {whl['url']} (휠 sha256 {whl['digests']['sha256']}) 안의 completejourney_py/data/{f}\n"
                   f"saved: completejourney/{f}\nbytes: {len(b)}\nsha256: {hashlib.sha256(b).hexdigest()}\n"
                   f"downloaded_at_utc: {datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')}\n"
                   "license: dunnhumby The Complete Journey (dunnhumby 이용 조건; 패키지 라이선스와 별개, 논문 사용 전 확인 필요)\n")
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
