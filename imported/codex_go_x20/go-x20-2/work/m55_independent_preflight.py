"""Apply the frozen M55 v1 preflight to the read-only MetaQuotes-Demo cache."""
from collections import Counter
from datetime import date
import json
import os
from pathlib import Path
import sys

import numpy as np

import m55_spread_reversal as frozen

sys.path.insert(0, str(frozen.ROOT / "work/pytkc-python"))
from pytkc import TKCFile
from pytkc.exceptions import TKCError

ORIGINAL = frozen.OUT / "m55-audusd-preflight.json"
SOURCE = Path(os.environ["APPDATA"]) / (
    "MetaQuotes/Terminal/D0E8209F77C8CF37AD8BF550E51FF075/"
    "bases/MetaQuotes-Demo/ticks/AUDUSD"
)
REPRODUCTION = "python -B work/m55_independent_preflight.py"


def verify_clock(days, local, reference):
    # Compare contemporaneous midpoint levels on a coarse, fixed UTC grid.
    # Do not use any M55 signal, future return, or fill to select a clock.
    grid = np.concatenate([
        frozen.at(day, 12, frozen.NEW_YORK) - 4 * 3_600_000
        + np.arange(0, 3 * 3_600_000, 180_000) for day in days
    ])
    ref, ref_ok = frozen.causal(reference, grid, 15_000)
    mid = reference.bid[ref] + reference.ask[ref]
    candidates = []
    for offset in range(-4, 5):
        ix, valid = frozen.causal(local, grid + offset * 3_600_000, 15_000)
        compared = valid & ref_ok
        err = abs((local.bid[ix] + local.ask[ix] - mid)[compared]) / 200
        candidates.append({"server_minus_utc_hours": offset, "observations": len(err),
                           "median_absolute_midpoint_error_pips": float(np.median(err)) if len(err) else None})
    ranked = sorted((r for r in candidates if r["observations"] >= 120),
                    key=lambda r: r["median_absolute_midpoint_error_pips"])
    winner = None
    if len(ranked) >= 2:
        best, second = ranked[:2]
        if (best["median_absolute_midpoint_error_pips"] <= 1
                and second["median_absolute_midpoint_error_pips"]
                >= best["median_absolute_midpoint_error_pips"] + 2):
            winner = best["server_minus_utc_hours"]
    return winner, candidates


def read_month(path, days, expected_reference):
    receipt = {"file": path.name, "location": str(path), "available": path.is_file()}
    if not receipt["available"]:
        return {}, receipt
    receipt.update(sha256=frozen.digest(path), bytes=path.stat().st_size)
    try:
        archive = TKCFile(path)
        if archive.symbol != "AUDUSD":
            raise ValueError(f"unexpected symbol {archive.symbol}")
        records = archive.ticks()
        stamp = np.fromiter((tick.timestamp_ms for tick in records), dtype=np.int64, count=len(records))
        bid = np.fromiter((tick.bid for tick in records), dtype=np.float64, count=len(records))
        ask = np.fromiter((tick.ask for tick in records), dtype=np.float64, count=len(records))
        del records, archive
        valid = np.isfinite(bid) & np.isfinite(ask) & (bid > 0) & (ask >= bid)
        if not valid.any() or (np.diff(stamp) < 0).any():
            raise ValueError("no valid quotes or timestamps are out of order")
        local = frozen.Quotes(stamp[valid], np.rint(bid[valid]*1e6).astype(np.int32),
                              np.rint(ask[valid]*1e6).astype(np.int32))
        receipt.update(decoded_rows=len(stamp), rejected_quotes=int((~valid).sum()),
                       first_native_timestamp_label=frozen.utc(local.t[0]),
                       last_native_timestamp_label=frozen.utc(local.t[-1]))
        reference, metadata = frozen.load_month("AUDUSD", 2026, days[0].month)
        if metadata["sha256"] != expected_reference:
            raise ValueError("clock reference differs from the original archive")
        offset, candidates = verify_clock(days, local, reference)
        receipt.update(clock_reference=metadata["archive"], clock_reference_sha256=metadata["sha256"],
                       clock_comparisons=candidates, server_minus_utc_hours=offset)
        if offset is None:
            raise ValueError("server clock not corroborated")
        local.t -= offset * 3_600_000
    except (OSError, TKCError, ValueError) as exc:
        receipt["blocker"] = str(exc)
        return {}, receipt
    if frozen.digest(path) != receipt["sha256"]:
        receipt["blocker"] = "native cache changed during read"
        return {}, receipt
    ticks = {}
    for day in days:
        opening = frozen.at(day, 8, frozen.NEW_YORK)
        a, b = np.searchsorted(local.t, [opening-360_000, opening+12_810_000])
        if a < b:
            ticks[day] = frozen.Quotes(local.t[a:b].copy(), local.bid[a:b].copy(), local.ask[a:b].copy())
    receipt["weekdays_with_native_ticks_in_requested_window"] = len(ticks)
    return ticks, receipt


def main():
    original = json.loads(ORIGINAL.read_bytes())
    hashes = original["hashes"]
    for path in (frozen.SPEC, Path(frozen.__file__), *(
            frozen.ENGINE / name for name in ("daily_breakout.py", "followup_replay.py", "session_replay.py"))):
        if frozen.digest(path) != hashes[path.name]:
            raise ValueError(f"frozen input changed: {path.name}")
    days = list(frozen.weekdays(date(2026, 5, 1), date(2026, 10, 31)))
    quotes, receipts = {}, []
    source_by_month = {int(Path(s["archive"]).stem[-2:]): s["sha256"] for s in original["sources"]}
    for month in range(5, 11):
        ticks, receipt = read_month(SOURCE / f"2026{month:02}.tkc",
                                    [day for day in days if day.month == month],
                                    source_by_month[month])
        quotes.update(ticks)
        receipts.append(receipt)
        print(receipt["file"], receipt.get("blocker", "clock verified"), len(ticks), flush=True)
    ledger = frozen.preflight(days, quotes)
    periods = {}
    for period in frozen.STARTS:
        rows = [row for row in ledger if row["period"] == period]
        counts = Counter(row["status"] for row in rows)
        covered = sum(row["coverage_pass"] for row in rows)
        matched = counts["matched"]
        periods[period] = {
            "weekdays": len(rows), "covered_days": covered, "minimum_covered_days": 45,
            "covered_days_shortfall": max(0, 45-covered),
            "signal_days_on_covered_sessions": sum(row["coverage_pass"] and row["signal"] is not None
                                                   for row in rows),
            "executable_signal_days": sum("bounds" in row for row in rows),
            "matched_days": matched, "minimum_matched_days": 20,
            "matched_days_shortfall": max(0, 20-matched),
            "weekdays_without_validated_quote_input": sum(date.fromisoformat(row["date"]) not in quotes
                                                          for row in rows),
            "statuses": dict(counts),
        }
    passes = all(not (p["covered_days_shortfall"] or p["matched_days_shortfall"]) for p in periods.values())
    data = {"mechanism": "SON-SCR-M12 / M55 v1", "m23_status": "BLOCKED", "holdout_opened": False,
            "decision": "PREFLIGHT PASS" if passes else "SHELVED",
            "returns_opened": False, "source": "MetaQuotes-Demo AUDUSD local read-only TKC cache",
            "hashes": hashes, "adapter_sha256": frozen.digest(Path(__file__)),
            "sources": receipts, "reproduction": REPRODUCTION, "preflight": periods, "daily_ledger": ledger}
    frozen.save("mt5-preflight", data)
    print(data["decision"], json.dumps(periods), flush=True)
    if not passes:
        return
    matched = frozen.play(ledger, quotes)
    groups = {period: [row for row in matched if row["period"] == period] for period in frozen.STARTS}
    groups["pooled"] = matched
    results = {period: {model: frozen.outcome(rows, model) for model in frozen.MODELS}
               for period, rows in groups.items()}
    passes = (all(results[p]["base"]["net_usd"] > 0 and results[p]["stress"]["net_usd"] > 0
                  and results[p]["stress"]["paired_uplift_usd"] > 0 for p in frozen.STARTS)
              and results["pooled"]["stress"]["tick_drawdown_usd"] <= 30)
    data.update(returns_opened=True, results=results, decision="PASS" if passes else "SHELVED")
    frozen.save("mt5-results", data)
    print(data["decision"], json.dumps(results), flush=True)


if __name__ == "__main__":
    main()
