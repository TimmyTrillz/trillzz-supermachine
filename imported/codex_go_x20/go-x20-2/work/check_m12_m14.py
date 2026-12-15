import hashlib
from datetime import datetime, timedelta
import json
import math
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "outputs"
ABS = 1e-8


def stamp(s):
    return datetime.fromisoformat(s)


def check_hash(name, expected):
    assert hashlib.sha256((OUT / name).read_bytes()).hexdigest() == expected


def check_m12():
    d = json.loads((OUT / "m12-strict-exit-v1-preflight.json").read_bytes())
    check_hash("m12-strict-exit-v1-spec.txt", d["spec_sha256"])
    assert len({row["date"] for row in d["dates"]}) == 7
    assert set(d["usable_dates_each"]) == {"jan_may", "jun_oct"}
    assert sum(d["usable_dates_each"].values()) == sum(
        all(p["status"] == "available" for p in row["coverage"].values()) for row in d["dates"])
    for row in d["dates"]:
        assert stamp(row["exit_deadline_utc"]) - stamp(row["exit_send_utc"]) == timedelta(seconds=5)
        assert stamp(row["statement_utc"]) - stamp(row["exit_deadline_utc"]) == timedelta(minutes=5)
    assert d["historical_original"]["event_dates"] == 16
    assert d["historical_original"]["rows"] == 64
    assert d["decision"] == "BLOCKED" and not d["return_replay_run"] and not d["holdout_opened"]
    print("M12:", d["usable_dates_each"], d["historical_original"]["original_aggregate_notional_range_usd"])


def check_book(rows, stats, model, book):
    equity = high = drawdown = 0.0
    for row in rows:
        trade = row[book][model]
        drawdown = max(drawdown, high - equity - trade["equity_min"], trade["within_drawdown"])
        high = max(high, equity + trade["equity_max"])
        equity += trade["net"]
    assert stats["trades"] == len(rows)
    assert math.isclose(stats["net_pips"], equity, abs_tol=ABS)
    assert math.isclose(stats["max_tick_drawdown_pips"], drawdown, abs_tol=ABS)


def check_m14():
    d = json.loads((OUT / "m14-eur-gbp-catchup-results.json").read_bytes())
    check_hash("m14-eur-gbp-catchup-spec.txt", d["spec_sha256"])
    assert len(d["archives"]) == 18 and not d["holdout_opened"]
    assert len(d["ledger"]) == len({t["date"] for t in d["ledger"]})
    for row in d["ledger"]:
        start = stamp(row["decision_utc"])
        observations = row["signals"]
        for i, obs in enumerate(observations):
            target = start - timedelta(minutes=30) if i % 2 == 0 else start
            age = target - stamp(obs["quote_utc"])
            assert timedelta(0) <= age <= timedelta(seconds=5)
        e0, e1, g0, g1 = [obs["midpoint"] for obs in observations]
        sign = row["direction"]
        assert sign * (e1 - e0) / e0 >= 0.0006 - 1e-12
        assert -1e-12 <= sign * (g1 - g0) / g0 <= 0.0002 + 1e-12
        for book, side in (("models", sign), ("opposite", -sign)):
            for model, fee in (("spread_only", 0), ("main_250ms", 1.1), ("stress_1000ms", 1.7)):
                t = row[book][model]
                assert math.isclose(t["net"], side * (t["exit_quote"] - t["entry_quote"]) / 0.0001 - fee,
                                    abs_tol=ABS)
                assert timedelta(0) <= stamp(t["entry_time"]) - start <= timedelta(seconds=5)
                assert timedelta(0) <= stamp(t["exit_time"]) - start - timedelta(minutes=30) <= timedelta(seconds=5)
    rows = d["ledger"]
    groups = [(d["pooled"], rows)]
    groups += [(d["blocks"][name], [t for t in rows if (t["date"] < "2026-06-01") == early])
               for name, early in (("feb_may", True), ("jun_oct", False))]
    for (block, trades), name in zip(groups, ("pooled", "feb_may", "jun_oct"), strict=True):
        for model, stats in block["candidate"].items():
            check_book(trades, stats, model, "models")
        check_book(trades, block["opposite"], "stress_1000ms", "opposite")
        stress = block["candidate"]["stress_1000ms"]
        print("M14", name, len(trades), "quote, base, stress",
              [round(x["net_pips"], 3) for x in block["candidate"].values()],
              "drawdown", round(stress["max_tick_drawdown_pips"], 3),
              "opposite stress", round(block["opposite"]["net_pips"], 3),
              "interval", stress["daily_mean_block_ci95_pips"])
    assert d["decision"] == ("PASS" if all(d["gates"].values()) else "FAIL")
    print(d["gates"], "excluded signals", sum(row["signal"] for row in d["excluded"]))


if __name__ == "__main__":
    check_m12()
    check_m14()
