"""
00. 원본 데이터 다운로드 (UCI Online Retail II)
실행: python code/00_download_data.py   (프로젝트 폴더에서 실행)
결과: input_data/online_retail_II.xlsx (원본, 수정 금지), input_data/download_log.txt (출처·시각·SHA-256)
"""
import hashlib, io, urllib.request, zipfile, datetime
from pathlib import Path

URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
OUT = Path(__file__).resolve().parent.parent / "input_data"
OUT.mkdir(exist_ok=True)

data = urllib.request.urlopen(URL, timeout=300).read()
with zipfile.ZipFile(io.BytesIO(data)) as z:
    names = z.namelist()
    xlsx = [n for n in names if n.lower().endswith(".xlsx")][0]
    target = OUT / "online_retail_II.xlsx"
    target.write_bytes(z.read(xlsx))

sha = hashlib.sha256(target.read_bytes()).hexdigest()
log = (f"source: {URL}\nzip members: {names}\nsaved: {target.name}\n"
       f"bytes: {target.stat().st_size}\nsha256: {sha}\n"
       f"downloaded_at_utc: {datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')}\n"
       "license: CC BY 4.0 (UCI Machine Learning Repository)\n")
(OUT / "download_log.txt").write_text(log, encoding="utf-8")
print(log)
