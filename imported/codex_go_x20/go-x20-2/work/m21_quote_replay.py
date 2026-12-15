from collections import defaultdict
from datetime import date
from hashlib import sha256
import json
import math
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
sys.path.insert(0, str(ROOT.parent / "go-x20" / "work"))
import daily_breakout as engine
from session_replay import at, utc

LONDON = ZoneInfo("Europe/London")
engine.MARKET = ROOT / "work/m21-ticks"
MODES = {"base": (250, 0.00002), "stress": (1000, 0.00005)}
UNITS, COMMISSION = 1000, 0.14
CALENDAR = OUT / "m21-point-in-time-calendar.json"


def quote_window(ticks, start, end):
    a = int(np.searchsorted(ticks.t, start))
    b = int(np.searchsorted(ticks.t, end + 5000, side="right"))
    if a == b:
        return None, "empty quote window"
    ts = ticks.t[a:b]
    for mode, (delay, _) in MODES.items():
        for label, target in (("entry", start), ("time exit", end)):
            i = int(np.searchsorted(ts, target + delay))
            if i == len(ts) or ts[i] - target > 5000:
                return None, f"{mode} lacks timely {label}"
    if np.any(np.diff(ts) > 900_000):
        return None, "quote gap over 15 minutes"
    return (ts.copy(), ticks.bid[a:b].copy(), ticks.ask[a:b].copy()), "covered"


def simulate(window, start, end, atr, mode):
    times, bid_scaled, ask_scaled = window
    delay, slip = MODES[mode]
    a, b = map(int, np.searchsorted(times, (start + delay, end + delay)))
    entry = bid_scaled[a] / 1_000_000 - slip
    level = 0.5 * atr
    notional, risk = UNITS * entry, UNITS * (level + slip) + COMMISSION
    if notional > 1000 or risk > 12.5:
        return {"status": "risk_skipped", "nominal_stop_risk": risk, "notional": notional}
    ask = ask_scaled[a:b + 1] / 1_000_000
    hits = np.flatnonzero((ask[:-1] >= entry + level) | (ask[:-1] <= entry - level))
    if len(hits):
        i = int(hits[0])
        if ask[i] >= entry + level:
            j = a + i
            target = int(np.searchsorted(times, times[j] + delay))
            if target == len(times) or times[target] - times[j] > 5000:
                return {"status": "censored_stop_fill", "stop_trigger_utc": utc(times[j])}
            if np.any(np.diff(times[j:target + 1]) > 900_000):
                return {"status": "censored_stop_gap", "stop_trigger_utc": utc(times[j])}
            price, reason = ask_scaled[target] / 1_000_000 + slip, "stop"
            close = target
        else:
            price, reason, close = entry - level, "target", a + i
    else:
        price, reason, close = ask[-1] + slip, "time", b
    net = UNITS * (entry - price) - COMMISSION
    marked = UNITS * (entry - ask_scaled[a:close + 1] / 1_000_000) - COMMISSION
    path = np.r_[0, marked, net]
    return {"status": "complete", "entry_time": utc(times[a]), "exit_time": utc(times[close]),
            "entry": float(entry), "exit": float(price), "reason": reason, "net_usd": float(net),
            "path_min_usd": float(path.min()), "path_max_usd": float(path.max()),
            "within_drawdown_usd": float(np.max(np.maximum.accumulate(path) - path)),
            "nominal_stop_risk": risk, "notional": notional}


def account(rows, mode):
    pnl = drawdown = high = 0.0
    completed = 0
    for row in rows:
        t = row[mode]
        if t["status"] != "complete":
            continue
        drawdown = max(drawdown, high - pnl - t["path_min_usd"], t["within_drawdown_usd"])
        high = max(high, pnl + t["path_max_usd"])
        pnl += t["net_usd"]
        completed += 1
    return {"completed": completed, "net_usd": pnl, "tick_drawdown_usd": drawdown}


def paired_stats(rows, controls):
    clusters = defaultdict(list)
    used = 0
    for row in rows:
        candidate = row["stress"]
        twins = [controls[d]["stress"] for d in row["controls"]]
        valid = [t["net_usd"] for t in twins if t["status"] == "complete"]
        if candidate["status"] == "complete" and valid:
            delta = candidate["net_usd"] - math.fsum(valid) / len(valid)
            clusters[row["source_observation_date"]].append(delta)
            used += 1
    values = np.array([math.fsum(deltas) / len(deltas) for deltas in clusters.values()])
    if not len(values):
        return {"clusters": 0, "matched_trades": 0, "mean_uplift_usd": None, "ci95": None}
    rng = np.random.default_rng(54261)
    draws = rng.choice(values, size=(10000, len(values)), replace=True).mean(axis=1)
    return {"clusters": len(values), "matched_trades": used, "mean_uplift_usd": float(values.mean()),
            "ci95": np.quantile(draws, [0.025, 0.975]).tolist()}


def main():
    macro = json.loads(CALENDAR.read_bytes())
    rows = macro["calendar_rows"]
    by_date = {r["date"]: r for r in rows}
    windows, archives, coverage = {}, {}, {}
    groups = defaultdict(list)
    for row in rows:
        d = date.fromisoformat(row["date"])
        groups[d.year, d.month].append(d)
    for (year, month), days in sorted(groups.items()):
        try:
            ticks, metadata = engine.load_month("AUDUSD", year, month)
            archives[metadata["archive"]] = metadata
        except FileNotFoundError:
            for d in days:
                coverage[d.isoformat()] = "tick archive missing"
            continue
        for d in days:
            key = d.isoformat()
            start, end = at(d, 8, LONDON), at(d, 16, LONDON)
            window, status = quote_window(ticks, start, end)
            coverage[key] = status
            if window is not None:
                windows[key] = (window, start, end)
        print(f"{year}-{month:02}", "covered", sum(coverage[d.isoformat()] == "covered" for d in days),
              "/", len(days), flush=True)
    candidates = [r for r in rows if r.get("signal")]
    controls = [r["date"] for r in rows if r.get("signal") is False and r["date"] in windows]
    matched = {}
    for row in candidates:
        key = row["date"]
        d = date.fromisoformat(key)
        choices = []
        for c in controls:
            x = date.fromisoformat(c)
            if x.year == d.year and (x.month - 1) // 3 == (d.month - 1) // 3 and x.weekday() == d.weekday():
                choices.append((abs((x - d).days), c))
        matched[key] = [c for _, c in sorted(choices)[:3]]
    missing = [{"date": r["date"], "reason": coverage[r["date"]]}
               for r in candidates if r["date"] not in windows]
    missing_control = [d for d, cs in matched.items() if not cs]
    sample = macro["calendar"]
    gates = {"full_vintage_calendar": all(r["status"] != "missing paired vintage" for r in rows),
             "all_signal_windows_covered": not missing,
             "all_signals_have_control": not missing_control,
             "screening_frequency": len(candidates) >= 40 and sample["all"]["distinct_shock_dates"] >= 20
             and all(sample[y]["signal_trade_dates"] >= 15 and sample[y]["distinct_shock_dates"] >= 8
                     for y in ("2023", "2024"))}
    report = {"stage": "quote coverage preflight", "decision": "BLOCKED", "gates": gates,
              "calendar_sha256": sha256(CALENDAR.read_bytes()).hexdigest(), "archives": archives,
              "quote_coverage_by_date": coverage, "matched_control_dates": matched,
              "signals_without_full_quote_window": missing, "signals_without_controls": missing_control,
              "return_replay_run": False, "holdout_opened": False,
              "reproduce": 'python -B "' + str(Path(__file__).resolve()) + '"'}
    path = OUT / "m21-execution-results.json"
    if all(gates.values()):
        trade_dates = set(matched) | {d for dates in matched.values() for d in dates}
        books = {d: {mode: simulate(*windows[d], by_date[d]["atr"], mode) for mode in MODES}
                 for d in sorted(trade_dates)}
        ledger = [{"date": r["date"], "source_observation_date": r["source_observation_date"],
                   "controls": matched[r["date"]], **books[r["date"]]} for r in candidates]
        cohort = {}
        for year in ("2023", "2024", "all"):
            subset = [t for t in ledger if year == "all" or t["date"].startswith(year)]
            cohort[year] = {mode: account(subset, mode) for mode in MODES}
            cohort[year]["paired_stress"] = paired_stats(subset, books)
        annual = [cohort[y] for y in ("2023", "2024")]
        aggregate = cohort["all"]
        drawdown = aggregate["stress"]["tick_drawdown_usd"]
        paired_lower = aggregate["paired_stress"]["ci95"]
        actual_gates = {
            "completed_sample": all(aggregate[m]["completed"] >= 40 and
                                    all(x[m]["completed"] >= 15 for x in annual) for m in MODES),
            "matched_shock_sample": aggregate["paired_stress"]["clusters"] >= 20 and
            all(c["paired_stress"]["clusters"] >= 8 for c in annual),
            "no_censor": all(not t[m]["status"].startswith("censored") for t in books.values() for m in MODES),
            "positive_annual_stress": all(x["stress"]["net_usd"] > 0 for x in annual),
            "positive_annual_paired_uplift": all((x["paired_stress"]["mean_uplift_usd"] or 0) > 0 for x in annual),
            "positive_pooled_paired_lower_bound": paired_lower is not None and paired_lower[0] > 0,
            "stressed_drawdown_at_most_30_usd": drawdown <= 30,
        }
        report.update(stage="development replay", decision="PASS RESEARCH SCREEN" if all(actual_gates.values()) else "FAIL",
                      return_replay_run=True, execution_gates=actual_gates, summary=cohort,
                      ledger=ledger, matched_books=books)
    path.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(report["decision"], gates, "missing quote windows", missing, flush=True)
    if report["return_replay_run"]:
        print(json.dumps(report["summary"], indent=2), flush=True)


if __name__ == "__main__":
    main()
