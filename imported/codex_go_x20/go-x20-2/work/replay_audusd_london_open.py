"""Coverage-first replay of one AUD/USD London-open rule."""
from collections import Counter
from datetime import date
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from m21_quote_replay import LONDON, OUT, engine, at, utc
from followup_replay import settle
from session_replay import digest, weekdays

SPEC = OUT / "audusd-london-open-fade-spec.txt"
MODES = {"base": (250, .2), "stress": (1000, .5)}
COMMAND = "python -B work/replay_audusd_london_open.py"


def coverage(ticks, day):
    entry, exit_ = at(day, 8, LONDON), at(day, 9, LONDON)
    clocks = np.array([entry-300_000, entry])
    anchors = np.searchsorted(ticks.t, clocks) - 1
    row = {"date": day.isoformat(), "entry_clock_utc": utc(entry), "exit_clock_utc": utc(exit_)}
    if min(anchors) < 0 or (clocks - ticks.t[anchors] > 5000).any():
        return dict(row, coverage="stale or missing signal quote"), None
    fills = {}
    for mode, (delay, _) in MODES.items():
        a, b = map(int, np.searchsorted(ticks.t, (entry+delay, exit_+delay)))
        if a == len(ticks.t) or ticks.t[a] > entry+5000:
            return dict(row, coverage=f"{mode} lacks timely entry"), None
        if b == len(ticks.t) or ticks.t[b] > exit_+5000:
            return dict(row, coverage=f"{mode} lacks timely exit"), None
        fills[mode] = (a, b)
    first = int(anchors[0])
    last = max(b for _, b in fills.values())
    gap = int(np.diff(ticks.t[first:last+1]).max())
    if gap > 120_000:
        return dict(row, coverage="quote gap over 120 seconds", max_gap_ms=gap), None
    midpoint2 = ticks.bid[anchors] + ticks.ask[anchors]
    side = int(np.sign(midpoint2[0] - midpoint2[1]))
    row.update(coverage="usable", side=side, max_gap_ms=gap,
               signal_quotes_utc=[utc(ticks.t[i]) for i in anchors],
               signal_midpoints=(midpoint2/2e6).tolist())
    if not side:
        return row, None
    part = slice(first, last+1)
    bid, ask = ticks.bid[part]/1e6, ticks.ask[part]/1e6
    market = SimpleNamespace(t=ticks.t[part].copy(), bid=bid, ask=ask, mid=(bid+ask)/2)
    return row, (market, {m: (a-first, b-first) for m, (a, b) in fills.items()})


def fill(row, tape):
    market, bounds = tape
    row["results"] = {
        key: {mode: settle(market, side, *bounds[mode], 1.4, slip)
              for mode, (_, slip) in MODES.items()}
        for key, side in (("strategy", row["side"]), ("baseline", 1))
    }


def metrics(rows, key, mode):
    equity = high = drawdown = 0.0
    for day in rows:
        result = day["results"][key][mode]
        drawdown = max(drawdown, high-equity-result["equity_min"], result["within_drawdown"])
        high = max(high, equity+result["equity_max"])
        equity += result["net"]
    return {"trades": len(rows), "net_usd": equity/10, "tick_drawdown_usd": drawdown/10}


def summarize(rows):
    return {"weekdays": len(rows), "usable_days": sum(r["coverage"] == "usable" for r in rows),
            "matched_trade_days": sum(bool(r.get("side")) for r in rows),
            "long_days": sum(r.get("side") == 1 for r in rows),
            "short_days": sum(r.get("side") == -1 for r in rows),
            "coverage_counts": dict(Counter(r["coverage"] for r in rows))}


def save(filename, data):
    (OUT / filename).write_text(json.dumps(data, indent=2, allow_nan=False)+"\n", encoding="utf-8")


def main():
    source_audit = OUT / "m21-execution-results.json"
    expected = json.loads(source_audit.read_bytes())["archives"]
    rows, receipts, tapes = [], [], {}
    for year in (2023, 2024):
        days = list(weekdays(date(year, 1, 1), date(year, 12, 31)))
        for month in range(1, 13):
            quotes, receipt = engine.load_month("AUDUSD", year, month)
            assert receipt["sha256"] == expected[receipt["archive"]]["sha256"]
            receipts.append(receipt)
            for day in (d for d in days if d.month == month):
                row, tape = coverage(quotes, day)
                rows.append(row)
                if tape is not None:
                    tapes[row["date"]] = tape
            print(receipt["archive"], "verified", flush=True)
    groups = {y: [r for r in rows if r["date"].startswith(y)] for y in ("2023", "2024")}
    periods = {label: summarize(group) for label, group in groups.items()}
    passes = all(p["usable_days"] >= 40 and p["matched_trade_days"] >= 35 for p in periods.values())
    report = {"decision": "PREFLIGHT PASS" if passes else "BLOCKED", "returns_opened": False,
              "holdout_opened": False, "preflight": periods, "ledger": rows, "archives": receipts,
              "spec_sha256": digest(SPEC), "script_sha256": digest(Path(__file__)),
              "source_audit_sha256": digest(source_audit), "reproduction": COMMAND}
    save("audusd-london-open-fade-preflight.json", report)
    print(report["decision"], periods, flush=True)
    if not passes:
        return
    for row in rows:
        if row["date"] in tapes:
            fill(row, tapes[row["date"]])
    groups["pooled"] = rows
    results = {}
    for label, group in groups.items():
        traded = [r for r in group if r.get("results")]
        results[label] = {}
        for mode in MODES:
            result = {method: metrics(traded, method, mode) for method in ("strategy", "baseline")}
            result["uplift_usd"] = result["strategy"]["net_usd"] - result["baseline"]["net_usd"]
            results[label][mode] = result
    advance = all(results[y]["base"]["strategy"]["net_usd"] > 0
                  and results[y]["stress"]["strategy"]["net_usd"] > 0
                  and results[y]["stress"]["uplift_usd"] > 0 for y in ("2023", "2024"))
    advance = advance and results["pooled"]["stress"]["strategy"]["tick_drawdown_usd"] <= 30
    report.update(decision="PASS DEVELOPMENT" if advance else "REJECTED", returns_opened=True, results=results)
    save("audusd-london-open-fade-results.json", report)
    print(report["decision"], json.dumps(results, indent=2), flush=True)


if __name__ == "__main__":
    main()
