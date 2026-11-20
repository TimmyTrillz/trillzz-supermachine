"""Fail-closed intake of *prospective* demo MT5 ticks, without broker access.

Input files are untrusted claims until independently tied to the demo terminal,
observed clock, broker account mode, and independent tick provenance.
"""
import argparse
import csv
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import json
from pathlib import Path

START_UTC = 1795132800  # 2026-11-20 00:00:00 UTC
SYMBOLS = {"AUDUSD": Decimal("0.0001"), "USDCHF": Decimal("0.0001"),
           "USDJPY": Decimal("0.01")}
TICK_FIELDS = ("source_tick_ms", "bid", "ask", "flags", "observed_utc_sec", "server_sec")
SPEC_FIELDS = ("symbol", "observed_utc_sec", "contract_size", "volume_min",
               "volume_step", "volume_max", "point", "tick_size", "tick_value",
               "swap_long", "swap_short", "base_currency", "profit_currency")
MAX_SOURCE_BYTES = 150_000_000


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def positive_number(row, key, *, zero_ok=False):
    try:
        val = Decimal(row[key])
    except (InvalidOperation, KeyError, TypeError):
        raise ValueError(f"invalid {key}") from None
    if not val.is_finite() or val < 0 or (not zero_ok and val == 0):
        raise ValueError(f"invalid {key}")
    return val


def integer(row, key, *, minimum=0):
    try:
        raw = row[key]
        if raw.strip() != str(int(raw)):
            raise ValueError
        val = int(raw)
    except (KeyError, TypeError, ValueError, AttributeError):
        raise ValueError(f"invalid integer {key}") from None
    if val < minimum:
        raise ValueError(f"invalid integer {key}")
    return val


def read_spec(source, expected_symbol):
    with Path(source).open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle, delimiter=";")
        if reader.fieldnames != list(SPEC_FIELDS):
            raise ValueError("wrong MT5 demo spec header")
        rows = list(reader)
    if len(rows) != 1 or rows[0]["symbol"] != expected_symbol:
        raise ValueError("spec must be one row for the requested symbol")
    row = rows[0]
    observed = integer(row, "observed_utc_sec", minimum=START_UTC)
    if observed < START_UTC:
        raise ValueError("spec predates prospective collection")
    terms = {key: str(positive_number(row, key, zero_ok=key in ("swap_long", "swap_short")))
             for key in ("contract_size", "volume_min", "volume_step", "volume_max",
                         "point", "tick_size", "tick_value")}
    # Swaps may genuinely be negative; they remain source-observed, not verified.
    for key in ("swap_long", "swap_short"):
        try:
            val = Decimal(row[key])
        except (InvalidOperation, KeyError, TypeError):
            raise ValueError(f"invalid {key}") from None
        if not val.is_finite():
            raise ValueError(f"invalid {key}")
        terms[key] = str(val)
    if Decimal(terms["volume_max"]) < Decimal(terms["volume_min"]):
        raise ValueError("volume grid inverted")
    if row["base_currency"] != expected_symbol[:3] or row["profit_currency"] != expected_symbol[3:]:
        raise ValueError("source currency mismatch")
    return {"symbol": expected_symbol, "observed_utc_sec": observed,
            "source_observed_terms_unverified": terms,
            "commission_per_lot": None, "authoritative_risk_reset": None,
            "server_timezone_offset": None, "session_calendar": None}


def build(tick_path, spec_path, output_dir, symbol, *, now_utc=None):
    """Stage untrusted source data in a NEW directory; never overwrite existing evidence."""
    if symbol not in SYMBOLS:
        raise ValueError("unsupported symbol")
    ticks, spec, destination = map(Path, (tick_path, spec_path, output_dir))
    if not ticks.is_file() or not spec.is_file() or max(ticks.stat().st_size, spec.stat().st_size) > MAX_SOURCE_BYTES:
        raise ValueError("missing or oversized input")
    terms = read_spec(spec, symbol)
    now_utc = now_utc or datetime.now(UTC)
    if now_utc.tzinfo is None or now_utc.utcoffset().total_seconds() != 0:
        raise ValueError("staging clock must be UTC")
    if int(now_utc.timestamp()) < START_UTC:
        raise ValueError("staging before collection start")
    if destination.exists():
        raise FileExistsError("destination already exists; never overwrite an evidence run")
    rows = []
    previous_tick = previous_observed = None
    invalid = 0
    for n, row in enumerate(csv_rows(ticks), start=1):
        tick_ms = integer(row, "source_tick_ms", minimum=1)
        observed = integer(row, "observed_utc_sec", minimum=START_UTC)
        server = integer(row, "server_sec", minimum=1)
        flags = integer(row, "flags")
        if observed > int(now_utc.timestamp()) + 60:
            raise ValueError(f"future observed clock at row {n}")
        if previous_tick is not None and tick_ms < previous_tick:
            raise ValueError(f"backward source tick clock at row {n}")
        if previous_observed is not None and observed < previous_observed:
            raise ValueError(f"backward observation clock at row {n}")
        previous_tick, previous_observed = tick_ms, observed
        bid = positive_number(row, "bid", zero_ok=True)
        ask = positive_number(row, "ask", zero_ok=True)
        valid = bid > 0 and ask > bid
        if not valid:
            invalid += 1
        item = dict(seq=n, source_tick_ms=tick_ms, observed_utc_sec=observed,
                    broker_server_sec=server, bid=str(bid), ask=str(ask),
                    raw_update_flags=flags,
                    spread_pips=str((ask - bid) / SYMBOLS[symbol]) if valid else None,
                    quality="VALID_QUOTE" if valid else "INVALID_QUOTE")
        rows.append(item)
    if not rows:
        raise ValueError("empty tick export")
    if terms["observed_utc_sec"] > rows[0]["observed_utc_sec"]:
        raise ValueError("spec captured after tick collection began")
    manifest = dict(schema_version=1, symbol=symbol,
                    collection_scope="CLAIMED_PROSPECTIVE_DEMO_UNVERIFIED",
                    tick_source_sha256=digest(ticks), spec_source_sha256=digest(spec),
                    staged_utc=now_utc.isoformat(),
                    total_callbacks=len(rows), valid_quotes=len(rows)-invalid,
                    invalid_quotes=invalid,
                    first_observed_utc_sec=rows[0]["observed_utc_sec"],
                    last_observed_utc_sec=rows[-1]["observed_utc_sec"],
                    first_source_tick_ms=rows[0]["source_tick_ms"],
                    last_source_tick_ms=rows[-1]["source_tick_ms"],
                    provider_clock_verified=False, broker_contract_verified=False,
                    underlying_tick_completeness_verified=False,
                    point_in_time_macro_vintage_verified=False,
                    stage_ready_for_alpha=False,
                    reason="Origin, server offset, vendor terms, latency and callback completeness require independent verification",
                    spec=terms)
    destination.mkdir(parents=True, exist_ok=False)
    try:
        (destination / "ticks.jsonl").write_text(
            "".join(json.dumps(item, sort_keys=True) + "\n" for item in rows), encoding="utf-8")
        (destination / "manifest.json").write_text(
            json.dumps(manifest, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    except Exception:
        (destination / "ticks.jsonl").unlink(missing_ok=True)
        (destination / "manifest.json").unlink(missing_ok=True)
        destination.rmdir()
        raise
    return manifest


def csv_rows(path):
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle, delimiter=";")
        if reader.fieldnames != list(TICK_FIELDS):
            raise ValueError("wrong MT5 demo tick header")
        for row in reader:
            if None in row or any(v is None or v == "" for v in row.values()):
                raise ValueError("missing or extra tick column")
            yield row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ticks", required=True, type=Path)
    parser.add_argument("--spec", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--symbol", choices=sorted(SYMBOLS), required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.ticks, args.spec, args.out, args.symbol), sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
