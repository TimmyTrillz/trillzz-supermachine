"""Read and score the frozen London closing fix event, with a hard preflight gate."""

import argparse
from collections import Counter
from datetime import date, datetime, time
import importlib.util
import json
from pathlib import Path
from statistics import mean


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ART = HERE / "artifacts"
CASH = ROOT / "cash-open-study"
CALENDAR = CASH / "artifacts/calendar-opportunities.csv"
NEWS = ROOT / "artifacts/stellar-news.csv"
INPUTS = (
    HERE / "PROTOCOL.md", HERE / "run.py", CALENDAR, NEWS,
    CASH / "collect.py", CASH / "summarize.py",
    ROOT / "v4/replay_ticks.py", ROOT / "event-study/analyze.py",
)
SLOTS = {"open": (15, 47), "control": (14, 7)}
YEARS = (2023, 2024, 2025, 2026)


def load_archived(name):
    spec = importlib.util.spec_from_file_location("cash_" + name, CASH / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.ART = ART
    return module


collect = load_archived("collect")
from replay_ticks import LONDON, NEW_YORK, read_events  # loaded by the archived collector


def slot_clocks(day, slot):
    hour, minute = SLOTS[slot]
    local = datetime.combine(day, time(hour, minute, 30), LONDON)
    utc_ms = int(local.timestamp()) * 1000
    broker = utc_ms + (3 if local.astimezone(NEW_YORK).dst() else 2) * 3_600_000
    return utc_ms, broker


def read_slot(day, slot, coverage):
    utc_ms, broker = slot_clocks(day, slot)
    decision = broker + 900_000
    shared = {
        "date": str(day), "quarter": f"{day.year}-Q{(day.month-1)//3+1}",
        "weekday": day.weekday(), "slot": slot,
    }
    first, last, events = coverage
    left, right = utc_ms - 900_000, utc_ms + 3_635_000
    search = collect.np.searchsorted
    status = "eligible"
    if left < first or right > last:
        status = "calendar_uncovered"
    elif search(events, left) < search(events, right, side="right"):
        status = "high_impact_news"
    else:
        times, bid, ask = collect.tape(broker - 10_000, decision + 29_999)
        a, b = search(times, [broker, decision]) - 1
        if a < 0 or b < 0 or times[a] < broker - 10_000 or times[b] < decision - 10_000:
            status = "formation_quote_missing"
        else:
            move = int(bid[b] + ask[b] - bid[a] - ask[a])
            shared.update(move_points2=move, direction=-1 if move > 0 else 1 if move < 0 else 0)
            if abs(move) < 60:
                status = "below_three_pips"
    for scenario, cap in collect.LIMITS.items():
        row = {**shared, "scenario": scenario, "status": status}
        if status == "eligible":
            start = search(times, decision)
            passing = collect.np.flatnonzero(ask[start:] - bid[start:] <= cap)
            if passing.size:
                i = start + passing[0]
                row.update(entry_ms=int(times[i]), entry_bid=int(bid[i]), entry_ask=int(ask[i]))
            else:
                row["status"] = "entry_quote_missing"
        yield row


def counts_by_year(rows):
    counts = Counter(row["date"][:4] for row in rows)
    return {str(year): counts[str(year)] for year in YEARS}


def preflight():
    dates = [date.fromisoformat(row["date"]) for row in collect.read_csv(CALENDAR)]
    if len(dates) != 961 or dates != sorted(set(dates)) or not (
        collect.START <= str(dates[0]) <= str(dates[-1]) < collect.END
    ):
        raise RuntimeError("Unexpected development calendar")
    coverage = read_events(NEWS)
    rows = [row for day in dates for slot in SLOTS for row in read_slot(day, slot, coverage)]
    eligible = [row for row in rows if row["status"] == "eligible"]
    pairs = [p for scenario in collect.LIMITS for p in collect.pair_preflight(eligible, scenario)]
    pre, matches = ART / "preflight.csv", ART / "frozen-matches.csv"
    collect.save_csv(pre, collect.PRE_FIELDS, rows)
    collect.save_csv(matches, collect.PAIR_FIELDS, pairs)
    manifest = {"hashes": {p.name: collect.checksum(p) for p in (pre, matches)},
                "calendar_dates": len(dates), "scenarios": {}}
    years = (date.fromisoformat(collect.END) - date.fromisoformat(collect.START)).days / 365.2425
    for scenario in collect.LIMITS:
        sample = [r for r in eligible if r["scenario"] == scenario]
        events = [r for r in sample if r["slot"] == "open"]
        matched = sum(p["scenario"] == scenario for p in pairs)
        manifest["scenarios"][scenario] = {
            "event_entries": len(events), "control_entries": len(sample) - len(events),
            "pairs": matched, "match_rate": matched / len(events) if events else 0,
            "annualized_event_entries": len(events) / years, "events_by_year": counts_by_year(events),
            "event_status_counts": dict(Counter(r["status"] for r in rows
                                        if r["scenario"] == scenario and r["slot"] == "open")),
        }
    (ART / "preflight-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest, indent=2))


def verify_preflight():
    manifest = json.loads((ART / "preflight-manifest.json").read_text())
    for name in ("preflight.csv", "frozen-matches.csv"):
        if collect.checksum(ART / name) != manifest["hashes"][name]:
            raise RuntimeError(f"Preflight hash mismatch on {name}")
    rows = collect.read_csv(ART / "preflight.csv")
    pairs = collect.read_csv(ART / "frozen-matches.csv")
    latest = date.fromisoformat(collect.END)
    for row in rows:
        day = date.fromisoformat(row["date"])
        if not date.fromisoformat(collect.START) <= day < latest:
            raise RuntimeError("Sealed calendar date in preflight")
        if row["status"] == "eligible":
            _, broker = slot_clocks(day, row["slot"])
            decision = broker + 900_000
            if not decision <= int(row["entry_ms"]) < decision + 30_000:
                raise RuntimeError("Entry outside the frozen clock")
    stress = [r for r in rows if r["slot"] == "open" and r["scenario"] == "stress" and r["status"] == "eligible"]
    if min(counts_by_year(stress).values()) < 50:
        raise RuntimeError("Frequency gate failed before forward quote access")
    for scenario in collect.LIMITS:
        n = sum(r["scenario"] == scenario and r["slot"] == "open" and r["status"] == "eligible" for r in rows)
        if not n or sum(p["scenario"] == scenario for p in pairs) / n < .60:
            raise RuntimeError(f"Match gate failed before forward quote access for {scenario}")


def summarize():
    summary = load_archived("summarize")
    summary.main()
    out = ART / "summary.json"
    report = json.loads(out.read_text())
    rows = summary.read("outcomes.csv")
    for scenario, metrics in report["scenarios"].items():
        events = [r for r in rows if r["slot"] == "open" and r["status"] == "eligible"
                  and r["scenario"] == scenario]
        metrics["by_direction"] = {
            label: summary.describe([r for r in events if int(r["direction"]) == sign])
            for label, sign in (("long", 1), ("short", -1))
        }
        net = sorted(float(r["net_pips"]) for r in events)
        metrics["net_without_top_five"] = mean(net[:-5]) if len(net) > 5 else None
    stress = report["scenarios"]["stress"]
    report["gates"]["at_least_50_stressed_outcomes_each_year"] = all(
        y["all_events"]["n"] >= 50 for y in stress["by_year"].values()
    )
    report["advance_to_ea_design"] = all(report["gates"].values())
    out.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"gates": report["gates"], "advance_to_ea_design": report["advance_to_ea_design"]}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("preflight", "outcomes", "summarize"))
    parser.add_argument("--terminal", default="C:/Program Files/MetaTrader 5/terminal64.exe")
    args = parser.parse_args()
    pins = (HERE / "frozen-inputs.sha256").read_text().splitlines()
    current = [f"{collect.checksum(p)}  {p.relative_to(ROOT).as_posix()}" for p in INPUTS]
    if pins != current:
        raise RuntimeError("Frozen inputs or code changed")
    if args.stage != "preflight":
        verify_preflight()
    if args.stage == "summarize":
        summarize()
        return
    ART.mkdir(exist_ok=True)
    if not collect.mt5.initialize(args.terminal, timeout=30000):
        raise RuntimeError(collect.mt5.last_error())
    try:
        account = collect.mt5.account_info()
        symbol = collect.mt5.symbol_info("EURUSD")
        if not account or account.server != "MetaQuotes-Demo":
            raise RuntimeError("Expected MetaQuotes-Demo history")
        if symbol is None or symbol.digits != 5 or symbol.trade_contract_size != 100000:
            raise RuntimeError("Unexpected EUR/USD contract")
        (preflight if args.stage == "preflight" else collect.outcomes)()
    finally:
        collect.mt5.shutdown()


if __name__ == "__main__":
    main()
