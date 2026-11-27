"""Gate X1 (Tokyo-fix USD demand in USDJPY) exactly as frozen in outputs/mt5/EXPANDED_GATES_PREREGISTRATION.md
(sealed 8134f2b8...; refuses on hash mismatch).

Unconditional quantities only: count of weekday windows, RMS of the 00:00->01:00 UTC window return, costs.
No signal is combined with a future return; the window MEAN is deliberately not computed or written.
Data: MetaQuotes-Demo USDJPY M15 bid bars, external_data/mt5_demo/hist, 2015-2024 only (clock resolved from 2015).
Costs (frozen): spread 1.0 pip, slippage 0.3 pip per side, commission $7/lot/side = $0.14 per 0.01-lot round trip,
converted to USDJPY pips at each event's OWN historical price (0.01 lot = 1,000 USD; 1 pip = 10 JPY = 10/P USD).
Multiple testing (frozen): K = 3.72 (alpha 0.05/25 one-sided, 80% power). Pass: K*RMS/sqrt(N) + cost <= 0.15*RMS.
Writes outputs/mt5/expanded_gates_x1.json.
"""
import csv
import hashlib
import json
import math
import os
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT
from fxlab import tz
from mt5_pilot_quality import read_rates, q

PRE = os.path.join(ROOT, "outputs", "mt5", "EXPANDED_GATES_PREREGISTRATION.md")
SEAL = os.path.join(ROOT, "outputs", "mt5", "EXPANDED_GATES_SEAL_SHA256.txt")
PIP = 0.01
SPREAD, SLIP2, COMM_USD_001 = 1.0, 0.6, 0.14
K, CEIL = 3.72, 0.15


def check_seal():
    h = hashlib.sha256(open(PRE, "rb").read()).hexdigest()
    if h not in open(SEAL).read():
        raise SystemExit("preregistration hash mismatch")
    return h


def commission_pips(price):
    return COMM_USD_001 / (1000 * PIP / price)          # USD per pip for 0.01 lot = 10 JPY / price


def windows(rows):
    """(open of 00:00 UTC bar, close of 00:45 UTC bar) per weekday 2015-2024, same bar logic as G2."""
    idx = {r[0]: r for r in rows}; out = []
    d = datetime(2015, 1, 1)
    while d.year <= 2024:
        if d.weekday() < 5:
            s0 = d + timedelta(hours=tz.broker_offset_hours(d + timedelta(hours=2)))
            a, z = idx.get(s0), idx.get(s0 + timedelta(minutes=45))
            if a and z:
                out.append((a[1], z[4]))
        d += timedelta(days=1)
    return out


def x1(rows):
    w = windows(rows)
    n = len(w)
    r = math.sqrt(sum(((z - a) / PIP) ** 2 for a, z in w) / n)
    comm = sum(commission_pips(a) for a, _ in w) / n
    cost = SPREAD + SLIP2 + comm
    mde = K * r / math.sqrt(n)
    return {"days": n, "rms_pips": r, "cost_pips": cost, "cost_parts": {"spread": SPREAD, "slippage_2_sides": SLIP2, "commission_mean": comm},
            "MDE_net_pips": mde, "required_gross_pips": mde + cost, "ceiling_0.15_rms_pips": CEIL * r,
            "required_per_trade_sharpe": (mde + cost) / r, "cost_alone_over_ceiling": cost > CEIL * r, "PASS": mde + cost <= CEIL * r}


def tick_info():
    """Information only (frozen: not used to cut costs): pilot tick spread inside the 00:00-01:00 UTC window."""
    p = os.path.join(ROOT, "external_data", "mt5_demo", "pilot", "ticks_USDJPY_20240513.csv")
    if not os.path.exists(p):
        return None
    sp = []
    for r in csv.DictReader(open(p)):
        t = datetime(1970, 1, 1) + timedelta(milliseconds=int(r["time_msc_server"]))
        u = t - timedelta(hours=tz.broker_offset_hours(t))
        if u.hour == 0 and u.weekday() < 5:
            b, a = float(r["bid"]), float(r["ask"])
            if b > 0 and a > 0:
                sp.append((a - b) / PIP)
    return {"sample": "2024-05-13..17 pilot ticks", "ticks_in_window": len(sp), "spread_pips_median": q(sp, .5), "spread_pips_p90": q(sp, .9)} if sp else None


def main():
    seal = check_seal()
    rows = []
    for y in range(2015, 2025):
        rows += read_rates(os.path.join(ROOT, "external_data", "mt5_demo", "hist", f"USDJPY_M15_{y}.csv"))
    assert rows and max(r[0] for r in rows) < datetime(2025, 1, 1)
    res = {"preregistration_sha256": seal, "X1_tokyo_fix_USDJPY": x1(rows), "pilot_tick_spread_info_not_used": tick_info()}
    res["X1_tokyo_fix_USDJPY"]["verdict"] = "PASS" if res["X1_tokyo_fix_USDJPY"]["PASS"] else "FAIL"
    json.dump(res, open(os.path.join(ROOT, "outputs", "mt5", "expanded_gates_x1.json"), "w"), indent=1, default=str)
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
