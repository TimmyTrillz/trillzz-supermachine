"""Replay the frozen EUR/USD quote-tightening hypothesis and matched controls."""

from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
import json

import numpy as np

from followup_replay import entry_exit_indices, millis, settle, summarize
from session_replay import NEW_YORK, OUTPUT, PIP, block_ci, digest, read_market, riskday, weekdays


SPEC = OUTPUT / "eurusd-quote-tightening-spec.txt"
FROZEN_HASH = "653fc07baec28eebe839d46fa0750e57d9eafc127a984a9c902cecb889b02135"
MODELS = {"base": (250, 0.7, 0.2), "stress": (1000, 0.7, 0.5)}
USD_PER_PIP = 0.10
DRAWS = 999


def sample_day(tape, day):
    start, entry, finish = (millis(day, h, m, NEW_YORK) for h, m in ((9, 55), (10, 0), (10, 15)))
    first, stop = np.searchsorted(tape.t, [start, entry])
    if first == 0 or start - tape.t[first - 1] > 5000 or entry - tape.t[stop - 1] > 5000:
        raise ValueError("stale signal boundary")
    bounds = {name: entry_exit_indices(tape, entry, finish, delay)
              for name, (delay, _, _) in MODELS.items()}
    last = max(pair[1] for pair in bounds.values())
    if np.any(np.diff(tape.t[first - 1:last + 1]) > 30000):
        raise ValueError("quote gap above 30 seconds")
    for a, b in bounds.values():
        if riskday(tape.t[a]) != str(day) or riskday(tape.t[b]) != str(day):
            raise ValueError("fill outside same New York risk day")

    bid = np.rint(tape.bid[first - 1:stop] * 100000).astype(np.int64)
    ask = np.rint(tape.ask[first - 1:stop] * 100000).astype(np.int64)
    db, da = np.diff(bid), np.diff(ask)
    bid_tighten = int(np.count_nonzero((db > 0) & (da == 0)))
    ask_tighten = int(np.count_nonzero((da < 0) & (db == 0)))
    side = int(np.sign(bid_tighten - ask_tighten))
    movement = int(bid[-1] + ask[-1] - bid[0] - ask[0])
    baseline = int(np.sign(movement))
    row = {"date": str(day), "bid_tighten_count": bid_tighten,
           "ask_tighten_count": ask_tighten, "midpoint_change_pips": movement * 0.05,
           "candidate": side, "baseline": baseline}
    if side == 0:
        return row, {}
    paths = {}
    marks = {}
    immediate_entry, immediate_exit = tape.index(entry), tape.index(finish)
    for direction in (-1, 1):
        paths[str(direction)] = {}
        entry_quotes = tape.ask if direction == 1 else tape.bid
        exit_quotes = tape.bid if direction == 1 else tape.ask
        immediate_pips = direction * (exit_quotes[immediate_exit] - entry_quotes[immediate_entry]) / PIP
        for name, (_, fee, slip) in MODELS.items():
            a, b = bounds[name]
            output = settle(tape, direction, a, b, fee, slip)
            output["signed_latency_cost_pips"] = immediate_pips - output["quote_net"]
            output["signed_spread_cost_pips"] = output["midquote_net"] - output["quote_net"]
            output["round_trip_commission_pips"] = fee
            output["round_trip_adverse_slippage_pips"] = 2 * slip
            paths[str(direction)][name] = output
            if name == "stress":
                curve = direction * (exit_quotes[a:b + 1] - entry_quotes[a]) / PIP - fee - slip
                marks[direction] = np.r_[curve, curve[-1] - slip]
    row["paths"] = paths
    return row, marks


def fast_stats(paths):
    equity = peak = drawdown = 0.0
    for path in paths:
        drawdown = max(drawdown, peak - (equity + path["equity_min"]), path["within_drawdown"])
        peak = max(peak, equity + path["equity_max"])
        equity += path["net"]
    return {"stress_net_usd": equity * USD_PER_PIP, "stress_drawdown_usd": drawdown * USD_PER_PIP}


def mark_audit(rows, marked_paths, role):
    equity = 0.0
    paths = [np.array([equity])]
    for row in rows:
        direction = row[role]
        if direction:
            curve = marked_paths[row["date"]][direction]
            paths.append(equity + curve)
            equity += float(curve[-1])
    curve = np.concatenate(paths)
    return equity, float(np.max(np.maximum.accumulate(curve) - curve))


def report_block(rows, days, marked_paths):
    result = {}
    date_index = [date.fromisoformat(day) for day in days]
    for role in ("candidate", "baseline"):
        active = [{"date": row["date"], "models": row["paths"][str(row[role])]}
                  for row in rows if row[role]]
        metrics = {}
        for name in MODELS:
            metric = summarize(active, date_index, name)
            if name == "stress":
                independently_marked = mark_audit(rows, marked_paths, role)
                assert np.allclose(
                    independently_marked, [metric["net_pips"], metric["max_tick_drawdown_pips"]],
                    atol=1e-9, rtol=0,
                )
            metric["net_usd"] = USD_PER_PIP * metric["net_pips"]
            metric["max_tick_drawdown_usd"] = USD_PER_PIP * metric["max_tick_drawdown_pips"]
            metric["costs_pips"] = {
                key: sum(t["models"][name][key] for t in active)
                for key in ("signed_spread_cost_pips", "round_trip_commission_pips",
                            "round_trip_adverse_slippage_pips")
            }
            metrics[name] = metric
        result[role] = metrics
    result["directions"] = dict(Counter(str(row["candidate"]) for row in rows))
    result["paired"] = {}
    for name in MODELS:
        candidate = result["candidate"][name]["daily_net"]
        baseline = result["baseline"][name]["daily_net"]
        diff = [USD_PER_PIP * (candidate[day] - baseline[day]) for day in days]
        result["paired"][name] = {"total_uplift_usd": sum(diff),
                                  "mean_daily_uplift_ci95_usd": block_ci(diff),
                                  "by_day_usd": dict(zip(days, diff))}
    return result


def control_replay(rows, split, expected_by_block):
    cell_index = defaultdict(list)
    for i, row in enumerate(rows):
        cell_index[(row["date"][:7], row["baseline"])].append(i)
    strata = [indices for indices in cell_index.values() if len(indices) > 1]
    directions = np.array([row["candidate"] for row in rows])
    stress = [dict((int(d), paths["stress"]) for d, paths in row["paths"].items())
              for row in rows]
    rng = np.random.default_rng(20261126)
    control_ledger = []
    for i in range(DRAWS):
        sides = directions.copy()
        for indices in strata:
            sides[indices] = rng.permutation(directions[indices])
            assert sorted(sides[indices]) == sorted(directions[indices])
        selected = [paths[side] for paths, side in zip(stress, sides)]
        control_ledger.append({"draw": i + 1, "sides": "".join("L" if x == 1 else "S" for x in sides),
                               "may_jul": fast_stats(selected[:split]),
                               "aug_oct": fast_stats(selected[split:]),
                               "pooled": fast_stats(selected)})
    summary = {}
    for period, expected in expected_by_block.items():
        values = [row[period]["stress_net_usd"] for row in control_ledger]
        drawdowns = [row[period]["stress_drawdown_usd"] for row in control_ledger]
        better = sum(v >= expected - 1e-10 for v in values)
        summary[period] = {
            "equal_or_better": better, "empirical_p": (better + 1) / (DRAWS + 1),
            "net_quantiles_usd": np.quantile(values, [0.05, 0.5, 0.95]).tolist(),
            "drawdown_quantiles_usd": np.quantile(drawdowns, [0.05, 0.5, 0.95]).tolist(),
        }
    return {"draw_count": DRAWS, "seed": 20261126, "strata": len(cell_index),
            "distinct_schedules": len({row["sides"] for row in control_ledger}),
            "summary": summary, "draws": control_ledger}


def main():
    assert digest(SPEC) == FROZEN_HASH
    all_days, rows, marked_paths, exclusions, provenance = [], [], {}, [], []
    for month in range(5, 11):
        tape, meta = read_market("EURUSD", [(2026, month)])
        provenance.extend(meta)
        month_days = list(weekdays(date(2026, month, 1), date(2026, month + 1, 1) - timedelta(days=1)))
        all_days.extend(map(str, month_days))
        for day in month_days:
            try:
                row, marks = sample_day(tape, day)
            except ValueError as error:
                exclusions.append({"date": str(day), "reason": str(error)})
                continue
            rows.append(row)
            if marks:
                marked_paths[str(day)] = marks
        print(f"Replayed {month:02d} with {sum(r['date'].startswith(f'2026-{month:02d}') for r in rows)} valid days.", flush=True)
    active_rows = [row for row in rows if row["candidate"]]
    results = {}
    split = sum(row["date"] < "2026-08-01" for row in active_rows)
    day_split = sum(day < "2026-08-01" for day in all_days)
    for name, sample, dates in (("may_jul", active_rows[:split], all_days[:day_split]),
                                ("aug_oct", active_rows[split:], all_days[day_split:]),
                                ("pooled", active_rows, all_days)):
        results[name] = report_block(sample, dates, marked_paths)
    expected = {period: stats["candidate"]["stress"]["net_usd"] for period, stats in results.items()}
    controls = control_replay(active_rows, split, expected)
    blocks = [results[label] for label in ("may_jul", "aug_oct")]
    gates = {
        "minimum_matched_candidate_days_and_sides_each": all(
            block["candidate"]["stress"]["trades"] >= 40
            and all(block["directions"].get(side, 0) >= 5 for side in ("-1", "1"))
            for block in blocks
        ),
        "positive_stressed_net_each": all(block["candidate"]["stress"]["net_usd"] > 0
                                           for block in blocks),
        "positive_stressed_paired_uplift_each": all(block["paired"]["stress"]["total_uplift_usd"] > 0
                                                     for block in blocks),
        "stress_drawdown_at_most_30_each_and_pooled": all(
            block["candidate"]["stress"]["max_tick_drawdown_usd"] <= 30
            for block in results.values()
        ),
        "pooled_matched_p_at_most_0_05": controls["summary"]["pooled"]["empirical_p"] <= 0.05,
    }
    first_fail = next((key for key, passed in gates.items() if not passed), None)
    artifact = {"decision": "NO CANDIDATE" if first_fail else "DEVELOPMENT PASS",
                "frozen_spec_sha256": FROZEN_HASH, "models": MODELS,
                "development_results": results, "gates": gates, "first_failed_gate": first_fail,
                "tick_equity_independent_reconciliation": "passed for candidate and benchmark",
                "quote_provenance": provenance, "coverage_exclusions": exclusions,
                "signal_and_trade_ledger": rows, "control_ledger": controls,
                "holdout_opened": False, "cpi_status": "PARKED", "cpi_holdout_opened": False,
                "reproduce": "python -B work/replay_quote_tightening.py"}
    path = OUTPUT / "eurusd-quote-tightening-results.json"
    path.write_text(json.dumps(artifact, indent=2) + "\n", encoding="utf-8")
    print(artifact["decision"], first_fail, path.name)


if __name__ == "__main__":
    main()
