"""Position-sizing feasibility under P0/P1/P2 (descriptive arithmetic; NO strategy returns are used).

For a hypothetical strategy with annual Sharpe ratio SR, holding horizon h, one stop of K x sd_h:
  per-0.01 risk   r = $0.10 x (K*sd_h + spread + entry slip + stop slip + 5-pip gap) + commission
  lot multiple    m = min(floor(12.50 / r), floor(ceiling / notional_0.01))          (0 -> not executable)
  concurrent N    = min(floor(25 / (m r)), floor(ceiling / (m notional_0.01)), 4 pairs) -- treated as INDEPENDENT bets:
                    an OPTIMISTIC upper bound (the four USD pairs are positively correlated)
  annual $ vol    = sd_h x $0.10 x m x sqrt(trades_per_year x N)
  SR needed for $400 in 12 months = 400 / annual $ vol ; years at SR s = 400 / (s x annual $ vol)
  P(+$400 before -$150 within 12 months), Brownian motion with drift s x vol (Monte Carlo, fixed seed; edge assumed known).
Also reconstructs the v7 "$64/year" figure and contrasts it with absolute price travel.
Writes outputs/v8/SIZING_TABLE.csv and outputs/v8/sizing_numbers.json.
"""
import csv
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT, load_all
from fxlab.engine import BASE
from fxlab.target_math import p_hit_within

K = 1.5
HZ = {"1h": (4, 500), "4h": (16, 250), "1d": (None, 250), "5d": (5, 50)}   # (bars or days, trades per year one-at-a-time)
SCEN = {"P0": 1000.0, "P1": 5000.0, "P2": 10000.0}


def main():
    d = load_all()
    out, rows = {}, []
    for s in ("AUDUSD", "EURUSD", "GBPUSD", "NZDUSD"):
        b = d[s]
        idx = [k for k in range(b.n) if b.ts[k].year >= 2023]
        last = {}
        for k in idx:
            last[b.ts[k].date()] = b.c[k]
        days = sorted(last)
        r1 = [(last[days[i]] - last[days[i - 1]]) / 0.0001 for i in range(1, len(days))]
        sd = lambda v: (sum((x - sum(v) / len(v)) ** 2 for x in v) / (len(v) - 1)) ** 0.5
        sds = {}
        for name, (step, f) in HZ.items():
            if name == "1d":
                sds[name] = sd(r1)
            elif name == "5d":
                sds[name] = sd([(last[days[i]] - last[days[i - 5]]) / 0.0001 for i in range(5, len(days), 5)])
            else:
                sds[name] = sd([(b.c[idx[i]] - b.c[idx[i - step]]) / 0.0001 for i in range(step, len(idx), step)])
        price = sum(last.values()) / len(last)
        n001 = 1000 * price
        days_per_year = len(r1) / 2.0
        out[s] = {"sd_pips": sds, "trading_days_2023_24": len(r1), "days_per_year_observed": days_per_year,
                  "annual_usd_vol_0.01_full_time_sqrt260": sds["1d"] * math.sqrt(260) * 0.10,
                  "annual_usd_vol_0.01_full_time_observed_days": sds["1d"] * math.sqrt(days_per_year) * 0.10,
                  "mean_abs_daily_move_pips": sum(abs(x) for x in r1) / len(r1),
                  "annual_absolute_price_travel_usd_0.01 (sum of |daily moves|)": sum(abs(x) for x in r1) / 2.0 * 0.10,
                  "net_change_2023_24_pips": (last[days[-1]] - last[days[0]]) / 0.0001, "notional_0.01": n001}
        c = BASE.spread_pips[s] + BASE.entry_slip_pips + BASE.stop_slip_pips + 5.0
        for name, (_, f) in HZ.items():
            sh = sds[name]
            r = 0.10 * (K * sh + c) + BASE.commission_usd_rt
            for sc, cap in SCEN.items():
                m = min(int(12.50 // r), int(cap // n001))
                if m < 1:
                    rows.append([s, name, f, f"{sh:.1f}", f"{K * sh:.0f}", f"{r:.2f}", sc, 0, 0, "", "", "", "", "", "",
                                 "not executable at 0.01 lot" if cap < n001 else "risk > $12.50 at 0.01"])
                    continue
                N = max(1, min(int(25 // (m * r)), int(cap // (m * n001)), 4))
                vol = sh * 0.10 * m * math.sqrt(f * N)
                binding = "notional ceiling" if int(cap // n001) < int(12.50 // r) else "per-trade $12.50 risk"
                rows.append([s, name, f, f"{sh:.1f}", f"{K * sh:.0f}", f"{r:.2f}", sc, f"{0.01 * m:.2f}", N, f"{vol:.0f}",
                             f"{400 / vol:.2f}", f"{400 / (0.5 * vol):.1f}", f"{400 / vol:.1f}",
                             f"{100 * p_hit_within(0.5 * vol, vol, 1.0):.0f}%", f"{100 * p_hit_within(1.0 * vol, vol, 1.0):.0f}%", binding])
    with open(os.path.join(ROOT, "outputs", "v8", "SIZING_TABLE.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["pair", "horizon", "trades_per_year_one_at_a_time", "sd_pips", "stop_pips_1.5sd", "risk_per_0.01_usd", "scenario",
                    "lot_size", "concurrent_positions_N (independence assumed: optimistic)", "annual_usd_vol", "SR_needed_for_400_in_12m",
                    "years_to_400_at_SR_0.5", "years_to_400_at_SR_1", "P_400_before_minus150_within_12m_SR_0.5", "P_400_before_minus150_within_12m_SR_1",
                    "binding_constraint"])
        w.writerows(rows)
        w.writerow([])
        w.writerow(["# probabilities: Brownian motion, fixed-seed Monte Carlo (4,000 paths, daily steps), edge assumed KNOWN and constant; "
                    "with ZERO edge the no-time-limit probability is 150/550 = 27% (luck), and within 12 months it depends on volatility"])
    out["zero_edge_p_400_before_minus150_no_time_limit"] = 150 / 550
    out["zero_edge_p_within_12m_by_vol"] = {str(v): p_hit_within(0.0, v, 1.0) for v in (20, 64, 110, 160)}
    json.dump(out, open(os.path.join(ROOT, "outputs", "v8", "sizing_numbers.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))
    for r in rows:
        print(r)


if __name__ == "__main__":
    main()
