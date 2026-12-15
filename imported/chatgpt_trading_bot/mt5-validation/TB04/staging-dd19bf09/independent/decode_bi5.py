"""Decode an archived Dukascopy daily quote file, with a verifiable input hash."""

import argparse
from datetime import date, datetime, time, timezone
import hashlib
import json
import lzma
import math
from pathlib import Path
import struct


RECORD = struct.Struct(">IIIff")
HOUR_MS = 3_600_000


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--date", required=True, type=date.fromisoformat)
    parser.add_argument("--symbol", required=True)
    parser.add_argument("--scale", required=True, type=int)
    parser.add_argument("--hour", type=int, choices=range(24), required=True)
    parser.add_argument("--source", required=True)
    parser.add_argument("--sha256", required=True)
    args = parser.parse_args()

    if args.scale < 1:
        parser.error("price scale must be positive")
    packed = args.input.read_bytes()
    digest = hashlib.sha256(packed).hexdigest()
    if digest != args.sha256.lower():
        raise ValueError("Source hash mismatch")
    raw = lzma.decompress(packed)
    if not raw or len(raw) % RECORD.size:
        raise ValueError("Truncated or empty input")
    day_start = int(datetime.combine(args.date, time(), timezone.utc).timestamp()) * 1000
    ticks = []
    previous = -1
    for millisecond, ask, bid, ask_size, bid_size in RECORD.iter_unpack(raw):
        if (
            millisecond < previous
            or millisecond >= 24 * HOUR_MS
            or not 0 < bid <= ask
            or not all(math.isfinite(size) and size >= 0 for size in (ask_size, bid_size))
        ):
            raise ValueError("Invalid archived bid/ask record")
        previous = millisecond
        if millisecond // HOUR_MS == args.hour:
            ticks.append([day_start + millisecond, bid, ask])
    if not ticks:
        raise ValueError("Requested hour has no quotes")
    result = {
        "schema": "observed-bid-ask-v1",
        "source": args.source,
        "sourceSha256": digest,
        "day": str(args.date),
        "hourUtc": args.hour,
        "symbol": args.symbol,
        "priceScale": args.scale,
        "archiveRecords": len(raw) // RECORD.size,
        "ticks": ticks,
    }
    with args.output.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(result, handle, separators=(",", ":"))
        handle.write("\n")
    print(json.dumps({"records": len(ticks), "first": ticks[0], "last": ticks[-1], "sourceSha256": digest}))


if __name__ == "__main__":
    main()
