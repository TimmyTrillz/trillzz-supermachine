"""Coverage-first replay using prior-announced Treasury bill auctions."""
from collections import Counter, defaultdict
from datetime import date
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from m21_quote_replay import LONDON, OUT, at, engine, quote_window, utc
from m31_funding_preflight import ARENA
from replay_audusd_london_open import MODES, save
from replay_audusd_session_disagreement import outcome
from followup_replay import settle
from session_replay import digest

NAME = "audusd-tbill-calendar"
SPEC = OUT / f"{NAME}-spec.txt"
COMMAND = "python -B work/replay_audusd_tbill_calendar.py"
YEARS = ("2023", "2024")


def auction_calendar(path, manifest_path):
    manifest = json.loads(manifest_path.read_bytes())
    source = json.loads(path.read_bytes())["data"]
    if len(source) != manifest["rows"] or digest(path) != manifest["sha256"]:
        raise ValueError("local Treasury export differs from its receipt")
    bills = defaultdict(set)
    for bond in source:
        if bond["security_type"] != "Bill":
            continue
        auction, announced = (date.fromisoformat(bond[key]) for key in ("auction_date", "announcemt_date"))
        if announced < auction and str(auction.year) in YEARS:
            bills[auction.isoformat()].add((announced.isoformat(), bond["security_term"]))
    return bills, manifest


def preflight(ticks, day, row):
    segments = {"strategy": (12, 16), "baseline": (8, 12)}
    tapes = {}
    for name, hours in segments.items():
        start, end = (at(day, hour, LONDON) for hour in hours)
        window, status = quote_window(ticks, start, end)
        row["execution"][name] = {"coverage": status, "entry_utc": utc(start), "exit_utc": utc(end)}
        if status == "covered":
            t, raw_bid, raw_ask = window
            bid, ask = raw_bid/1e6, raw_ask/1e6
            tape = SimpleNamespace(t=t, bid=bid, ask=ask, mid=(bid+ask)/2)
            bounds = {mode: tuple(map(int, np.searchsorted(t, (start+delay, end+delay))))
                      for mode, (delay, _) in MODES.items()}
            tapes[name] = (tape, bounds)
    if len(tapes) == 2:
        row["status"] = "matched"
        return tapes
    row["status"] = "execution coverage failed"
    return None


def main():
    audit_path = OUT / "m21-execution-results.json"
    audit = json.loads(audit_path.read_bytes())
    source = ARENA / "data/auctions_raw.json"
    bills, receipt = auction_calendar(source, source.with_name("auctions_manifest.json"))
    rows, months, tapes = [], defaultdict(list), {}
    for day, prior_status in sorted(audit["quote_coverage_by_date"].items()):
        if prior_status != "covered":
            continue
        candidate = len(bills.get(day, set())) >= 2
        row = {"date": day, "known_auctions": sorted([list(item) for item in bills.get(day, set())]),
               "auctions_count": len(bills.get(day, set())), "execution": {},
               "status": "pending" if candidate else "below threshold"}
        rows.append(row)
        if candidate:
            months[(int(day[:4]), int(day[5:7]))].append(row)
    quote_sources = []
    for (year, month), group in months.items():
        ticks, meta = engine.load_month("AUDUSD", year, month)
        if meta["sha256"] != audit["archives"][meta["archive"]]["sha256"]:
            raise ValueError("AUD/USD archive differs from verified audit")
        quote_sources.append(meta)
        for row in group:
            tape = preflight(ticks, date.fromisoformat(row["date"]), row)
            if tape is not None:
                tapes[row["date"]] = tape
        print(meta["archive"], "checked", flush=True)
    groups = {y: [r for r in rows if r["date"].startswith(y)] for y in YEARS}
    periods = {}
    for y, group in groups.items():
        counts = Counter(r["status"] for r in group)
        periods[y] = {"prior_verified_windows": len(group), "announced_bill_cluster_days":
                      counts["matched"]+counts["execution coverage failed"],
                      "matched_days": counts["matched"], "minimum": 35,
                      "shortfall": max(0, 35-counts["matched"]), "statuses": dict(counts)}
    passed = all(not p["shortfall"] for p in periods.values())
    data = {"decision": "PREFLIGHT PASS" if passed else "BLOCKED", "returns_opened": False,
            "holdout_opened": False, "preflight": periods, "treasury_input": receipt,
            "source_audit_sha256": digest(audit_path), "spec_sha256": digest(SPEC),
            "script_sha256": digest(Path(__file__)), "quote_sources": quote_sources,
            "ledger": rows, "reproduce": COMMAND}
    save(f"{NAME}-preflight.json", data)
    print(data["decision"], periods, flush=True)
    if not passed:
        return
    for row in rows:
        if row["status"] == "matched":
            row["results"] = {
                method: {mode: settle(tape, -1, *bounds[mode], 1.4, slip)
                         for mode, (_, slip) in MODES.items()}
                for method, (tape, bounds) in tapes[row["date"]].items()
            }
    groups["pooled"] = rows
    results = {y: {mode: outcome([row for row in group if "results" in row], mode) for mode in MODES}
               for y, group in groups.items()}
    for models in results.values():
        for book in models.values():
            for method in ("strategy", "baseline"):
                record = book[method]
                record["bidask_expectancy_pips"] = 10*record["bidask_before_fees_usd"]/record["trades"]
    gates = {
        "positive_base_both_years": all(results[y]["base"]["strategy"]["net_usd"] > 0 for y in YEARS),
        "positive_stress_both_years": all(results[y]["stress"]["strategy"]["net_usd"] > 0 for y in YEARS),
        "positive_stressed_uplift_both_years": all(results[y]["stress"]["uplift_usd"] > 0 for y in YEARS),
        "pooled_stressed_drawdown_at_most_30_usd":
            results["pooled"]["stress"]["strategy"]["tick_drawdown_usd"] <= 30,
    }
    data.update(decision="PASS DEVELOPMENT" if all(gates.values()) else "REJECTED",
                returns_opened=True, gates=gates, results=results)
    save(f"{NAME}-results.json", data)
    print(data["decision"], json.dumps(results), flush=True)


if __name__ == "__main__":
    main()
