from datetime import date, datetime, time, timedelta
import json
import sys
from zoneinfo import ZoneInfo

import numpy as np

from session_replay import OUTPUT, NEW_YORK, PIP, block_ci, digest, read_market, utc, weekdays

LONDON = ZoneInfo("Europe/London")
MODELS = {
    "spread_only": (0, 0.0, 0.0),
    "spread_fee": (0, 0.7, 0.0),
    "prior_cost_model": (0, 0.7, 0.2),
    "main_250ms": (250, 0.7, 0.2),
    "stress_1000ms": (1000, 0.7, 0.5),
    "severe_1000ms": (1000, 0.7, 1.0),
}
MAIN, STRESS = "main_250ms", "stress_1000ms"
CASES = {
    "confirm": (2026, range(2, 5), date(2026, 2, 1), date(2026, 4, 1), date(2026, 4, 30)),
    "fix": (2025, range(7, 13), date(2025, 7, 1), date(2025, 10, 1), date(2025, 12, 31)),
}


def millis(day, hour, minute, zone):
    return int(datetime.combine(day, time(hour, minute), zone).timestamp() * 1000)


def recent_mid(market, stamp):
    index = int(np.searchsorted(market.t, stamp, side="right")) - 1
    if index < 0 or stamp - market.t[index] > 5000:
        raise ValueError("missing pre-fix signal quote")
    return market.mid[index]


def entry_exit_indices(market, enter, out, delay):
    a, b = market.index(enter + delay), market.index(out + delay)
    if a == len(market.t) or market.t[a] - enter > 5000:
        raise ValueError("entry quote unavailable within five seconds")
    if b == len(market.t) or market.t[b] - out > 5000 or a >= b:
        raise ValueError("exit quote unavailable within five seconds")
    if market.has_gap(a, b):
        raise ValueError("holding-window quote gap greater than 15 minutes")
    return a, b


def settle(market, side, a, b, fee, residual):
    entries = market.ask if side == 1 else market.bid
    exits = market.bid if side == 1 else market.ask
    before_cost = (exits[b] - entries[a]) * side / PIP
    marked = (exits[a:b+1] - entries[a]) * side / PIP - fee - residual
    net = float(marked[-1] - residual)
    marked = np.r_[marked, net]
    assert np.isclose(net, before_cost - fee - 2*residual)
    drawdown = np.maximum.accumulate(marked) - marked
    return {
        "entry_time": utc(market.t[a]), "exit_time": utc(market.t[b]),
        "entry_quote": float(entries[a]), "exit_quote": float(exits[b]),
        "midquote_net": float((market.mid[b] - market.mid[a]) * side / PIP),
        "quote_net": float(before_cost), "net": net,
        "equity_min": float(min(0, marked.min())), "equity_max": float(max(0, marked.max())),
        "within_drawdown": float(drawdown.max()),
    }


def trade_on(market, entry, exit_, side):
    delays = {delay for delay, *_ in MODELS.values()}
    bounds = {n: entry_exit_indices(market, entry, exit_, n) for n in sorted(delays)}
    outputs = {name: settle(market, side, *bounds[delay], fee, residual)
               for name, (delay, fee, residual) in MODELS.items()}
    immediate = outputs["spread_only"]
    for name, values in outputs.items():
        values["signed_latency_cost_pips"] = immediate["quote_net"] - values["quote_net"]
    return outputs


def summarize(trades, matched_days, model):
    equity = high = dd = worst = total_latency = 0.0
    realization = dict.fromkeys((d.isoformat() for d in matched_days), 0.0)
    latencies = []
    for t in trades:
        leg = t["models"][model]
        dd = max(dd, high - equity - leg["equity_min"], leg["within_drawdown"])
        high = max(high, equity + leg["equity_max"])
        equity += leg["net"]
        worst = max(worst, -leg["equity_min"])
        realization[t["date"]] = leg["net"]
        latencies.append(leg["signed_latency_cost_pips"])
    n = len(trades)
    return {
        "trades": n, "net_pips": equity, "expectancy_pips": equity/n if n else None,
        "max_tick_drawdown_pips": dd, "worst_floating_day_loss_pips": worst,
        "daily_mean_block_ci95_pips": block_ci(list(realization.values())),
        "signed_latency_cost_median_pips": float(np.median(latencies)) if n else None,
        "signed_latency_cost_mean_pips": float(np.mean(latencies)) if n else None,
        "signed_latency_cost_p95_pips": float(np.quantile(latencies, .95)) if n else None,
        "daily_net": realization,
    }


def section(trades, start, split, end):
    groups = {}
    for name, first, last in [
        ("full", start, end), ("first", start, split - timedelta(days=1)),
        ("second", split, end),
    ]:
        lo, hi = first.isoformat(), last.isoformat()
        selected = [t for t in trades if lo <= t["date"] <= hi]
        days = list(weekdays(first, last))
        groups[name] = {
            "start": lo, "end": hi, "available_weekdays": len(days),
            "models": {name: summarize(selected, days, name) for name in MODELS},
            "immediate_midquote_net_pips": sum(t["models"]["spread_only"]["midquote_net"]
                                               for t in selected),
        }
    return groups


def gate(groups):
    full = groups["full"]["models"][STRESS]
    return {
        "positive_main_and_stress_in_each_block": all(
            groups[block]["models"][model]["net_pips"] > 0
            for block in ("full", "first", "second") for model in (MAIN, STRESS)),
        "stress_95pct_lower_bound_above_zero": full["daily_mean_block_ci95_pips"][0] > 0,
        "stress_mark_to_market_drawdown_le_300_pips": full["max_tick_drawdown_pips"] <= 300,
    }


def main(case):
    year, months, start, split, end = CASES[case]
    market, sources = read_market("EURUSD", [(year, m) for m in months])
    executed, in_scope, exclusions = [], [], []
    for day in weekdays(start, end):
        qualifies, move = True, None
        if case == "confirm":
            entry = millis(day, 8, 0, NEW_YORK)
            exit_ = millis(day, 16, 0, NEW_YORK)
            side = -1
        else:
            entry = millis(day, 16, 5, LONDON)
            exit_ = millis(day, 16, 35, LONDON)
            side = 1
            try:
                p0 = recent_mid(market, millis(day, 15, 30, LONDON))
                p1 = recent_mid(market, millis(day, 15, 57, LONDON))
                move = float((p1 - p0) / PIP)
                qualifies = round(move, 8) <= -5.0
            except ValueError as err:
                exclusions.append({"date": day.isoformat(), "reason": str(err)})
                continue
        try:
            runs = trade_on(market, entry, exit_, side)
        except ValueError as err:
            exclusions.append({"date": day.isoformat(), "reason": str(err), "qualifies": qualifies})
            continue
        row = {"date": day.isoformat(), "scheduled_entry": utc(entry),
               "scheduled_exit": utc(exit_), "prefx_move_pips": move,
               "qualifies": qualifies, "models": runs}
        in_scope.append(row)
        if qualifies:
            executed.append(row)
    primary = section(executed, start, split, end)
    checks = gate(primary)
    report = {
        "scenario": case, "spec_sha256": digest(OUTPUT / "eurusd-followup-spec.txt"),
        "cost_models": MODELS, "archive_provenance": sources, "primary": primary,
        "passes": all(checks.values()), "gate_details": checks,
        "excluded_dates": exclusions, "trade_ledger": in_scope,
    }
    if case == "fix":
        report["always_long_diagnostic"] = section(in_scope, start, split, end)
    path = OUTPUT / ("eurusd-us-short-confirmation.json" if case == "confirm" else
                     "eurusd-london-fix-test.json")
    path.write_text(json.dumps(report, indent=2, allow_nan=False), encoding="utf-8")
    print(case, "PASS" if report["passes"] else "NO-GO", checks, flush=True)
    for block, cohort in primary.items():
        print(block, "mid", round(cohort["immediate_midquote_net_pips"], 2), flush=True)
        for name, row in cohort["models"].items():
            print(name, row["trades"], round(row["net_pips"], 3),
                  round(row["max_tick_drawdown_pips"], 3),
                  [round(v, 3) for v in row["daily_mean_block_ci95_pips"]], flush=True)


if __name__ == "__main__":
    main(sys.argv[1])

