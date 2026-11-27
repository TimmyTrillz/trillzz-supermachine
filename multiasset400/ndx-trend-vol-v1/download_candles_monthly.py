"""Download Dukascopy USATECHIDXUSD hourly bid/ask candles by UTC month.

Each side is a separate provider request. Failures get four retries after
30/60/120/240 seconds; no candle data are filled or synthesized.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import lzma
import random
import struct
import time
from datetime import date
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

SYMBOL = "USATECHIDXUSD"
BASE = f"https://datafeed.dukascopy.com/datafeed/{SYMBOL}"
HERE = Path(__file__).resolve().parent
ARCHIVE = HERE / "data" / "hourly"
RETRY_DELAYS = (30, 60, 120, 240)
RECORD = struct.Struct(">IIIIIf")


def url_for(year: int, month: int, side: str) -> str:
    return f"{BASE}/{year}/{month-1:02d}/{side}_candles_hour_1.bi5"


def get_file(year: int, month: int, side: str) -> dict:
    url = url_for(year, month, side)
    target = ARCHIVE / str(year) / f"{month:02d}" / f"{side}.bi5"
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        packed = target.read_bytes()
        raw = lzma.decompress(packed)
        return describe(target, url, packed, raw, "cached", 0, [])

    attempts = []
    for retry in range(len(RETRY_DELAYS) + 1):
        try:
            req = Request(url, headers={"User-Agent": "ndx-trend-vol-research/1.0"})
            with urlopen(req, timeout=45) as response:
                status = response.status
                packed = response.read()
            if status != 200:
                raise RuntimeError(f"HTTP {status}")
            if not packed:
                raise RuntimeError("HTTP 200 returned empty body")
            raw = lzma.decompress(packed)
            if not raw or len(raw) % RECORD.size:
                raise ValueError(f"invalid decompressed candle bytes: {len(raw)}")
            target.write_bytes(packed)
            return describe(target, url, packed, raw, "downloaded", retry + 1, attempts)
        except HTTPError as exc:
            detail = f"HTTPError: HTTP Error {exc.code}: {exc.reason}"
            retryable = exc.code == 429 or exc.code >= 500
        except (URLError, TimeoutError, OSError, ValueError, RuntimeError) as exc:
            detail = f"{type(exc).__name__}: {exc}"
            retryable = True
        attempts.append(detail)
        if not retryable or retry == len(RETRY_DELAYS):
            return {
                "year": year, "month": month, "side": side, "url": url,
                "status": "failed", "attempts": retry + 1,
                "errors": attempts,
            }
        delay = RETRY_DELAYS[retry]
        jitter = random.uniform(0, min(5, delay * 0.1))
        time.sleep(delay + jitter)
    raise AssertionError("unreachable")


def describe(target: Path, url: str, packed: bytes, raw: bytes,
             status: str, attempts: int, retry_errors: list[str]) -> dict:
    records = [RECORD.unpack_from(raw, i) for i in range(0, len(raw), RECORD.size)]
    offsets = [r[0] for r in records]
    return {
        "status": status, "attempts": attempts, "retry_errors": retry_errors,
        "url": url,
        "file": str(target.relative_to(HERE)),
        "sha256": hashlib.sha256(packed).hexdigest(),
        "bytes_compressed": len(packed), "bytes_decompressed": len(raw),
        "record_count": len(records), "first_offset_seconds": min(offsets),
        "last_offset_seconds": max(offsets),
    }


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--start", default="2015-01", help="inclusive YYYY-MM")
    p.add_argument("--end", default="2020-12", help="inclusive YYYY-MM")
    p.add_argument("--one-month", action="store_true", help="download only --start month")
    args = p.parse_args()
    sy, sm = map(int, args.start.split("-"))
    ey, em = map(int, args.end.split("-"))
    first, last = date(sy, sm, 1), date(ey, em, 1)
    months = []
    y, m = first.year, first.month
    while (y, m) <= (last.year, last.month):
        months.append((y, m))
        if (y, m) == (last.year, last.month) or args.one_month:
            break
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)

    ARCHIVE.mkdir(parents=True, exist_ok=True)
    for y, m in months:
        month_entry = {"month": f"{y:04d}-{m:02d}", "symbol": SYMBOL, "sides": {}}
        for side in ("BID", "ASK"):
            month_entry["sides"][side] = get_file(y, m, side)
            print(json.dumps(month_entry["sides"][side]), flush=True)
        month_entry["coverage"] = (
            "both_sides_present" if all(
                month_entry["sides"][s].get("status") in ("downloaded", "cached")
                for s in ("BID", "ASK")
            ) else "incomplete"
        )
        manifest = ARCHIVE / "coverage.jsonl"
        with manifest.open("a", encoding="utf-8") as f:
            f.write(json.dumps(month_entry, sort_keys=True) + "\n")
        print(json.dumps({"month": month_entry["month"], "coverage": month_entry["coverage"]}), flush=True)
        if month_entry["coverage"] != "both_sides_present":
            return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
