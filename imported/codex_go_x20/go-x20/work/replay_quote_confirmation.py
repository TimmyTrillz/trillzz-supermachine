"""Replay one frozen price rule with and without quote-tightening confirmation."""

from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
from types import SimpleNamespace

import numpy as np

from followup_replay import settle
from preflight_quote_confirmation import CACHE
from replay_quote_tightening import MODELS, USD_PER_PIP, fast_stats, report_block
from session_replay import MARKET, OUTPUT, PIP, digest


SPEC = OUTPUT / "eurusd-quote-confirmation-spec.txt"
RESULT = OUTPUT / "eurusd-quote-confirmation-results.json"
FROZEN_HASH = "face1b8a1a0d71a334a587927fe299fe134d415c698c555e0c8af383ba0cb315"
SEED = 20261126
DRAWS = 999


def trade_row(data, item):
    morning, before_filter, decision = item["signal_indices"]
    points = 100000
    bid = np.rint(data.bid[:decision + 1] * points).astype(np.int64)
    ask = np.rint(data.ask[:decision + 1] * points).astype(np.int64)
    price_move = (bid[decision] + ask[decision]) - (bid[morning] + ask[morning])
    db = np.diff(bid[before_filter:decision + 1])
    da = np.diff(ask[before_filter:decision + 1])
    bid_tighten = int(np.count_nonzero((db > 0) & (da == 0)))
    ask_tighten = int(np.count_nonzero((da < 0) & (db == 0)))
    baseline = int(np.sign(price_move))
    confirmation = int(np.sign(bid_tighten - ask_tighten))
    row = {"date": item["date"], "baseline": baseline,
           "candidate": baseline if baseline == confirmation else 0,
           "price_change_pips": price_move * 0.05, "bid_tighten_count": bid_tighten,
           "ask_tighten_count": ask_tighten, "confirmation": confirmation}
    if not baseline:
        return row, {}
    paths = {}
    entry_quotes = data.ask if baseline == 1 else data.bid
    exit_quotes = data.bid if baseline == 1 else data.ask
    immediate_entry, immediate_exit = item["fill_indices"]["0"]
    immediate = settle(data, baseline, immediate_entry, immediate_exit, 0.0, 0.0)
    row["spread_only"] = immediate
    marks = {}
    for name, (delay, fee, slip) in MODELS.items():
        a, b = item["fill_indices"][str(delay)]
        leg = settle(data, baseline, a, b, fee, slip)
        leg["signed_latency_cost_pips"] = immediate["quote_net"] - leg["quote_net"]
        leg["signed_spread_cost_pips"] = leg["midquote_net"] - leg["quote_net"]
        leg["round_trip_commission_pips"] = fee
        leg["round_trip_adverse_slippage_pips"] = 2 * slip
        leg["holding_ms"] = int(data.t[b] - data.t[a])
        paths[name] = leg
        if name == "stress":
            curve = baseline * (exit_quotes[a:b + 1] - entry_quotes[a]) / PIP - fee - slip
            marks[baseline] = np.r_[curve, curve[-1] - slip]
    row["paths"] = {str(baseline): paths}
    return row, marks


def spread_summary(rows, role):
    active = [row for row in rows if row[role]]
    pip_net = sum(row["spread_only"]["net"] for row in active)
    expectancy = pip_net / len(active) if active else None
    return {"trades": len(active), "net_usd": pip_net * USD_PER_PIP,
            "expectancy_pips": expectancy, "break_even_additional_cost_pips": expectancy}


def control_replay(rows, expected):
    strata = defaultdict(list)
    for i, row in enumerate(rows):
        if row["baseline"]:
            strata[(row["date"][:7], row["baseline"])].append(i)
    counts = {key: sum(bool(rows[i]["candidate"]) for i in indices)
              for key, indices in strata.items()}
    rng = np.random.default_rng(SEED)
    by_period = {
        "jul_sep": [i for i, row in enumerate(rows) if row["date"] < "2025-10-01"],
        "oct_dec": [i for i, row in enumerate(rows) if row["date"] >= "2025-10-01"],
        "pooled": list(range(len(rows))),
    }
    schedule = []
    for index in range(DRAWS):
        selected = set()
        for key, pool in strata.items():
            selected.update(int(i) for i in rng.choice(pool, counts[key], replace=False))
        draw = {"draw": index + 1, "active_indices": sorted(selected)}
        for period, indices in by_period.items():
            legs = [rows[i]["paths"][str(rows[i]["baseline"])]["stress"]
                    for i in indices if i in selected]
            stats = fast_stats(legs)
            stats["realized_holding_ms"] = sum(leg["holding_ms"] for leg in legs)
            draw[period] = stats
        schedule.append(draw)
    summary = {}
    for period, value in expected.items():
        nets = [draw[period]["stress_net_usd"] for draw in schedule]
        draws = [draw[period]["stress_drawdown_usd"] for draw in schedule]
        minutes = [draw[period]["realized_holding_ms"] / 60000 for draw in schedule]
        better = sum(net >= value - 1e-10 for net in nets)
        summary[period] = {
            "equal_or_better": better, "p": (better + 1) / (DRAWS + 1),
            "stress_net_quantiles_usd": np.quantile(nets, [0.05, 0.5, 0.95]).tolist(),
            "stress_drawdown_quantiles_usd": np.quantile(draws, [0.05, 0.5, 0.95]).tolist(),
            "realized_holding_minutes_range": [min(minutes), max(minutes)],
        }
    return {"seed": SEED, "size": DRAWS, "strata": len(strata), "summary": summary,
            "candidate_counts_by_stratum": {f"{month}/{side}": count
                                            for (month, side), count in counts.items()},
            "distinct_schedules": len({tuple(draw["active_indices"]) for draw in schedule}),
            "draws": schedule}


def main():
    assert digest(SPEC) == FROZEN_HASH
    rows, days, marked, excluded, provenance = [], [], {}, [], []
    for month in range(7, 13):
        prefix = CACHE / f"2025-{month:02}"
        meta = json.loads(prefix.with_suffix(".json").read_text(encoding="utf-8"))
        assert digest(MARKET / meta["source"]["archive"]) == meta["source"]["sha256"]
        provenance.append(meta["source"])
        excluded.extend(meta["excluded"])
        days.extend(row["date"] for row in meta["days"] + meta["excluded"])
        with np.load(prefix.with_suffix(".npz")) as archive:
            t, bid, ask = (archive[n] for n in ("t", "bid", "ask"))
        offset = 0
        for item in meta["days"]:
            end = offset + item["length"]
            window = SimpleNamespace(t=t[offset:end], bid=bid[offset:end], ask=ask[offset:end])
            window.mid = (window.bid + window.ask) / 2
            row, marks = trade_row(window, item)
            rows.append(row)
            if marks:
                marked[row["date"]] = marks
            offset = end
        assert offset == len(t)
    days.sort()
    blocks = {}
    for period in ("jul_sep", "oct_dec", "pooled"):
        if period == "pooled":
            segment, day_segment = rows, days
        else:
            first = period == "jul_sep"
            segment = [r for r in rows if (r["date"] < "2025-10-01") == first]
            day_segment = [d for d in days if (d < "2025-10-01") == first]
        results = report_block(segment, day_segment, marked)
        results["spread_only"] = {role: spread_summary(segment, role)
                                  for role in ("candidate", "baseline")}
        results["candidate_realized_stress_holding_minutes"] = sum(
            row["paths"][str(row["candidate"])]["stress"]["holding_ms"]
            for row in segment if row["candidate"]
        ) / 60000
        blocks[period] = results
    expected = {period: result["candidate"]["stress"]["net_usd"] for period, result in blocks.items()}
    controls = control_replay(rows, expected)
    independent = [blocks[key] for key in ("jul_sep", "oct_dec")]
    gates = {
        "enough_filtered_trades_and_lower_turnover_in_each": all(
            20 <= block["candidate"]["stress"]["trades"] < block["baseline"]["stress"]["trades"]
            and all(block["directions"].get(side, 0) >= 5 for side in ("-1", "1"))
            for block in independent
        ),
        "positive_stressed_net_each": all(block["candidate"]["stress"]["net_usd"] > 0
                                           for block in independent),
        "positive_stressed_uplift_each": all(block["paired"]["stress"]["total_uplift_usd"] > 0
                                              for block in independent),
        "stress_tick_drawdown_at_most_30_each_and_pooled": all(
            block["candidate"]["stress"]["max_tick_drawdown_usd"] <= 30
            for block in blocks.values()
        ),
        "matched_control_p_at_most_0_05_each": all(controls["summary"][key]["p"] <= 0.05
                                                    for key in ("jul_sep", "oct_dec")),
    }
    first_failure = next((key for key, passed in gates.items() if not passed), None)
    result = {
        "decision": "NO CANDIDATE" if first_failure else "DEVELOPMENT PASS",
        "first_failed_gate": first_failure, "gates": gates, "spec_sha256": FROZEN_HASH,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "months_replayed": provenance, "coverage_exclusions": excluded, "development_results": blocks,
        "signal_and_trade_ledger": rows, "matched_filter_ledger": controls,
        "prior_standalone_rule": "CLOSED", "cpi_status": "PARKED", "cpi_holdout_opened": False,
        "holdout_opened": False,
        "reproduce": ["python -B work/preflight_quote_confirmation.py",
                      "python -B work/replay_quote_confirmation.py"],
    }
    RESULT.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(result["decision"], first_failure, RESULT.name)


if __name__ == "__main__":
    main()
