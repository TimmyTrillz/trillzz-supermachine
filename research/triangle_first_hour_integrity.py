"""Fail-closed audit of the FIRST preregistered one-hour three-pair demo tick export.

Read-only. Validates original per-pair SHA256, schema, quotes and server-epoch
boundaries, then reports synchronized AS-OF snapshot coverage at 250ms. This
cannot establish network arrival times, real execution, or economic alpha.
"""
import argparse
from bisect import bisect_right
import csv
from decimal import Decimal as D, InvalidOperation
from hashlib import sha256
import json
from pathlib import Path

PAIRS = ("AUDUSD", "AUDJPY", "USDJPY")
PIP = {"AUDUSD": D(".0001"), "AUDJPY": D(".01"), "USDJPY": D(".01")}
HEADER = ["time_ms", "bid", "ask", "bid_update", "ask_update", "available"]
FIRST_START_MS = 1795564800000
FIRST_END_MS = 1795568400000
MAX_FILE_BYTES = 250_000_000
COVERAGE_BOUNDARY_MS = 60_000
FROZEN_ASOF_AGE_MS = 250


def hash_file(path):
    h = sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def inspect_source(symbol, path, expected_hash):
    if symbol not in PAIRS:
        raise ValueError("unsupported cross-rate symbol")
    path = Path(path)
    if not path.is_file() or path.stat().st_size > MAX_FILE_BYTES:
        raise ValueError(f"{symbol}: source missing or too large")
    if not path.name.endswith(f"_{symbol}.csv"):
        raise ValueError(f"{symbol}: exporter filename must end in _{symbol}.csv")
    actual_hash = hash_file(path)
    if actual_hash.lower() != expected_hash.lower():
        raise ValueError(f"{symbol}: SHA256 mismatch against original export")
    prior = None
    first = last = None
    rows = repeated_ms = price_update_flags = 0
    max_internal_gap = 0
    min_spread = max_spread = spread_sum = None
    minute_buckets = set()
    stamps = []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        rd = csv.DictReader(f, delimiter=";")
        if rd.fieldnames != HEADER:
            raise ValueError(f"{symbol}: unexpected 6-field export header")
        for line, record in enumerate(rd, 2):
            if None in record or any(v is None or not v.strip() for v in record.values()):
                raise ValueError(f"{symbol}: malformed CSV row {line}")
            try:
                if record["time_ms"] != str(int(record["time_ms"])):
                    raise ValueError()
                t = int(record["time_ms"])
                bid = D(record["bid"])
                ask = D(record["ask"])
                flags = [int(record[k]) for k in HEADER[3:]]
            except (InvalidOperation, ValueError, TypeError, KeyError):
                raise ValueError(f"{symbol}: malformed numeric field row {line}") from None
            if not FIRST_START_MS <= t < FIRST_END_MS:
                raise ValueError(f"{symbol}: row {line} outside frozen server-epoch hour")
            if prior is not None and t < prior:
                raise ValueError(f"{symbol}: backwards timestamp row {line}")
            if not (bid.is_finite() and ask.is_finite() and bid > 0 and ask > bid):
                raise ValueError(f"{symbol}: invalid or crossed Bid/Ask row {line}")
            if any(flag not in (0, 1) for flag in flags) or flags[2] != 1:
                raise ValueError(f"{symbol}: invalid flags/unavailable row {line}")
            spread = (ask - bid) / PIP[symbol]
            min_spread = spread if min_spread is None else min(min_spread, spread)
            max_spread = spread if max_spread is None else max(max_spread, spread)
            spread_sum = spread if spread_sum is None else spread_sum + spread
            minute_buckets.add((t - FIRST_START_MS) // 60_000)
            if first is None:
                first = t
            if prior is not None:
                if t == prior:
                    repeated_ms += 1
                max_internal_gap = max(max_internal_gap, t - prior)
            if flags[0] or flags[1]:
                price_update_flags += 1
            last = prior = t
            stamps.append(t)
            rows += 1
    if not rows:
        raise ValueError(f"{symbol}: source contains no original ticks")
    first_gap = first - FIRST_START_MS
    last_gap = FIRST_END_MS - 1 - last
    if first_gap >= COVERAGE_BOUNDARY_MS or last_gap >= COVERAGE_BOUNDARY_MS:
        raise ValueError(f"{symbol}: no source tick within first or last 60 seconds of hour")
    return {
        "symbol": symbol,
        "file_sha256": actual_hash,
        "ticks": rows,
        "first_server_epoch_ms": first,
        "last_server_epoch_ms": last,
        "first_boundary_gap_ms": first_gap,
        "last_boundary_gap_ms": last_gap,
        "largest_internal_tick_gap_ms": max_internal_gap,
        "source_minute_buckets_present": len(minute_buckets),
        "duplicate_server_milliseconds_preserved": repeated_ms,
        "rows_with_bid_or_ask_change_flag": price_update_flags,
        "minimum_spread_pips": str(min_spread),
        "average_spread_pips": str(spread_sum / rows),
        "maximum_spread_pips": str(max_spread),
        "_timestamps": stamps,
    }


def audit(sources):
    if set(sources) != set(PAIRS):
        raise ValueError("three original pair sources are required")
    reports = {
        pair: inspect_source(pair, sources[pair][0], sources[pair][1])
        for pair in PAIRS
    }
    stamps = [reports[p]["_timestamps"] for p in PAIRS]
    aligned = 0
    # Sparse as-of probe: 3,600 integer-second server-clock boundaries, not
    # a real-time execution or guaranteed causal intra-millisecond ordering.
    for instant in range(FIRST_START_MS, FIRST_END_MS, 1000):
        ages = []
        for series in stamps:
            index = bisect_right(series, instant) - 1
            if index < 0:
                break
            ages.append(instant - series[index])
        if len(ages) == 3 and all(age <= FROZEN_ASOF_AGE_MS for age in ages):
            aligned += 1
    for pair in PAIRS:
        del reports[pair]["_timestamps"]
    return {
        "status": "SOURCE_QUALITY_WINDOW_ONLY_NOT_ALPHA",
        "server_epoch_start_inclusive_ms": FIRST_START_MS,
        "server_epoch_end_exclusive_ms": FIRST_END_MS,
        "per_pair": reports,
        "asof_grid_size_seconds": 3600,
        "all_three_quotes_within_250ms_at_integer_second_count": aligned,
        "asof_grid_is_not_proof_of_intervenue_execution": True,
        "metaquotes_demo_same_server_provenance_requires_native_journal": True,
        "independent_server_clock_to_utc": "UNVERIFIED",
        "tick_arrival_wall_latency": "UNMEASURED",
        "entire_hour_original_tick_completeness": "NOT_PROVEN_BY_BOUNDARY_COVERAGE",
        "economic_opportunity_or_alpha": "NOT_TESTED",
        "funded_deployment": "NO_GO",
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for pair in PAIRS:
        ap.add_argument(f"--{pair.lower()}", type=Path, required=True)
        ap.add_argument(f"--{pair.lower()}-sha256", required=True)
    args = ap.parse_args()
    sources = {
        pair: (getattr(args, pair.lower()), getattr(args, pair.lower() + "_sha256"))
        for pair in PAIRS
    }
    print(json.dumps(audit(sources), sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
