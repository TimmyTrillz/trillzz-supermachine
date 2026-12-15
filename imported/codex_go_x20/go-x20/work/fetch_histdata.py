from concurrent.futures import ThreadPoolExecutor
import hashlib
from html.parser import HTMLParser
from http.cookiejar import CookieJar
from pathlib import Path
import time
from urllib.parse import urlencode, urljoin
from urllib.request import build_opener, HTTPCookieProcessor, Request
from zipfile import ZipFile

BASE = "https://www.histdata.com"
CACHE = Path(__file__).parent / "quotes"
CACHE.mkdir(exist_ok=True)

class Form(HTMLParser):
    active = False
    def __init__(self):
        super().__init__()
        self.fields = {}
        self.action = None
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "form" and attrs.get("id") == "file_down":
            self.active = True
            self.action = attrs["action"]
        if self.active and tag == "input" and attrs.get("type") == "hidden":
            self.fields[attrs["name"]] = attrs["value"]
    def handle_endtag(self, tag):
        if tag == "form":
            self.active = False

def fetch(job):
    symbol, year, month = job
    target = CACHE / f"{symbol}_{year}{month:02}.zip"
    page = f"{BASE}/download-free-forex-historical-data/?/ascii/tick-data-quotes/{symbol.lower()}/{year}/{month}"
    if target.is_file():
        return
    for attempt in range(3):
        try:
            client = build_opener(HTTPCookieProcessor(CookieJar()))
            user_agent = "Mozilla/5.0"
            with client.open(Request(page, headers={"User-Agent": user_agent, "Cache-Control":"no-cache"}), timeout=20) as response:
                form = Form()
                form.feed(response.read().decode())
            if not form.action or form.fields.get("fxpair") != symbol or form.fields.get("datemonth") != f"{year}{month:02}":
                raise ValueError("download form does not match requested cohort")
            request = Request(urljoin(BASE, form.action), urlencode(form.fields).encode(),
                              headers={"User-Agent":user_agent,"Referer":page,"Origin":BASE})
            with client.open(request, timeout=65) as response:
                data = response.read()
            if not data.startswith(b"PK"):
                raise ValueError(f"Expected ZIP, got {data[:120]!r}")
            temporary = target.with_suffix(".tmp")
            temporary.write_bytes(data)
            with ZipFile(temporary) as archive:
                if archive.testzip() or not any(x.endswith(".csv") for x in archive.namelist()):
                    raise ValueError("invalid ZIP contents")
            temporary.replace(target)
            print(target.name, len(data), hashlib.sha256(data).hexdigest(), flush=True)
            return
        except Exception as exc:
            print(target.name, type(exc).__name__, str(exc), flush=True)
            time.sleep(2 ** attempt)

if __name__ == "__main__":
    jobs = [(s, 2026, m) for s in ("EURUSD", "AUDUSD") for m in (5, 6, 7, 8, 9, 10)]
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(fetch, jobs))


