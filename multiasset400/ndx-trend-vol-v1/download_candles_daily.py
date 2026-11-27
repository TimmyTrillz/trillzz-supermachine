"""Download Dukascopy USATECHIDXUSD daily bid/ask candles by year.

This file is permitted for preflight approximation only; it cannot recreate
16:00 New York bars. Never use it to score directional returns.
"""
from __future__ import annotations

import hashlib
import json
import lzma
import struct
import time
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

SYMBOL = "USATECHIDXUSD"
BASE = f"https://datafeed.dukascopy.com/datafeed/{SYMBOL}"
HERE = Path(__file__).resolve().parent
ARCHIVE = HERE / "data" / "daily_approximation"
RETRY_DELAYS = (30, 60, 120, 240)
RECORD = struct.Struct(">IIIIIf")


def get_file(year: int, side: str) -> dict:
    url = f"{BASE}/{year}/{side}_candles_day_1.bi5"
    target = ARCHIVE / str(year) / f"{side}.bi5"
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        packed = target.read_bytes()
        return describe(target, url, packed, lzma.decompress(packed), "cached", 0, [])
    retry_errors = []
    for retry in range(len(RETRY_DELAYS) + 1):
        try:
            with urlopen(Request(url, headers={"User-Agent": "ndx-trend-vol-research/1.0"}), timeout=45) as response:
                packed = response.read()
            if not packed:
                raise ValueError("HTTP 200 returned empty body")
            raw = lzma.decompress(packed)
            if not raw or len(raw) % RECORD.size:
                raise ValueError(f"invalid decompressed candle bytes: {len(raw)}")
            target.write_bytes(packed)
            return describe(target, url, packed, raw, "downloaded", retry + 1, retry_errors)
        except HTTPError as exc:
            detail = f"HTTPError: HTTP Error {exc.code}: {exc.reason}"
            retryable = exc.code == 429 or exc.code >= 500
        except (URLError, TimeoutError, OSError, ValueError) as exc:
            detail = f"{type(exc).__name__}: {exc}"
            retryable = True
        retry_errors.append(detail)
        if not retryable or retry == len(RETRY_DELAYS):
            return {"year": year, "side": side, "url": url, "status": "failed",
                    "attempts": retry + 1, "errors": retry_errors}
        delay = RETRY_DELAYS[retry]
        time.sleep(delay)
    raise AssertionError("unreachable")


def describe(target: Path, url: str, packed: bytes, raw: bytes,
             status: str, attempts: int, retry_errors: list[str]) -> dict:
    records = [RECORD.unpack_from(raw, i) for i in range(0, len(raw), RECORD.size)]
    year = int(target.parent.name)
    dates = [date(year, 1, 1) + timedelta(seconds=r[0]) for r in records]
    by_month = Counter(d.strftime("%Y-%m") for d in dates)
    return {
        "status": status, "attempts": attempts, "retry_errors": retry_errors,
        "url": url, "file": str(target.relative_to(HERE)),
        "sha256": hashlib.sha256(packed).hexdigest(),
        "bytes_compressed": len(packed), "bytes_decompressed": len(raw),
        "record_count": len(records), "first_date_utc": min(dates).isoformat(),
        "last_date_utc": max(dates).isoformat(),
        "raw_close_min": min(r[2] for r in records),
        "raw_close_max": max(r[2] for r in records),
        "monthly_record_counts": dict(sorted(by_month.items())),
    }


def main() -> int:
    ARCHIVE.mkdir(parents=True, exist_ok=True)
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--start-year", type=int, default=2014)
    parser.add_argument("--end-year", type=int, default=2020)
    args = parser.parse_args()
    for year in range(args.start_year, args.end_year + 1):
        entry = {"year": year, "symbol": SYMBOL, "label": "preflight approximation: daily candles, not 16:00 New York bars", "sides": {}}
        for side in ("BID", "ASK"):
            entry["sides"][side] = get_file(year, side)
            print(json.dumps(entry["sides"][side]), flush=True)
        entry["coverage"] = "both_sides_present" if all(entry["sides"][s]["status"] in ("downloaded", "cached") for s in ("BID", "ASK")) else "incomplete"
        with (ARCHIVE / "coverage.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, sort_keys=True) + "\n")
        if entry["coverage"] != "both_sides_present":
            return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
