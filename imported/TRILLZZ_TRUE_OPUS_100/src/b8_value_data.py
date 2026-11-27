"""Batch 8 (currency value gate): bounded data-availability probes and magnitude inputs.

Every request carries an explicit upper bound <= 2024-12-31 (checked by `bounded`), and responses are re-checked for
dates after the bound. Raw files go to external_data/raw/value/ with a manifest (sha256, URL, retrieval time) and stay
local. Nothing here forms a signal-times-return quantity.
Probes: BIS real effective exchange rates (WS_EER), OECD PPP (annual), ALFRED CPI vintage availability.
Magnitude inputs (for power only): CPI series via FRED (US CPI-U NSA; OECD MEI CPI for EA/GB monthly, AU/NZ quarterly).
Usage: python -I src/b8_value_data.py
"""
import hashlib
import json
import os
import re
import time
import urllib.request
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "external_data", "raw", "value")
MAN = os.path.join(RAW, "VALUE_MANIFEST.jsonl")
UA = {"User-Agent": "research-client/1.0"}
LAST = "2024-12-31"

REQUESTS = [
    # (name, url, purpose)
    ("bis_REER_broad_AU_XM_GB_NZ_US", "https://stats.bis.org/api/v1/data/WS_EER/M.R.B.AU+XM+GB+NZ+US?startPeriod=1994-01&endPeriod=2024-12&format=csv",
     "BIS broad CPI-based REER (2020=100): availability and magnitude; an index, NOT a fair value"),
    ("fred_CPIAUCNS", f"https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCNS&cosd=1990-01-01&coed={LAST}", "US CPI-U NSA (BLS, public domain)"),
    ("fred_CPALTT01EZM659N", f"https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPALTT01EZM661N&cosd=1990-01-01&coed={LAST}", "Euro area CPI index (OECD MEI via FRED)"),
    ("fred_CPALTT01GBM661N", f"https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPALTT01GBM661N&cosd=1990-01-01&coed={LAST}", "UK CPI index (OECD MEI via FRED)"),
    ("fred_CPALTT01AUQ661N", f"https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPALTT01AUQ661N&cosd=1990-01-01&coed={LAST}", "Australia CPI index, quarterly (OECD MEI via FRED)"),
    ("fred_CPALTT01NZQ661N", f"https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPALTT01NZQ661N&cosd=1990-01-01&coed={LAST}", "New Zealand CPI index, quarterly (OECD MEI via FRED)"),
    ("alfred_CPIAUCNS_vintage_2010", f"https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCNS&cosd=2008-01-01&coed=2009-12-31&vintage_date=2010-01-20",
     "ALFRED vintage probe: does a 2010 vintage exist for US CPI-U NSA?"),
    ("alfred_CPALTT01GBM661N_vintage_2010", f"https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPALTT01GBM661N&cosd=2008-01-01&coed=2009-12-31&vintage_date=2010-01-20",
     "ALFRED vintage probe for an OECD-sourced foreign CPI"),
    ("oecd_PPP_GDP_AUS_EA_GBR_NZL_USA", "https://sdmx.oecd.org/public/rest/data/OECD.SDD.NAD,DSD_NAMAIN10@DF_TABLE4,/A.AUS+GBR+NZL+USA+EA20..PPP_B1GQ.......?startPeriod=1995&endPeriod=2024&format=csvfilewithlabels",
     "OECD PPP for GDP (annual): availability; current vintage only"),
]


def bounded(url):
    if "lastNObservations" in url:
        raise ValueError("relative-observation queries refused")
    m = re.search(r"(?:coed|endPeriod)=(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?", url)
    if not m:
        raise ValueError("no upper bound")
    if int(m.group(1)) > 2024:
        raise ValueError("upper bound after 2024")
    return True


def fetch(name, url, purpose):
    bounded(url)
    rec = {"name": name, "url": url, "purpose": purpose, "retrieved_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    try:
        b = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()
    except Exception as e:
        rec["status"] = f"FAILED: {e}"
        return rec
    txt = b.decode("utf-8", "replace")
    dates = re.findall(r"(?<![\d-])((?:19|20)\d{2}-\d{2}(?:-\d{2})?)(?![\d-])", txt)
    late = [x for x in dates if x[:4] > "2024"]
    if late and "vintage" not in name:
        rec["status"] = f"REJECTED: response contained {len(late)} dates after 2024; not saved"
        return rec
    p = os.path.join(RAW, name + ".csv")
    open(p, "wb").write(b)
    rec.update({"status": "OK", "bytes": len(b), "sha256": hashlib.sha256(b).hexdigest(), "local_path": os.path.relpath(p, ROOT).replace("\\", "/"),
                "first_date": min(dates) if dates else None, "last_date": max(dates) if dates else None, "lines": txt.count("\n")})
    return rec


def main():
    os.makedirs(RAW, exist_ok=True)
    for name, url, purpose in REQUESTS:
        r = fetch(name, url, purpose)
        with open(MAN, "a") as f:
            f.write(json.dumps(r) + "\n")
        print(name, r["status"], r.get("first_date"), r.get("last_date"), r.get("lines"))
        time.sleep(1.5)


if __name__ == "__main__":
    main()
