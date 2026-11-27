"""Final test S-MT2 exactly as sealed in outputs/multi_trend/FN25_PREREGISTRATION.md (refuses on hash mismatch):
same S-MT1 signal on a $25k FundedNext-sized research policy with real demo swaps. One shot."""
import csv
import hashlib
import json
import math
import os
import sys
from datetime import timedelta
from statistics import NormalDist

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import multi_trend as mt
import multi_trend_run as mtr

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "outputs", "multi_trend")
PRE, SEAL = os.path.join(OUT, "FN25_PREREGISTRATION.md"), os.path.join(OUT, "FN25_SEAL_SHA256.txt")
BAL = 25000.0
POLICY = {"name": "FN25_RESEARCH", "per_trade": 187.5, "aggregate": 750.0, "daily": 750.0, "overall": 1750.0,
          "notional_cap": 100000.0, "max_open_positions": 4, "min_reward_risk": 3.0, "min_hold_bars": 480}
SPREAD_OVR = {"XAUUSD": 2.92, "XAGUSD": 0.035, "US500": 0.8, "US30": 3.0, "DE40": 2.0}
# (long, short, unit, point, contract, triple_weekday, ccy)
SWAP = {"XAUUSD": (-12.6, -4.6, "points", 0.01, 100, 2, "USD"), "XAGUSD": (-2.3, 0.2, "points", 0.001, 5000, 2, "USD"),
        "US500": (-0.31, -0.26, "ccy", None, None, 4, "USD"), "US30": (-2.21, -1.99, "ccy", None, None, 4, "USD"),
        "DE40": (-0.70, -1.12, "ccy", None, None, 4, "EUR")}


def check_seal():
    h = hashlib.sha256(open(PRE, "rb").read()).hexdigest()
    if h not in open(SEAL, encoding="utf-8").read():
        raise SystemExit("preregistration hash mismatch")
    return h


def charges(d0, d1, triple):
    n, x = 0, d0
    while x < d1:
        if x.weekday() < 5:
            n += 3 if x.weekday() == triple else 1
        x += timedelta(days=1)
    return n


def carry_fn(s, ps, d0, t, b, upu, fxl):
    lo, sh, unit, point, contract, triple, ccy = SWAP[s]
    v = lo if ps["dir"] > 0 else sh
    debit = max(0.0, -v)
    n = charges(d0, t.date(), triple)
    if unit == "points":
        return n * debit * point * contract * ps["lots"]
    return n * debit * ps["lots"] * mt.fx_to_usd(ccy, t, fxl)


def spread_fn(s, price):
    return SPREAD_OVR.get(s) or mt.spread_price(s, price)


def challenge_stats(curve, trades):
    pts = [(t["exit_time"][:7], 0.0) for t in []]
    eq_by_time = []
    e = 0.0
    for t in sorted(trades, key=lambda z: z["exit_time"]):
        e += t["net_usd"]
        eq_by_time.append((t["exit_time"], e))
    out = {"pass": 0, "fail": 0, "neither": 0, "months_to_pass": []}
    for y in range(2011, 2024):
        for m in range(1, 13):
            key = f"{y}.{m:02d}"
            base = 0.0
            for tm, ev in eq_by_time:
                if tm < key:
                    base = ev
            res = None
            for tm, ev in eq_by_time:
                if tm < key:
                    continue
                if ev - base >= 2000:
                    res = ("pass", tm)
                    break
                if ev - base <= -2000:
                    res = ("fail", tm)
                    break
            if res is None:
                out["neither"] += 1
            else:
                out[res[0]] += 1
                if res[0] == "pass":
                    ty, tmn = int(res[1][:4]), int(res[1][5:7])
                    out["months_to_pass"].append((ty - y) * 12 + tmn - m)
    mp = sorted(out["months_to_pass"])
    out["median_months_to_pass"] = mp[len(mp) // 2] if mp else None
    out["start_months"] = out["pass"] + out["fail"] + out["neither"]
    del out["months_to_pass"]
    return out


def main():
    seal = check_seal()
    sp = mt.specs()
    bars = {s: mt.load_bars(s) for s in mtr.UNIVERSE}
    g = mtr.gate(bars, sp)
    n_eff4 = g["weeks"] * 4 / (1 + 3 * g["mean_abs_corr"])
    s_req4 = g["K"] / math.sqrt(n_eff4) + g["mean_cost_over_rms"]
    trades, events, shutdown = mt.simulate(bars, sp, POLICY, risk=POLICY["per_trade"], top_n=4, balance=BAL,
                                           carry_fn=carry_fn, spread_fn=spread_fn)
    net = [t["net_usd"] for t in trades]
    by_year = {str(y): 0.0 for y in range(2011, 2025)}
    by_sym = {}
    for t in trades:
        by_year[t["exit_time"][:4]] += t["net_usd"]
        by_sym[t["symbol"]] = by_sym.get(t["symbol"], 0) + t["net_usd"]
    eq, peak, mdd, curve = 0.0, 0.0, 0.0, []
    for t in sorted(trades, key=lambda z: z["exit_time"]):
        eq += t["net_usd"]
        peak = max(peak, eq)
        mdd = min(mdd, eq - peak)
        curve.append((t["exit_time"][:10].replace(".", "-"), round(eq, 2)))
    yrs_pos = sum(1 for v in by_year.values() if v > 0)
    ev = {}
    for e in events:
        k = e["event"] + (":" + e["reason"] if "reason" in e else "")
        ev[k] = ev.get(k, 0) + 1
    reasons = {}
    for t in trades:
        reasons[t["reason"]] = reasons.get(t["reason"], 0) + 1
    W = {"W1_no_shutdown": shutdown is None, "W2_net_positive": sum(net) > 0, "W3_9_of_14_years": yrs_pos >= 9,
         "W4_avg_4pct_per_year": sum(net) / 14 >= 1000}
    ch = challenge_stats(curve, trades)
    res = {"preregistration_sha256": seal, "S_req_breadth4": s_req4, "N_eff4": n_eff4, "trades": len(trades),
           "wins": sum(1 for v in net if v > 0), "net_usd": round(sum(net), 2), "net_pct_per_year": round(sum(net) / 14 / BAL * 100, 2),
           "gross_usd": round(sum(t["gross_usd"] for t in trades), 2), "carry_usd": round(sum(t["carry_usd"] for t in trades), 2),
           "max_drawdown_usd": round(mdd, 2), "years_positive": yrs_pos, "by_year": {k: round(v, 2) for k, v in by_year.items()},
           "by_symbol": {k: round(v, 2) for k, v in sorted(by_sym.items(), key=lambda z: -z[1])}, "exit_reasons": reasons,
           "events": ev, "limit_events": [e for e in events if e["event"] in ("DAILY_LIMIT", "OVERALL_SHUTDOWN")],
           "shutdown": shutdown.strftime("%Y.%m.%d %H:%M") if shutdown else None, "challenge_phase1_by_start_month": ch,
           "W": W, "WIN": all(W.values())}
    json.dump(res, open(os.path.join(OUT, "fn25_result.json"), "w", encoding="utf-8"), indent=1)
    with open(os.path.join(OUT, "fn25_trades.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(trades[0]))
        w.writeheader()
        w.writerows(trades)
    lab = {k: res[k] for k in ("trades", "wins", "net_usd", "gross_usd", "carry_usd", "max_drawdown_usd", "years_positive",
                               "by_year", "by_symbol", "shutdown", "W", "WIN", "net_pct_per_year", "challenge_phase1_by_start_month")}
    lab["S_req"] = s_req4
    lab["curve"] = curve
    lab["trades_list"] = [{k: t[k] for k in ("symbol", "dir", "entry_time", "exit_time", "reason", "net_usd")} for t in trades]
    json.dump(lab, open(os.path.join(OUT, "fn25_lab_section.json"), "w", encoding="utf-8"))
    print(json.dumps({k: v for k, v in res.items()}, indent=1)[:4000])


if __name__ == "__main__":
    main()
