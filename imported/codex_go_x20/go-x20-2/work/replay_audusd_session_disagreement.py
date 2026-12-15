"""Coverage-first AUD/USD cross-session disagreement replay."""
from datetime import date
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from m21_quote_replay import LONDON, OUT, at, engine, quote_window, utc
from replay_audusd_london_open import MODES, fill, metrics, save, summarize
from session_replay import digest, weekdays

NAME = "audusd-session-disagreement"
SPEC = OUT / f"{NAME}-spec.txt"
COMMAND = "python -B work/replay_audusd_session_disagreement.py"


def preflight(quotes, day):
    clocks = np.array([at(day, hour, LONDON) for hour in (2, 8, 10, 16)])
    entry, end = map(int, clocks[2:])
    row = {"date": day.isoformat(), "entry_clock_utc": utc(entry), "exit_clock_utc": utc(end)}
    indices = np.searchsorted(quotes.t, clocks[:3]) - 1
    if indices.min() < 0 or (clocks[:3] - quotes.t[indices] > 30_000).any():
        return dict(row, coverage="stale or missing signal quote"), None
    window, status = quote_window(quotes, entry, end)
    if status != "covered":
        return dict(row, coverage=status), None
    mids = quotes.bid[indices] + quotes.ask[indices]
    earlier, later = np.sign(np.diff(mids))
    side = int(earlier) if earlier*later < 0 else 0
    row.update(coverage="usable", side=side, signal_midpoints=(mids/2e6).tolist(),
               signal_quote_times_utc=[utc(quotes.t[i]) for i in indices])
    if not side:
        return row, None
    t, bid_scaled, ask_scaled = window
    bid, ask = bid_scaled/1e6, ask_scaled/1e6
    tape = SimpleNamespace(t=t, bid=bid, ask=ask, mid=(bid+ask)/2)
    bounds = {m: tuple(map(int, np.searchsorted(t, (entry+delay, end+delay))))
              for m, (delay, _) in MODES.items()}
    return row, (tape, bounds)


def outcome(rows, mode):
    results = {method: metrics(rows, method, mode) for method in ("strategy", "baseline")}
    for method, result in results.items():
        legs = [row["results"][method][mode] for row in rows]
        result.update(midpoint_usd=sum(x["midquote_net"] for x in legs)/10,
                      bidask_before_fees_usd=sum(x["quote_net"] for x in legs)/10)
    results["uplift_usd"] = results["strategy"]["net_usd"] - results["baseline"]["net_usd"]
    results["cash_usd"] = 0
    return results


def main():
    audit = OUT / "m21-execution-results.json"
    expected = json.loads(audit.read_bytes())["archives"]
    rows, sources, tapes = [], [], {}
    for year in (2023, 2024):
        days = list(weekdays(date(year, 1, 1), date(year, 12, 31)))
        for month in range(1, 13):
            quotes, source = engine.load_month("AUDUSD", year, month)
            assert source["sha256"] == expected[source["archive"]]["sha256"]
            sources.append(source)
            for day in (d for d in days if d.month == month):
                row, tape = preflight(quotes, day)
                rows.append(row)
                if tape is not None:
                    tapes[row["date"]] = tape
            print(source["archive"], "checked", flush=True)
    groups = {y: [r for r in rows if r["date"].startswith(y)] for y in ("2023", "2024")}
    periods = {label: summarize(group) for label, group in groups.items()}
    for period in periods.values():
        period.update(usable_shortfall=max(0, 40-period["usable_days"]),
                      matched_shortfall=max(0, 35-period["matched_trade_days"]))
    passes = all(not (p["usable_shortfall"] or p["matched_shortfall"]) for p in periods.values())
    data = {"decision": "PREFLIGHT PASS" if passes else "BLOCKED", "preflight": periods,
            "returns_opened": False, "holdout_opened": False, "sources": sources, "ledger": rows,
            "reproduction": COMMAND, "spec_sha256": digest(SPEC),
            "script_sha256": digest(Path(__file__)), "source_audit_sha256": digest(audit)}
    save(f"{NAME}-preflight.json", data)
    print(data["decision"], json.dumps(periods), flush=True)
    if not passes:
        return
    for row in rows:
        if row["date"] in tapes:
            fill(row, tapes[row["date"]])
    groups["pooled"] = rows
    results = {k: {mode: outcome([r for r in group if "results" in r], mode) for mode in MODES}
               for k, group in groups.items()}
    gates = {
        "positive_base_in_both_years": all(results[y]["base"]["strategy"]["net_usd"] > 0 for y in periods),
        "positive_stress_in_both_years": all(results[y]["stress"]["strategy"]["net_usd"] > 0 for y in periods),
        "positive_stressed_uplift_in_both_years": all(results[y]["stress"]["uplift_usd"] > 0 for y in periods),
        "pooled_stressed_tick_drawdown_at_most_30_usd":
            results["pooled"]["stress"]["strategy"]["tick_drawdown_usd"] <= 30,
    }
    data.update(decision="PASS DEVELOPMENT" if all(gates.values()) else "REJECTED",
                returns_opened=True, gates=gates, results=results)
    save(f"{NAME}-results.json", data)
    print(data["decision"], json.dumps(results, indent=2), flush=True)


if __name__ == "__main__":
    main()
