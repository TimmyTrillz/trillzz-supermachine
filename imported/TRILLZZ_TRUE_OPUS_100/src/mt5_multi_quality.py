"""Quality checks for the expanded universe (USDJPY, USDCHF, USDCAD, EURGBP) from MetaQuotes-Demo.

* Pip size per symbol (JPY-quoted: 0.01), precision (digits) check, chronology, duplicates, OHLC, gaps, jumps, spread field.
* Triangular consistency: EURGBP close vs EURUSD close / GBPUSD close at identical server timestamps (basis points).
  Same server, so this tests quote staleness/alignment rather than the clock.
* Weekend edges per year (clock convention; 2015+ expected Fri 23:45 / 22:45 in US-EU mismatch weeks).
* Pilot ticks: bid/ask coverage and spreads (pips, symbol-specific pip size).
No other provider is available for these symbols (HistData downloads are not authorised for them).
Usage: python -I src/mt5_multi_quality.py [pilot|full]; writes outputs/mt5/multi_quality_<mode>.json
"""
import csv
import glob
import json
import os
import sys
from collections import Counter
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT
from fxlab.currency import pip_size
from mt5_pilot_quality import read_rates, q, CUTOFF

NEW = ("USDJPY", "USDCHF", "USDCAD", "EURGBP")
BASE = os.path.join(ROOT, "external_data", "mt5_demo")


def check(sym, rows):
    pip = pip_size(sym)
    ts = [r[0] for r in rows]
    gaps = [(a, b) for a, b in zip(ts, ts[1:]) if b - a > timedelta(minutes=15)]
    intra = [(a, b) for a, b in gaps if b - a < timedelta(hours=40)]
    wk = [(a, b) for a, b in gaps if b - a >= timedelta(hours=40)]
    sp = [r[6] for r in rows]
    jumps = [abs(b[1] - a[4]) / pip for a, b in zip(rows, rows[1:]) if b[0] - a[0] == timedelta(minutes=15)]
    stale = sum(1 for r in rows if r[2] == r[3] and r[5] <= 1)            # flat bar with <= 1 tick
    return {"bars": len(rows), "post_cutoff": sum(1 for t in ts if t >= CUTOFF), "duplicates": len(ts) - len(set(ts)),
            "non_increasing": sum(1 for a, b in zip(ts, ts[1:]) if b <= a), "off_grid": sum(1 for t in ts if t.minute % 15),
            "ohlc_violations": sum(1 for _, o, h, l, c, *_ in rows if not (l <= min(o, c) + 1e-9 and h + 1e-9 >= max(o, c))),
            "intraweek_missing_bars": int(sum((b - a) / timedelta(minutes=15) - 1 for a, b in intra)),
            "fri_last": dict(Counter(a.strftime("%a %H:%M") for a, _ in wk).most_common(3)),
            "stale_flat_bars": stale, "spread_points_median": q(sp, .5), "spread_zero_share": sum(1 for x in sp if x == 0) / max(1, len(sp)),
            "spread_pips_median": (q(sp, .5) or 0) / 10.0,                       # 10 points per pip for 3- and 5-digit quotes
            "jumps_over_20pips": sum(1 for j in jumps if j > 20), "pip_size": pip,
            "price_decimals_max": max(len(str(r[4]).split(".")[1]) if "." in str(r[4]) else 0 for r in rows)}


def triangular(mode):
    """EURGBP vs EURUSD/GBPUSD at identical timestamps (bp of price)."""
    out = {}
    pattern = "rates_{s}_M15_*.csv" if mode == "pilot" else "{s}_M15_*.csv"
    sub = "pilot" if mode == "pilot" else "hist"
    files = sorted(glob.glob(os.path.join(BASE, sub, pattern.format(s="EURGBP"))))
    for f in files:
        tag = os.path.basename(f).replace("EURGBP", "{}")
        def load(s):
            p = os.path.join(BASE, sub, tag.format(s))
            return {r[0]: r[4] for r in read_rates(p)} if os.path.exists(p) else {}
        eg, eu, gu = load("EURGBP"), load("EURUSD"), load("GBPUSD")
        d = [abs(eg[t] - eu[t] / gu[t]) / eg[t] * 1e4 for t in eg if t in eu and t in gu]
        if d:
            out[os.path.basename(f)] = {"n": len(d), "median_bp": q(d, .5), "p99_bp": q(d, .99), "max_bp": max(d)}
    return out


def main(mode="pilot"):
    res = {"mode": mode, "files": {}, "triangular_EURGBP": triangular(mode), "ticks": {}}
    sub = "pilot" if mode == "pilot" else "hist"
    for s in NEW:
        for f in sorted(glob.glob(os.path.join(BASE, sub, (f"rates_{s}_M15_*.csv" if mode == "pilot" else f"{s}_M15_*.csv")))):
            rows = read_rates(f)
            if rows:
                c = check(s, rows)
                res["files"][os.path.basename(f)] = c
    if mode == "pilot":
        for f in sorted(glob.glob(os.path.join(BASE, "pilot", "ticks_*.csv"))):
            s = os.path.basename(f).split("_")[1]
            if s not in NEW:
                continue
            pip = pip_size(s); n = both = zero = 0; sp = []
            for r in csv.DictReader(open(f)):
                n += 1; b, a = float(r["bid"]), float(r["ask"])
                if b > 0 and a > 0:
                    both += 1; d = (a - b) / pip; sp.append(d); zero += d <= 0
            res["ticks"][os.path.basename(f)] = {"ticks": n, "with_bid_and_ask": both, "zero_spread": zero,
                                                 "spread_pips_median": q(sp, .5), "spread_pips_p90": q(sp, .9), "spread_pips_p99": q(sp, .99)}
    json.dump(res, open(os.path.join(ROOT, "outputs", "mt5", f"multi_quality_{mode}.json"), "w"), indent=1, default=str)
    return res


if __name__ == "__main__":
    r = main(sys.argv[1] if len(sys.argv) > 1 else "pilot")
    for k, v in r["files"].items():
        print(k, {x: v[x] for x in ("bars", "post_cutoff", "duplicates", "ohlc_violations", "intraweek_missing_bars", "stale_flat_bars", "spread_pips_median", "spread_zero_share", "jumps_over_20pips", "price_decimals_max")})
    print("triangular", r["triangular_EURGBP"])
    print("ticks", r["ticks"])
