"""S004 equity-index source probe: downloads SMALL samples from free official sources, with a hard end-date guard.

Every URL must carry a server-side end date <= 2024-12-31 (FRED `coed=`, ECB `endPeriod=`); `guard_url` refuses
anything else, including `lastNObservations` (see outputs/s004/DATA_ACCESS_INCIDENT_LOG.md, incident 1).
Raw responses go to external_data/raw/equity/<source>_<id>/ with a manifest line (sha256, URL, retrieval time).
Raw files are NOT redistributed in the handoff when the provider's terms restrict reproduction (FRED's S&P/Nasdaq/Dow
series carry third-party copyright notices).
Usage: python -I src/s004_equity_sources.py
"""
import hashlib
import json
import os
import re
import sys
import time
import urllib.request
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "external_data", "raw", "equity")
MANIFEST = os.path.join(RAW, "EQUITY_MANIFEST.jsonl")
UA = {"User-Agent": "research-client/1.0"}
LAST = "2024-12-31"

SAMPLES = [  # (source, id, url, currency_block, note)
    ("fred", "SP500", f"https://fred.stlouisfed.org/graph/fredgraph.csv?id=SP500&cosd=2024-10-01&coed={LAST}", "USD",
     "S&P 500 price index, daily close; FRED keeps ~10 years only; S&P DJI copyright notice"),
    ("fred", "NASDAQCOM", f"https://fred.stlouisfed.org/graph/fredgraph.csv?id=NASDAQCOM&cosd=2024-10-01&coed={LAST}", "USD",
     "Nasdaq Composite price index, daily close, from 1971; Nasdaq copyright notice"),
    ("ecb", "FM.M.U2.EUR.DS.EI.DJES50I.HSTA",
     f"https://data-api.ecb.europa.eu/service/data/FM/M.U2.EUR.DS.EI.DJES50I.HSTA?startPeriod=2024-10&endPeriod=2024-12&format=csvdata",
     "EUR", "Euro Stoxx 50, MONTHLY AVERAGE of closes only (no daily series in the ECB portal)"),
]


def guard_url(url):
    if "lastNObservations" in url or "firstNObservations" in url:
        raise ValueError("relative-observation queries are refused (they can return protected-period data)")
    m = re.search(r"(?:coed|endPeriod)=(\d{4}-\d{2}(?:-\d{2})?)", url)
    if not m:
        raise ValueError("URL lacks a server-side end date")
    end = m.group(1) if len(m.group(1)) == 10 else m.group(1) + "-28"
    if end > LAST:
        raise ValueError(f"end date {m.group(1)} is after {LAST}")
    return True


def fetch(source, sid, url, block, note):
    guard_url(url)
    b = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90).read()
    d = os.path.join(RAW, f"{source}_{sid.replace('.', '_')}")
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, "sample.csv")
    open(p, "wb").write(b)
    txt = b.decode("utf-8", "replace")
    dates = re.findall(r"(?m)(?:^|,)(\d{4}-\d{2}(?:-\d{2})?),", txt)
    if any(x > LAST for x in dates):
        os.remove(p)
        raise RuntimeError("provider returned dates after the guard; file deleted")
    rec = {"source": source, "id": sid, "url": url, "currency_block": block, "note": note,
           "retrieved_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "bytes": len(b),
           "sha256": hashlib.sha256(b).hexdigest(), "local_path": os.path.relpath(p, ROOT).replace("\\", "/"),
           "first_date": min(dates) if dates else None, "last_date": max(dates) if dates else None, "rows": txt.count("\n") - 1}
    with open(MANIFEST, "a") as f:
        f.write(json.dumps(rec) + "\n")
    return rec


if __name__ == "__main__":
    os.makedirs(RAW, exist_ok=True)
    for s in SAMPLES:
        r = fetch(*s)
        print(r["source"], r["id"], r["rows"], r["first_date"], r["last_date"], r["sha256"][:16])
        time.sleep(2)
