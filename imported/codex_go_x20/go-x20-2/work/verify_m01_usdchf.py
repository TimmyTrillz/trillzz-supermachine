from collections import Counter
from datetime import datetime, timedelta
from decimal import Decimal
from hashlib import sha256
import json
import math
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
LONDON = ZoneInfo("Europe/London")


def verify():
    data = json.loads((OUT / "m01-usdchf-momentum-results.json").read_bytes())
    for path, key in ((OUT / "m01-usdchf-quote-preflight.json", "preflight_sha256"),
                      (OUT / "m01-usdchf-momentum-spec.txt", "spec_sha256"),
                      (ROOT / "work/replay_m01_usdchf.py", "replay_sha256")):
        assert sha256(path.read_bytes()).hexdigest() == data[key]
    ledger = data["ledger"]
    assert len(ledger) == len({row["trade_date"] for row in ledger}) == 35
    for row in ledger:
        new = row["new_quote"]["mid_twice_millionths"]
        old = row["old_quote"]["mid_twice_millionths"]
        assert row["direction"] == (new > old) - (new < old)
        for label in ("old", "new"):
            anchor = datetime.fromisoformat(row[label + "_anchor"] + "T16:00:00").replace(tzinfo=LONDON)
            quote = datetime.fromisoformat(row[label + "_quote"]["quote_utc"])
            assert timedelta(0) <= anchor - quote <= timedelta(seconds=5)
        for side in (-1, 1):
            for mode, delay in (("base", 250), ("stress", 1000)):
                leg = row["executions"][str(side)][mode]
                for field in ("entry", "exit"):
                    offset = datetime.fromisoformat(leg[field + "_utc"]) - datetime.fromisoformat(row[field + "_utc"])
                    assert timedelta(milliseconds=delay) <= offset <= timedelta(seconds=5)
                gross = (Decimal(str(leg["exit_price"])) - Decimal(str(leg["entry_price"]))) * side * 1000
                rate = Decimal(str(leg["exit_ask"] if gross > 0 else leg["exit_bid"]))
                assert math.isclose(leg["gross_chf"], float(gross), abs_tol=1e-9)
                assert math.isclose(leg["net_usd"], float(gross / rate - Decimal(".14")), abs_tol=1e-9)
    for name, rows in (("mar_may", ledger[:13]), ("jun_oct", ledger[13:])):
        original = [r["direction"] for r in rows]
        rotations = data["rotations"][name]
        assert len({tuple(rr["directions"]) for rr in rotations}) == len(rotations)
        for row in rotations:
            assert Counter(row["directions"]) == Counter(original)
            assert row["directions"] != original
            for mode in ("base", "stress"):
                net = math.fsum(r["executions"][str(side)][mode]["net_usd"]
                                for r, side in zip(rows, row["directions"], strict=True))
                assert math.isclose(net, row["net_usd"][mode], abs_tol=1e-9)
        for mode in ("base", "stress"):
            if rotations:
                for i, row in enumerate(rows):
                    values = [row["executions"][str(rot["directions"][i])][mode]["net_usd"] for rot in rotations]
                    assert math.isclose(row["matched_control_mean_usd"][mode],
                                        math.fsum(values) / len(values), abs_tol=1e-9)
    for name, rows in (("mar_may", ledger[:13]), ("jun_oct", ledger[13:]), ("pooled", ledger)):
        for mode in ("base", "stress"):
            legs = [row["executions"][str(row["direction"])][mode] for row in rows]
            values = [leg["net_usd"] for leg in legs]
            summary = data["results"][name][mode]
            assert math.isclose(math.fsum(values), summary["net_usd"], abs_tol=1e-9)
            assert math.isclose(math.fsum(values) - max(values), summary["net_excluding_best_week_usd"], abs_tol=1e-9)
            control = [r["matched_control_mean_usd"][mode] for r in rows]
            if None not in control:
                assert math.isclose(math.fsum(values) - math.fsum(control),
                                    summary["paired_uplift_usd"], abs_tol=1e-9)
            peak, equity, drawdown = 0.0, 0.0, 0.0
            for leg in legs:
                if leg["status"] != "cash":
                    drawdown = max(drawdown, peak - equity - leg["path_min_usd"], leg["within_drawdown_usd"])
                    peak = max(peak, equity + leg["path_max_usd"])
                equity += leg["net_usd"]
            assert math.isclose(drawdown, summary["tick_drawdown_usd"], abs_tol=1e-9)
    assert not data["holdout_opened"]
    assert data["decision"] == ("PASS DEVELOPMENT" if all(data["gates"].values()) else "FAIL")
    print("Verified frozen hashes, 35 signals, USD conversion and fills, control rotations, "
          "ledger net, best-week exclusions, and drawdown aggregation.")


if __name__ == "__main__":
    verify()
