"""Risk-policy scenario analysis P0/P1/P2. Uses PRICES and frozen SIGNAL FILES only; no strategy P&L is computed.

Criteria (pre-registered in outputs/v8/V8_RISK_POLICY_PREREGISTRATION.md, independent of historical performance):
  C1  Execution: a single 0.01-lot position in each of the four registered pairs fits the ceiling at the highest
      2023-24 price, and the largest mandatory basket (S003/S007/S008R/S011 at 0.01 lot per leg) fits.
  C2  Observed-gap containment: the worst adverse 15-minute move seen in 2023-24 (incl. the gap from the prior close),
      applied to the FULL ceiling, stays within the internal daily loss stop ($50).
  C3  Tail survival: an instantaneous 5% adverse move on the FULL ceiling (beyond any stop) stays within the firm's
      mandatory maximum loss (8% of $5,000 = $400).
  C4  Margin: margin at a conservative 1:30 leverage on the FULL ceiling <= 20% of equity (FundedNext's published
      "safe" utilisation guidance; 1:100 is the published Stellar example but the Lite table could not be read).
  Recommendation rule: the largest ceiling that passes C1-C4; if none passes C1, the largest that passes C2-C4.
Writes outputs/RISK_POLICY_SCENARIOS.csv, outputs/v8/BINDING_CONSTRAINT_TABLE.csv, outputs/v8/scenario_numbers.json
"""
import csv
import json
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT, SYMBOLS, load_all
from fxlab.engine import BASE

OUT = os.path.join(ROOT, "outputs")
EQUITY = 5000.0
SCEN = [("P0", 1000.0), ("P1", 5000.0), ("P2", 10000.0)]
DAILY_STOP, OVERALL_STOP, FIRM_DAILY, FIRM_MAX, AGG_RISK = 50.0, 150.0, 200.0, 400.0, 25.0


def basket_notionals(d, path, idcol=None):
    idx = {s: {t: i for i, t in enumerate(d[s].ts_str)} for s in SYMBOLS}
    by = defaultdict(float)
    for r in csv.DictReader(open(path)):
        k = idx[r["symbol"]][r["signal_bar_open"]]
        by[r[idcol] if idcol else r["signal_bar_open"]] += 1000.0 * d[r["symbol"]].c[k]
    return max(by.values()) if by else 0.0, (min(by.values()) if by else 0.0), len(by)


def main():
    d = load_all()
    px, worst15, worstday, gaps = {}, {}, {}, {}
    for s in SYMBOLS:
        b = d[s]
        ks = [k for k in range(1, b.n) if b.ts[k].year >= 2023]
        cl = [b.c[k] for k in ks]
        px[s] = {"min": min(cl), "max": max(cl), "mean": sum(cl) / len(cl)}
        w = (0.0, None)
        for k in ks:
            pc = b.c[k - 1]
            m = max((pc - b.l[k]) / pc, (b.h[k] - pc) / pc)
            if m > w[0]:
                w = (m, b.ts_str[k])
        worst15[s] = {"pct": 100 * w[0], "bar": w[1]}
        last = {}
        for k in ks:
            last[b.ts[k].date()] = b.c[k]
        dd = sorted(last)
        wd = max((abs(last[dd[i]] / last[dd[i - 1]] - 1), dd[i].isoformat()) for i in range(1, len(dd)))
        worstday[s] = {"pct": 100 * wd[0], "date": wd[1]}
        # INFORMATIONAL (added after the first run; criteria C1-C4 unchanged): pure open-vs-previous-close gaps, the part of
        # a move that a resting stop cannot cut (stops fill at the gapped open). Weekend gaps included.
        gp = max(((abs(b.o[k] - b.c[k - 1]) / b.c[k - 1]), b.ts_str[k]) for k in ks)
        gaps[s] = {"pct": 100 * gp[0], "bar": gp[1]}
    w15 = max(v["pct"] for v in worst15.values()) / 100
    baskets = {}
    for sid in ("S003", "S007", "S011"):
        baskets[sid] = basket_notionals(d, os.path.join(OUT, "signals", f"{sid}.csv"))
    baskets["S008R"] = basket_notionals(d, os.path.join(OUT, "v8", "signals", "S008R.csv"), "basket_id")
    max_basket = max(v[0] for v in baskets.values())
    rows, verdict = [], {}
    for name, cap in SCEN:
        single = {s: 10 * px[s]["max"] * 100 <= cap for s in SYMBOLS}   # 0.01 lot = 1,000 units
        c1 = all(single.values()) and max_basket <= cap
        g2 = w15 * cap; c2 = g2 <= DAILY_STOP
        g5 = 0.05 * cap; c3 = g5 <= FIRM_MAX
        m30 = cap / 30; c4 = m30 <= 0.20 * EQUITY
        verdict[name] = {"C1": c1, "C2": c2, "C3": c3, "C4": c4}
        rows.append([name, f"{cap:.0f}", f"{cap / EQUITY:.1f}x", f"{cap / 100:.2f}", f"{100 * cap / 100 / EQUITY:.1f}%",
                     f"{cap / 30:.2f}", f"{100 * cap / 30 / EQUITY:.1f}%",
                     ";".join(f"{s}:{'yes' if v else 'NO'}" for s, v in single.items()),
                     f"{max_basket:.0f}", "yes" if max_basket <= cap else "NO",
                     int(cap // (10 * px["AUDUSD"]["mean"] * 100)),
                     f"{0.01 * cap:.2f}", f"{0.02 * cap:.2f}", f"{g5:.2f}", f"{g2:.2f}",
                     "PASS" if c1 else "FAIL", "PASS" if c2 else "FAIL", "PASS" if c3 else "FAIL", "PASS" if c4 else "FAIL"])
    passing = [n for n, c in SCEN if all(verdict[n].values())]
    if passing:
        rec = passing[-1]
    else:
        alt = [n for n, c in SCEN if verdict[n]["C2"] and verdict[n]["C3"] and verdict[n]["C4"]]
        rec = alt[-1] if alt else "none"
    for r in rows:
        r.append("RECOMMENDED" if r[0] == rec else "not recommended")
    hdr = ["scenario", "aggregate_gross_notional_cap_usd", "gross_leverage_vs_5000_equity", "margin_at_full_cap_1to100_usd",
           "margin_pct_equity_1to100", "margin_at_full_cap_1to30_usd", "margin_pct_equity_1to30",
           "single_0.01_position_fits_at_2023_24_max_price", "largest_mandatory_basket_notional_0.01_usd", "largest_basket_fits",
           "max_simultaneous_0.01_AUDUSD_positions", "loss_1pct_shock_full_cap_usd", "loss_2pct_shock_full_cap_usd",
           "loss_5pct_shock_full_cap_usd", f"loss_worst_observed_15min_move_{100 * w15:.2f}pct_full_cap_usd",
           "C1_execution", "C2_observed_gap_within_50_daily_stop", "C3_5pct_shock_within_400_firm_max_loss",
           "C4_margin_1to30_within_20pct", "policy_recommendation"]
    with open(os.path.join(OUT, "RISK_POLICY_SCENARIOS.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(hdr); w.writerows(rows)
        w.writerow([])
        w.writerow(["# common to all scenarios: per-trade cash stop-risk <= $12.50 incl. modelled spread, slippage, commission and a 5-pip gap "
                    "allowance; aggregate simultaneous stop-risk <= $25 (no diversification credit); internal daily loss stop $50 and overall "
                    "stop $150 on floating equity; 0.01-lot minimum and 0.01 step (provisional); REJECT_ALL_ON_CONFLICT allocation"])
    # binding-constraint table: which limit binds first for RISK_BUDGET sizing, by stop distance
    bt = []
    for s in SYMBOLS:
        c = BASE.spread_pips[s] + BASE.entry_slip_pips + BASE.stop_slip_pips + 5.0
        for stop in (10, 20, 30, 50, 80, 113):
            r001 = 0.10 * (stop + c) + BASE.commission_usd_rt
            m = int(12.50 // r001)
            n001 = 10 * px[s]["mean"] * 100
            row = [s, stop, f"{r001:.2f}", m, f"{m * n001:.0f}"]
            for name, cap in SCEN:
                if m < 1:
                    row.append("blocked: risk > $12.50 at 0.01")
                elif n001 > cap:
                    row.append("blocked: 0.01 lot > ceiling")
                else:
                    mm = min(m, int(cap // n001))
                    row.append(f"{0.01 * mm:.2f} lot ({'risk budget' if mm == m else 'notional ceiling'} binds)")
            bt.append(row)
    with open(os.path.join(OUT, "v8", "BINDING_CONSTRAINT_TABLE.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["pair", "stop_pips", "risk_per_0.01_lot_usd_BASE", "max_lots_x100_by_12.50_budget", "notional_at_that_size_usd",
                    "P0_size", "P1_size", "P2_size"])
        w.writerows(bt)
    nums = {"prices_2023_24": px, "worst_adverse_15min_move": worst15, "worst_daily_close_move": worstday,
            "INFO_post_first_run_worst_open_gap_vs_prev_close": gaps,
            "mandatory_basket_notional_0.01_max_min_count": baskets, "verdict": verdict, "recommended": rec,
            "agg_stop_risk_cap_justification": {"two_full_trades": 2 * 12.50, "pct_equity": 100 * AGG_RISK / EQUITY,
                                                "all_open_stop_out_with_100pct_overshoot": 2 * AGG_RISK, "vs_daily_stop": DAILY_STOP,
                                                "firm_funded_3pct_rule_usd": 0.03 * EQUITY, "firm_daily_4pct_usd": FIRM_DAILY}}
    json.dump(nums, open(os.path.join(OUT, "v8", "scenario_numbers.json"), "w"), indent=1)
    print(json.dumps(nums, indent=1))
    for r in rows:
        print(r)


if __name__ == "__main__":
    main()
