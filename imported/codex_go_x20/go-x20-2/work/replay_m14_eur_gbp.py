from datetime import date
import json
import math
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT.parent / "go-x20" / "work"
sys.path.insert(0, str(ENGINE))
from daily_breakout import load_month
from followup_replay import millis, trade_on, summarize
from session_replay import Market, NEW_YORK, digest, utc, weekdays

OUT = ROOT / "outputs"
BASE, STRESS = "main_250ms", "stress_1000ms"
MODES = ("spread_only", BASE, STRESS)


def quote_at(ticks, target):
    i = int(np.searchsorted(ticks.t, target, side="right")) - 1
    if i < 0 or target - ticks.t[i] > 5000:
        return None
    return (int(ticks.bid[i]) + int(ticks.ask[i])), int(ticks.t[i])


def signal(day, eur, gbp):
    observable = 0
    for hour in range(8, 12):
        now = millis(day, hour, 30, NEW_YORK)
        before = now - 1_800_000
        observations = tuple(quote_at(ticks, target) for ticks in (eur, gbp) for target in (before, now))
        if None in observations:
            continue
        observable += 1
        (eur_a, _), (eur_b, _), (gbp_a, _), (gbp_b, _) = observations
        eur_delta, gbp_delta = eur_b - eur_a, gbp_b - gbp_a
        side = 1 if eur_delta > 0 else -1
        if abs(eur_delta) * 10_000 >= 6 * eur_a and 0 <= side * gbp_delta * 10_000 <= 2 * gbp_a:
            return now, side, observations, observable
    return None, None, None, observable


def report(rows, days):
    metrics = {name: summarize(rows, days, name) for name in MODES}
    mirrors = [{"date": row["date"], "models": row["opposite"]} for row in rows]
    return {"eligible_days": len(days), "candidate": metrics, "opposite": summarize(mirrors, days, STRESS)}


def main():
    rows, excluded, inputs, days = [], [], [], []
    for month in range(2, 11):
        eur, a = load_month("EURUSD", 2026, month)
        gbp, b = load_month("GBPUSD", 2026, month)
        inputs.extend((a, b))
        market = Market(gbp.t, gbp.bid / 1_000_000, gbp.ask / 1_000_000)
        next_month = date(2026, month + 1, 1)
        from datetime import timedelta
        for day in weekdays(date(2026, month, 1), next_month - timedelta(days=1)):
            decision, side, observations, count = signal(day, eur, gbp)
            if not count:
                excluded.append({"date": day.isoformat(), "signal": False, "reason": "no observable checks"})
                continue
            if decision is None:
                days.append(day)
                continue
            try:
                fills = trade_on(market, decision, decision + 1_800_000, side)
                opposite = trade_on(market, decision, decision + 1_800_000, -side)
            except ValueError as exc:
                excluded.append({"date": day.isoformat(), "signal": True, "reason": str(exc)})
                continue
            days.append(day)
            rows.append({"date": day.isoformat(), "decision_utc": utc(decision), "direction": side,
                         "signals": [{"midpoint": price / 2_000_000, "quote_utc": utc(stamp)}
                                     for price, stamp in observations],
                         "models": {mode: fills[mode] for mode in MODES},
                         "opposite": {mode: opposite[mode] for mode in MODES}})
        print("2026 month", month, "cumulative trades", len(rows), flush=True)
    split = date(2026, 6, 1)
    blocks = {name: report([r for r in rows if (date.fromisoformat(r["date"]) < split) == early],
                           [d for d in days if (d < split) == early])
              for name, early in (("feb_may", True), ("jun_oct", False))}
    pooled = report(rows, days)
    stress = pooled["candidate"][STRESS]
    gates = {
        "12_trades_each": all(b["candidate"][STRESS]["trades"] >= 12 for b in blocks.values()),
        "positive_base_and_stress_each": all(
            b["candidate"][m]["net_pips"] > 0 for b in blocks.values() for m in (BASE, STRESS)),
        "positive_pooled_daily_ci95_lower": stress["daily_mean_block_ci95_pips"][0] > 0,
        "pooled_drawdown_at_most_300": stress["max_tick_drawdown_pips"] <= 300,
        "positive_uplift_over_opposite_each": all(
            b["candidate"][STRESS]["net_pips"] > b["opposite"]["net_pips"] for b in blocks.values()),
    }
    for b in (pooled, *blocks.values()):
        for metrics in b["candidate"].values():
            assert math.isclose(math.fsum(metrics["daily_net"].values()), metrics["net_pips"], abs_tol=1e-9)
    outcome = {"decision": "PASS" if all(gates.values()) else "FAIL", "gates": gates,
               "spec_sha256": digest(OUT / "m14-eur-gbp-catchup-spec.txt"), "archives": inputs,
               "engine_hashes": {n: digest(ENGINE / n) for n in ("session_replay.py", "followup_replay.py",
                                                                  "daily_breakout.py")},
               "blocks": blocks, "pooled": pooled, "ledger": rows, "excluded": excluded,
               "holdout_opened": False, "reproduce": 'python -B "' + str(Path(__file__).resolve()) + '"'}
    (OUT / "m14-eur-gbp-catchup-results.json").write_text(
        json.dumps(outcome, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(outcome["decision"], gates, flush=True)


if __name__ == "__main__":
    main()
