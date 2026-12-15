from datetime import date
from hashlib import sha256
import json
import math
from pathlib import Path

import numpy as np

from m01_usdchf_quote_preflight import ROOT, LONDON, load_month, at, utc, quote_window
from m21_quote_replay import account

OUT = ROOT / "outputs"
SPEC = OUT / "m01-usdchf-momentum-spec.txt"
PREFLIGHT = OUT / "m01-usdchf-quote-preflight.json"
RESULT = OUT / "m01-usdchf-momentum-results.json"
MODELS = {"base": (250, 20), "stress": (1000, 50)}
UNITS, FEE = 1000, 0.14
BLOCK = 8


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def replay(window, start, finish, side, model):
    if side == 0:
        return {"status": "cash", "net_usd": 0.0}
    clock, bids, asks = window
    delay, slip = MODELS[model]
    a, b = map(int, np.searchsorted(clock, (start + delay, finish + delay)))
    assert b < len(clock) and a < b
    assert delay <= clock[a] - start <= 5000 and delay <= clock[b] - finish <= 5000
    entry = int(asks[a] if side == 1 else bids[a]) + side * slip
    closes = bids if side == 1 else asks
    exit_ = int(closes[b]) - side * slip
    profit_chf = UNITS * side * (closes[a:b + 1].astype(np.int64) - entry) / 1_000_000
    conversion = np.where(profit_chf > 0, asks[a:b + 1], bids[a:b + 1]) / 1_000_000
    realized_chf = UNITS * side * (exit_ - entry) / 1_000_000
    rate = float(asks[b] if realized_chf > 0 else bids[b]) / 1_000_000
    net = realized_chf / rate - FEE
    marks = np.r_[0.0, profit_chf / conversion - FEE, net]
    return {"status": "complete", "entry_utc": utc(clock[a]), "exit_utc": utc(clock[b]),
            "entry_price": entry / 1_000_000, "exit_price": exit_ / 1_000_000,
            "net_usd": net, "gross_chf": realized_chf, "conversion_chf_per_usd": rate,
            "exit_bid": int(bids[b]) / 1_000_000, "exit_ask": int(asks[b]) / 1_000_000,
            "path_min_usd": float(marks.min()), "path_max_usd": float(marks.max()),
            "within_drawdown_usd": float(max(np.maximum.accumulate(marks) - marks))}


def ci95(weekly_values):
    values = np.array(weekly_values)
    n = len(values)
    rng = np.random.default_rng(261126)
    offsets = rng.integers(0, n, (20000, math.ceil(n / BLOCK), 1))
    positions = ((offsets + np.arange(BLOCK)) % n).reshape(20000, -1)[:, :n]
    return np.quantile(values[positions].mean(axis=1), (0.025, 0.975)).tolist()


def block_controls(rows):
    original = tuple(row["direction"] for row in rows)
    rotations = sorted({original[i:] + original[:i] for i in range(1, len(original))} - {original})
    for i, row in enumerate(rows):
        for mode in MODELS:
            same_week = [row["executions"][str(control[i])][mode]["net_usd"] for control in rotations]
            mean = math.fsum(same_week) / len(same_week) if same_week else None
            row["matched_control_mean_usd"][mode] = mean
    return [{"directions": direction, "net_usd": {
        mode: math.fsum(row["executions"][str(side)][mode]["net_usd"]
                       for row, side in zip(rows, direction, strict=True)) for mode in MODELS}}
            for direction in rotations]


def summarize(rows, mode):
    selected = [row["executions"][str(row["direction"])][mode] for row in rows]
    values = [row["net_usd"] for row in selected]
    compare = [r["matched_control_mean_usd"][mode] for r in rows]
    uplift = [p - c for p, c in zip(values, compare, strict=True)] if None not in compare else None
    best = max(range(len(values)), key=values.__getitem__)
    aggregate = account([{mode: t} for t in selected], mode)
    return {**aggregate, "weeks": len(rows), "mean_usd_ci95": ci95(values),
            "matched_control_net_usd": math.fsum(compare) if uplift is not None else None,
            "paired_uplift_usd": math.fsum(uplift) if uplift is not None else None,
            "paired_mean_usd_ci95": ci95(uplift) if uplift is not None else None,
            "best_week": rows[best]["trade_date"], "best_week_net_usd": values[best],
            "net_excluding_best_week_usd": math.fsum(v for i, v in enumerate(values) if i != best)}


def main():
    preflight = json.loads(PREFLIGHT.read_bytes())
    assert digest(OUT / "m21-mt5-cache-audit.json") == preflight["m21_audit_sha256"]
    rows = preflight["rows"]
    assert len(rows) == 35 and all(row["usable"] for row in rows)
    anchors_needed = {date.fromisoformat(row[name]) for row in rows for name in ("old_anchor", "new_anchor")}
    anchors, windows = {}, {}
    for month, source in enumerate(preflight["archives"], 1):
        ticks, loaded = load_month("USDCHF", 2026, month)
        assert loaded == source
        for day in sorted(d for d in anchors_needed if d.month == month):
            target = at(day, 16, LONDON)
            i = int(np.searchsorted(ticks.t, target, side="right")) - 1
            assert i >= 0 and 0 <= target - ticks.t[i] <= 5000
            anchors[day.isoformat()] = {"quote_utc": utc(ticks.t[i]),
                                      "mid_twice_millionths": int(ticks.ask[i]) + int(ticks.bid[i])}
        for row in rows:
            day = date.fromisoformat(row["trade_date"])
            if day.month != month:
                continue
            start, finish = at(day, 9, LONDON), at(day, 16, LONDON)
            win, coverage = quote_window(ticks, start, finish)
            assert win is not None and coverage == "covered"
            windows[row["trade_date"]] = win, start, finish
        print("Verified replay quotes for", loaded["archive"], flush=True)
    ledger = []
    for row in rows:
        old, new = (anchors[row[name]] for name in ("old_anchor", "new_anchor"))
        direction = int(np.sign(new["mid_twice_millionths"] - old["mid_twice_millionths"]))
        window, start, finish = windows[row["trade_date"]]
        ledger.append({**row, "old_quote": old, "new_quote": new, "direction": direction,
                       "executions": {str(side): {mode: replay(window, start, finish, side, mode)
                                                  for mode in MODELS} for side in (-1, 0, 1)},
                       "matched_control_mean_usd": {}})
    blocks = {"mar_may": ledger[:13], "jun_oct": ledger[13:]}
    assert blocks["mar_may"][-1]["trade_date"] < "2026-06-01" <= blocks["jun_oct"][0]["trade_date"]
    controls = {label: block_controls(block) for label, block in blocks.items()}
    results = {name: {mode: summarize(block, mode) for mode in MODELS}
               for name, block in {**blocks, "pooled": ledger}.items()}
    pooled = results["pooled"]["stress"]
    each = [results[name][mode] for name in blocks for mode in MODELS]
    gates = {
        "at_least_12_trades_each": all(x["completed"] >= 12 for x in each),
        "at_least_4_distinct_rotations_each": all(len(c) >= 4 for c in controls.values()),
        "positive_base_and_stress_net_each": all(x["net_usd"] > 0 for x in each),
        "positive_base_and_stress_uplift_each": all((x["paired_uplift_usd"] or 0) > 0 for x in each),
        "positive_pooled_stress_net_lower95": pooled["mean_usd_ci95"][0] > 0,
        "positive_pooled_stress_uplift_lower95": pooled["paired_mean_usd_ci95"] is not None
        and pooled["paired_mean_usd_ci95"][0] > 0,
        "pooled_stress_drawdown_at_most_30": pooled["tick_drawdown_usd"] <= 30,
        "positive_pooled_stress_excluding_best_week": pooled["net_excluding_best_week_usd"] > 0,
    }
    result = {"decision": "PASS DEVELOPMENT" if all(gates.values()) else "FAIL",
              "spec_sha256": digest(SPEC), "preflight_sha256": digest(PREFLIGHT),
              "replay_sha256": digest(Path(__file__).resolve()), "source_archives": preflight["archives"],
              "gates": gates, "results": results, "rotations": controls, "ledger": ledger,
              "holdout_opened": False,
              "reproduce": 'python -B "' + str(Path(__file__).resolve()) + '"'}
    RESULT.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({k: result[k] for k in ("decision", "gates", "results")}, indent=2), flush=True)


if __name__ == "__main__":
    main()
