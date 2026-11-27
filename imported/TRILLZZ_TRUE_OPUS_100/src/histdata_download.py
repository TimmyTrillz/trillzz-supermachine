"""Polite downloader for HistData.com free ASCII tick files (bid/ask), with a hard embargo guard.

Terms checked 2026-11-20 (HISTORICAL_DATA_SOURCE_AUDIT.md): HistData states the data is shared free, "use the data at your
own will and risk"; robots.txt disallows only /wp-admin/. No redistribution licence is stated, so raw files are kept
locally and NOT redistributed in the handoff (manifest + hashes + derived statistics only).
Dukascopy is NOT downloaded: its terms prohibit robots/automated access without written consent.

EMBARGO: months >= 2024-12 are refused. HistData timestamps are EST without DST (UTC-5), so the December 2024 file would
contain ticks up to 2025-01-01 04:59 UTC, inside the protected period.
Usage: python -I src/histdata_download.py PAIR YYYYMM [PAIR YYYYMM ...]
"""
import hashlib
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "external_data", "raw_ticks", "histdata")
MANIFEST = os.path.join(ROOT, "external_data", "raw_ticks", "HISTDATA_MANIFEST.jsonl")
PAIRS = {"EURUSD", "GBPUSD", "AUDUSD", "NZDUSD"}
UA = "research-client/1.0"
LAST_ALLOWED = 202411


def guard(pair, ym):
    if pair not in PAIRS:
        raise ValueError(f"pair {pair} not in research universe")
    if not (201801 <= ym <= LAST_ALLOWED):
        raise ValueError(f"EMBARGO/RANGE: {ym} refused (allowed 201801..{LAST_ALLOWED})")


def fetch(pair, ym):
    guard(pair, ym)
    y, m = divmod(ym, 100)
    page = f"https://www.histdata.com/download-free-forex-historical-data/?/ascii/tick-data-quotes/{pair.lower()}/{y}/{m}"
    req = urllib.request.Request(page, headers={"User-Agent": UA})
    html = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")
    form = html[html.find('id="file_down"'):]
    form = form[:form.find("</form>")]
    fields = dict(re.findall(r'name="([a-z_]+)"[^>]*value="([^"]*)"', form))
    if fields.get("datemonth") != f"{ym:06d}" or fields.get("fxpair") != pair or fields.get("timeframe") != "T":
        raise RuntimeError(f"unexpected form fields {fields}")
    data = urllib.parse.urlencode(fields).encode()
    req = urllib.request.Request("https://www.histdata.com/get.php", data=data,
                                 headers={"User-Agent": UA, "Referer": page, "Content-Type": "application/x-www-form-urlencoded"})
    blob = urllib.request.urlopen(req, timeout=300).read()
    if blob[:2] != b"PK":
        raise RuntimeError(f"not a zip ({len(blob)} bytes)")
    os.makedirs(os.path.join(RAW, pair), exist_ok=True)
    path = os.path.join(RAW, pair, f"{pair}_{ym}_T.zip")
    open(path, "wb").write(blob)
    rec = {"pair": pair, "month": ym, "source_page": page, "post": "https://www.histdata.com/get.php", "platform": "ASCII", "timeframe": "T",
           "retrieved_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "bytes": len(blob),
           "sha256": hashlib.sha256(blob).hexdigest(), "local_path": os.path.relpath(path, ROOT).replace("\\", "/"),
           "timezone_convention": "EST without DST (UTC-5) per HistData specification"}
    with open(MANIFEST, "a") as f:
        f.write(json.dumps(rec) + "\n")
    return rec


if __name__ == "__main__":
    args = sys.argv[1:]
    for k in range(0, len(args), 2):
        pair, ym = args[k], int(args[k + 1])
        rec = fetch(pair, ym)
        print(rec["pair"], rec["month"], rec["bytes"], rec["sha256"][:16])
        time.sleep(3)
