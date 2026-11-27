"""Score a fixed, date-causal rule for choosing relative-move direction."""
from collections import defaultdict
from datetime import date
import json

import numpy as np

from run import ARMS, HERE, digest, phase_paths, screen


def features(row):
    late = int(row["hour"] == 15)
    gbp = int(row["pair"] == "GBPUSD")
    nzd = int(row["pair"] == "NZDUSD")
    residual = row["residual_bps"]
    return [1, np.sign(residual), min(20, abs(residual)) / 10, late, gbp, nzd, gbp * late, nzd * late]


def score(rows):
    grouped = defaultdict(dict)
    for row in rows:
        window = (row["date"], row["hour"], row["pair"])
        grouped[window][row["arm"], row["mode"]] = row
    buckets = defaultdict(list)
    for key, fills in sorted(grouped.items()):
        if len(fills) == 4:
            buckets[key[0]].append(fills)
    training_x, training_y, decisions = [], [], []
    weights = None
    penalty = np.diag([0, 10, 10, 10, 10, 10, 10, 10])
    for day, windows in buckets.items():
        if len(training_x) >= 60:
            x = np.array(training_x[-120:])
            y = np.array(training_y[-120:])
            weights = np.linalg.solve(x.T @ x + penalty, x.T @ y)
        for fills in windows:
            example = fills["continuation", "stress"]
            vector = features(example)
            if weights is not None:
                prediction = vector @ weights
                selected = list(ARMS)[np.argmax(prediction)]
                decisions.append(dict(date=day, pair=example["pair"], hour=example["hour"],
                                      sample=min(120, len(training_x)),
                                      score={arm: float(value) for arm, value in zip(ARMS, prediction)},
                                      selected=selected if prediction.max() >= .75 else None, fills=fills))
        for fills in windows:
            training_x.append(features(fills["continuation", "stress"]))
            training_y.append([fills[arm, "stress"]["pnl"] for arm in ARMS])
    return decisions


def run():
    ledger = HERE / "TRADE-LEDGER.json"
    windows = score(json.loads(ledger.read_text(encoding="utf-8")))
    dates = sorted({r["date"] for r in windows})
    split = dates[len(dates) // 2] if dates else date.max.isoformat()
    selected, metrics, controls = {}, {}, {}
    for mode in screen.MODELS:
        trades = [w["fills"][w["selected"], mode] for w in windows if w["selected"]]
        selected[mode] = trades
        metrics[mode] = dict(
            first=screen.metrics([r for r in trades if r["date"] < split]),
            second=screen.metrics([r for r in trades if r["date"] >= split]),
            all=screen.metrics(trades),
        )
        controls[mode] = {a: screen.metrics([w["fills"][a, mode] for w in windows]) for a in ARMS}
    gates = dict(sample=all(m["all"]["trades"] >= 60 and min(m[k]["trades"] for k in ("first", "second")) >= 20
                            for m in metrics.values()),
                 positive=all(m[k]["net"] > 0 for m in metrics.values() for k in ("first", "second")),
                 profit_factor=(metrics["base"]["all"]["pf"] or 0) >= 1.2)
    diagnostics = dict(
        matching_windows_scored=len(windows), split=split, metrics=metrics, controls=controls,
        gates=gates, advances=all(gates.values()),
        challenge={mode: {limit: phase_paths(trades, limit) for limit in (30, 60)}
                   for mode, trades in selected.items()},
        hashes={p.name: digest(p) for p in (ledger, HERE / "ADAPTIVE-PROTOCOL.md", HERE / "adaptive.py")},
    )
    target = HERE / "ADAPTIVE-RESULTS.json"
    decisions = [{k: v for k, v in row.items() if k != "fills"} for row in windows]
    target.write_text(json.dumps(dict(diagnostics, decisions=decisions), indent=2) + "\n", encoding="utf-8")
    print(json.dumps(diagnostics, indent=2))


if __name__ == "__main__":
    run()
