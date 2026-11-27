"""Economic feasibility at the permitted position size (descriptive; no strategy returns are computed).

Uses unconditional AUDUSD/NZDUSD return volatility (bid closes, 2023-2024) and the frozen cost/risk policy to ask:
what edge, frequency and Sharpe ratio would a strategy need to reach an 8% target ($400) on $5,000 when only ONE
0.01-lot AUDUSD or NZDUSD position (notional ~$575-705 < $1,000) can be open at a time?
Writes outputs/v7/FEASIBILITY_TABLE.csv and outputs/v7/feasibility_numbers.json.
"""
import csv, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import load_all, ROOT, PIP
from fxlab.engine import BASE

d = load_all()
out, rows = {}, []
TARGET_PIPS = 400.0 / 0.10   # $400 at $0.10/pip
for s in ("AUDUSD", "NZDUSD"):
    b = d[s]
    idx = [k for k in range(b.n) if b.ts[k].year >= 2023]
    closes = {b.ts[k]: b.c[k] for k in idx}
    # daily close-to-close (last bar of each broker day)
    last = {}
    for k in idx:
        last[b.ts[k].date()] = b.c[k]
    days = sorted(last)
    r1d = [(last[days[i]] - last[days[i-1]]) / PIP for i in range(1, len(days))]
    sd = lambda v: (sum((x - sum(v)/len(v))**2 for x in v) / (len(v)-1)) ** 0.5
    hz = {"1h": 4, "4h": 16}
    res = {}
    for name, step in hz.items():
        v = [(b.c[idx[i]] - b.c[idx[i-step]]) / PIP for i in range(step, len(idx), step)]
        res[name] = sd(v)
    res["1d"] = sd(r1d)
    for n, name in ((3, "3d"), (5, "5d")):
        v = [(last[days[i]] - last[days[i-n]]) / PIP for i in range(n, len(days), n)]
        res[name] = sd(v)
    price = sum(last.values()) / len(last)
    ann_vol_usd = res["1d"] * math.sqrt(260) * 0.10   # $ volatility per year of a permanently held 0.01-lot position
    cost = BASE.spread_pips[s] + BASE.entry_slip_pips + BASE.commission_usd_rt / 0.10
    out[s] = {"sd_pips": res, "avg_price": price, "notional_0.01": 1000 * price, "annual_usd_vol_full_time_0.01lot": ann_vol_usd,
              "round_trip_cost_pips_BASE_ex_swap": cost}
    for name, f in (("1h", 500), ("4h", 250), ("1d", 250), ("3d", 80), ("5d", 50)):
        sig = res[name]; n2 = 2 * f
        mde = 2.8 * sig / math.sqrt(n2)
        need_edge = TARGET_PIPS / f            # net pips per trade to make $400 in 12 months
        sr_trade = need_edge / sig
        sr_ann = sr_trade * math.sqrt(f)
        rows.append([s, name, f, f"{sig:.1f}", f"{cost:.2f}", f"{100*cost/sig:.1f}%", f"{mde:.2f}", f"{need_edge:.1f}",
                     f"{sr_ann:.2f}", f"{TARGET_PIPS / (1.0 * sig / math.sqrt(f) * f) if f else 0:.1f}"])
    out[s]["years_to_400_at_annual_sharpe"] = {str(sr): 400.0 / (sr * ann_vol_usd) for sr in (0.5, 1.0, 2.0)}
with open(os.path.join(ROOT, "outputs", "v7", "FEASIBILITY_TABLE.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["pair", "holding_horizon", "assumed_trades_per_year (one position at a time)", "sd_of_horizon_return_pips",
                "round_trip_cost_pips_BASE_ex_swap", "cost_as_pct_of_sd", "min_detectable_edge_pips_2y_80pct_power",
                "net_edge_needed_per_trade_for_400_in_12m", "implied_annual_sharpe_needed", "years_to_400_if_annual_sharpe_1"])
    w.writerows(rows)
json.dump(out, open(os.path.join(ROOT, "outputs", "v7", "feasibility_numbers.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
for r in rows: print(r)
