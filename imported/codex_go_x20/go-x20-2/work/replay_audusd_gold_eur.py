"""Check the gold input first, then conditionally reuse the AUD/USD replay."""
from datetime import date
from decimal import Decimal
import json
from pathlib import Path
from types import SimpleNamespace
from zipfile import BadZipFile, ZipFile

import numpy as np
import pandas as pd

from m21_quote_replay import LONDON, OUT, at, engine, quote_window, utc
from replay_audusd_london_open import MODES, fill, save, summarize
from replay_audusd_session_disagreement import outcome
from session_replay import digest, weekdays

NAME = "audusd-gold-eur"
ROOT = OUT.parent
SOURCE = ROOT / "work/gold-signal"
SPEC = OUT / f"{NAME}-spec.txt"
COMMAND = "python -B work/replay_audusd_gold_eur.py"
YEARS = (2023, 2024)


def gold_closes(year):
    path = SOURCE / f"XAUEUR_{year}.zip"
    page = SOURCE / f"xaueur_{year}.html"
    receipt = {"file": path.name, "bytes": path.stat().st_size if path.is_file() else 0}
    if page.is_file():
        receipt["download_form_sha256"] = digest(page)
    if path.is_file():
        receipt["archive_sha256"] = digest(path)
    try:
        with ZipFile(path) as archive:
            member, = (name for name in archive.namelist() if name.lower().endswith(".csv")
                       and f"XAUEUR_M1_{year}" in name.upper())
            with archive.open(member) as source:
                frame = pd.read_csv(source, sep=";", usecols=[0, 4], header=None,
                                    names=["stamp", "close"], dtype=str)
        timestamps = pd.to_datetime(frame["stamp"], format="%Y%m%d %H%M%S")
        if not len(frame) or not timestamps.dt.year.eq(year).all() or timestamps.duplicated().any():
            raise ValueError("minute bars outside requested year, missing or repeated")
        # Bars are labelled by the start of the minute, in fixed EST.
        ending_ms = timestamps.to_numpy(dtype="datetime64[ms]").astype(np.int64) + 18_060_000
        closes = dict(zip(map(int, ending_ms), map(Decimal, frame["close"])))
        receipt.update(rows=len(frame), member=member)
        return closes, receipt
    except (OSError, BadZipFile, ValueError) as exc:
        receipt["blocker"] = str(exc)
        return {}, receipt


def candidate(day, closes):
    first, entry, end = (at(day, h, LONDON) for h in (2, 8, 16))
    initial, latest = closes.get(first), closes.get(entry)
    row = {"date": day.isoformat(), "entry_clock_utc": utc(entry), "exit_clock_utc": utc(end),
           "gold_bar_ends_utc": [utc(first), utc(entry)], "coverage": "missing gold input"}
    if initial is None or latest is None or min(initial, latest) <= 0:
        return row, None
    change = (latest-initial)/initial
    side = (1 if change > 0 else -1) if abs(change) >= Decimal(".002") else 0
    row.update(gold_closes_eur=[str(initial), str(latest)], gold_change=str(change),
               coverage="audusd coverage pending")
    return row, side


def execution(quotes, row, side, day):
    entry, end = (at(day, h, LONDON) for h in (8, 16))
    window, status = quote_window(quotes, entry, end)
    if status != "covered":
        row["coverage"] = status
        return None
    row.update(coverage="usable", side=side)
    if not side:
        return None
    t, raw_bid, raw_ask = window
    bid, ask = raw_bid/1e6, raw_ask/1e6
    market = SimpleNamespace(t=t, bid=bid, ask=ask, mid=(bid+ask)/2)
    bounds = {mode: tuple(map(int, np.searchsorted(t, (entry+delay, end+delay))))
              for mode, (delay, _) in MODES.items()}
    return market, bounds


def main():
    quote_audit = OUT / "m21-execution-results.json"
    prior = json.loads(quote_audit.read_bytes())
    sources, groups, tapes = {}, {}, {}
    aud_receipts = []
    for year in YEARS:
        closes, sources[str(year)] = gold_closes(year)
        eligible = {day: candidate(day, closes) for day in weekdays(date(year, 1, 1), date(year, 12, 31))}
        groups[str(year)] = [row for row, _ in eligible.values()]
        for day, (row, _) in eligible.items():
            row["prior_audusd_quote_audit"] = prior["quote_coverage_by_date"].get(day.isoformat())
        for month in range(1, 13):
            needed = [(day, row, side) for day, (row, side) in eligible.items()
                      if day.month == month and side is not None]
            if not needed:
                continue
            q, meta = engine.load_month("AUDUSD", year, month)
            assert meta["sha256"] == prior["archives"][meta["archive"]]["sha256"]
            aud_receipts.append(meta)
            for day, row, side in needed:
                tape = execution(q, row, side, day)
                if tape is not None:
                    tapes[row["date"]] = tape
    periods = {}
    for label, rows in groups.items():
        summary = summarize(rows)
        summary.update(gold_input_days=sum("gold_closes_eur" in row for row in rows),
                       previously_audusd_covered_days=sum(row["prior_audusd_quote_audit"] == "covered" for row in rows),
                       usable_shortfall=max(0, 40-summary["usable_days"]),
                       matched_shortfall=max(0, 35-summary["matched_trade_days"]))
        periods[label] = summary
    passed = all(not (p["usable_shortfall"] or p["matched_shortfall"]) for p in periods.values())
    data = {"decision": "PREFLIGHT PASS" if passed else "BLOCKED",
            "returns_opened": False, "holdout_opened": False, "periods": periods,
            "gold_source": sources, "audusd_sources_loaded": aud_receipts,
            "quote_audit_sha256": digest(quote_audit), "spec_sha256": digest(SPEC),
            "reproduction": COMMAND, "ledger": [r for rows in groups.values() for r in rows]}
    save(f"{NAME}-preflight.json", data)
    print(data["decision"], json.dumps(periods), flush=True)
    if not passed:
        return
    for row in data["ledger"]:
        if row["date"] in tapes:
            fill(row, tapes[row["date"]])
    groups["pooled"] = data["ledger"]
    results = {y: {m: outcome([r for r in rows if "results" in r], m) for m in MODES}
               for y, rows in groups.items()}
    advance = (all(results[y]["base"]["strategy"]["net_usd"] > 0
                   and results[y]["stress"]["strategy"]["net_usd"] > 0
                   and results[y]["stress"]["uplift_usd"] > 0 for y in periods)
               and results["pooled"]["stress"]["strategy"]["tick_drawdown_usd"] <= 30)
    data.update(decision="PASS DEVELOPMENT" if advance else "REJECTED", returns_opened=True, results=results)
    save(f"{NAME}-results.json", data)


if __name__ == "__main__":
    main()
