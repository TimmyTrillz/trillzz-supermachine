import csv
from collections import Counter
from datetime import date
from decimal import Decimal
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT.parent / "go-x20" / "work"
sys.path.insert(0, str(ENGINE))
from followup_replay import entry_exit_indices, millis, settle, summarize
from session_replay import NEW_YORK, digest, read_market


SOURCE = ROOT / "work" / "vixcls-development.csv"
SPEC = ROOT / "outputs" / "vix-usdcad-development-spec.txt"
RESULT = ROOT / "outputs" / "vix-usdcad-development-results.json"
SOURCE_URL = "https://fred.stlouisfed.org/data/VIXCLS"
CASES = {"spread_only": (0, 0.0), "base": (250, 0.2), "stress": (1000, 0.5)}


def get_signals():
    prior = []
    signals = []
    with SOURCE.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if row["close"] == ".":
                continue
            day = date.fromisoformat(row["date"])
            value = Decimal(row["close"])
            assert value > 0 and (not prior or day > prior[-1][0])
            if day.year == 2026 and len(prior) >= 2 and (day - prior[-1][0]).days <= 4:
                old, recent = prior[-2:]
                ratio = recent[1] / old[1]
                signals.append({
                    "date": day.isoformat(),
                    "older_date": old[0].isoformat(), "older_vix": str(old[1]),
                    "latest_date": recent[0].isoformat(), "latest_vix": str(recent[1]),
                    "vix_change": float(ratio - 1), "signal": recent[1] >= old[1] * Decimal("1.10"),
                })
            prior.append((day, value))
    return signals


def report(rows, rng):
    dates = [date.fromisoformat(row["date"]) for row in rows]
    selected = [row for row in rows if row["signal"]]
    metrics = {mode: summarize(selected, dates, mode) for mode in CASES}
    months = Counter(row["date"][:7] for row in selected)
    stress = np.array([row["models"]["stress"]["net"] for row in rows])
    controls = np.zeros(999)
    for month, count in months.items():
        eligible = [i for i, row in enumerate(rows) if row["date"].startswith(month)]
        controls += [stress[rng.choice(eligible, size=count, replace=False)].sum()
                     for _ in range(len(controls))]
    at_or_above = int(np.count_nonzero(controls >= metrics["stress"]["net_pips"] - 1e-9))
    return {"executable_sessions": len(rows), "trades": len(selected),
            "metrics": metrics, "controls_at_or_above": at_or_above,
            "empirical_p": (1 + at_or_above) / (1 + len(controls)),
            "control_net_pips": controls.tolist()}


def main():
    signals = get_signals()
    market, archives = read_market("USDCAD", [(2026, m) for m in range(1, 11)])
    excluded = []
    ledger = []
    for row in signals:
        day = date.fromisoformat(row["date"])
        start = millis(day, 9, 30, NEW_YORK)
        finish = millis(day, 15, 55, NEW_YORK)
        try:
            bounds = {name: entry_exit_indices(market, start, finish, delay)
                      for name, (delay, _) in CASES.items()}
        except ValueError as e:
            excluded.append({**row, "reason": str(e)})
            continue
        cases = {}
        for name, (a, b) in bounds.items():
            fee = 0.0 if name == "spread_only" else 0.7 * market.ask[a]
            cases[name] = settle(market, 1, a, b, fee, CASES[name][1])
            cases[name]["commission_pips"] = float(fee)
        for result in cases.values():
            result["signed_latency_cost_pips"] = cases["spread_only"]["quote_net"] - result["quote_net"]
        ledger.append({**row, "models": cases})
    rng = np.random.default_rng(261126)
    first = report([r for r in ledger if r["date"] < "2026-06-01"], rng)
    second = report([r for r in ledger if r["date"] >= "2026-06-01"], rng)
    pooled = summarize([r for r in ledger if r["signal"]],
                       [date.fromisoformat(r["date"]) for r in ledger], "stress")
    blocks = (first, second)
    gates = {
        "minimum_12_trades_each": all(b["trades"] >= 12 for b in blocks),
        "positive_base_and_stress_each": all(
            b["metrics"][mode]["net_pips"] > 0 for b in blocks for mode in ("base", "stress")),
        "empirical_p_at_most_point05_each": all(b["empirical_p"] <= 0.05 for b in blocks),
        "positive_pooled_stress_lower_bound": pooled["daily_mean_block_ci95_pips"][0] > 0,
        "pooled_stress_drawdown_at_most_300": pooled["max_tick_drawdown_pips"] <= 300,
    }
    output = {"source_url": SOURCE_URL, "vix_data_sha256": digest(SOURCE),
              "spec_sha256": digest(SPEC), "engine_sha256": {
                  name: digest(ENGINE / name) for name in ("session_replay.py", "followup_replay.py")},
              "input_archives": archives, "jan_may": first, "jun_oct": second,
              "pooled_stress": pooled, "gates": gates,
              "decision": "HOLDOUT DESIGN ELIGIBLE" if all(gates.values()) else "NO CANDIDATE",
              "holdout_run": False, "ledger": ledger, "excluded": excluded}
    RESULT.write_text(json.dumps(output, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    for name, b in zip(("Jan-May", "Jun-Oct"), blocks, strict=True):
        print(name, b["trades"], b["metrics"]["base"]["net_pips"],
              b["metrics"]["stress"]["net_pips"], b["metrics"]["stress"]["max_tick_drawdown_pips"],
              b["empirical_p"])
    print(output["decision"], gates, "excluded", len(excluded))


if __name__ == "__main__":
    main()
