from pathlib import Path
import json
import math
import numpy as np
import session_replay as r

result = json.loads((r.OUTPUT / "backtest-results.json").read_text())
ledger = json.loads((r.OUTPUT / "trade-ledger.json").read_text())
assert result["spec_sha256"] == r.digest(r.OUTPUT / "backtest-spec.txt")
assert len(result["input_files"]) == 12
for source in result["input_files"]:
    assert source["sha256"] == r.digest(r.MARKET / source["archive"])
for aggregate, legs in {
    "EUR combined": ["EUR morning short", "EUR U.S. long"],
    "EUR opposite combined": ["EUR morning opposite", "EUR U.S. opposite"],
    "AUD combined": ["AUD Sydney short", "AUD U.S. long"],
}.items():
    for block in ("may_jul", "aug_oct", "all"):
        for variant in r.EXITS:
            for cost in r.COSTS:
                item = result["strategies"][aggregate][block]["exits"][variant][cost]
                parts = [result["strategies"][leg][block]["exits"][variant][cost] for leg in legs]
                assert item["trades"] == sum(x["trades"] for x in parts)
                assert math.isclose(item["net_pips"], sum(x["net_pips"] for x in parts), abs_tol=1e-8)

checked = 0
for symbol in ("EURUSD","AUDUSD"):
    market, _ = r.read_market(symbol)
    for side in (-1, 1):
        candidates = [t for t in ledger if t["strategy"].startswith(symbol[:3]) and t["side"] == side]
        stride = max(1, len(candidates) // 7)
        for case in candidates[::stride]:
            start = np.datetime64(case["entry_utc"].removesuffix("+00:00"), "ms").astype(int)
            cap = np.datetime64(case["scheduled_exit_utc"].removesuffix("+00:00"), "ms").astype(int)
            ia, ib = case["entry_tick_index"], market.index(cap)
            assert market.t[ia] == start
            entry = case["entry_price"]
            stop_distance = max(0.0001, 2 * case["atr_pips"] * 0.0001)
            for variant in r.EXITS:
                quotes = market.bid if side == 1 else market.ask
                favorable = -math.inf
                for k in range(ia, ib+1):
                    signed_change = side * (quotes[k] - entry)
                    favorable = max(favorable, signed_change)
                    stop = -stop_distance
                    if variant == "trailing_atr":
                        stop = max(stop, favorable - stop_distance)
                    if k == ib or (variant != "time" and signed_change <= stop):
                        break
                item = case["outcomes"][f"{variant}/base"]
                assert item["exit"] == market.t[k]
                assert math.isclose(item["net"], signed_change / 0.0001 - 1.1, abs_tol=1e-8)
                checked += 1
    del market
print(f"Archive and specification hashes, combined P&L totals, and {checked} scalar quote-path replay checks passed.")

