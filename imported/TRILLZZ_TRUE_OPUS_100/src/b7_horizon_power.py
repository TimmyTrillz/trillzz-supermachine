"""Batch 7: horizon-versus-cost power arithmetic for ranking next hypotheses (unconditional magnitudes only).

For holding horizons of 1 hour, 1 day, 1 week and 1 month, compute the RMS return (pips) and the number of
non-overlapping observations available, then the minimum detectable NET edge (t = 2.5, 80% power) and the ratio of the
BASE round-trip cost to the return sd. No signal is used, so nothing is peeked at.
Sources: project M15 candles 2023-24 (1 h, 1 day) and Fed H.10 noon rates 1999-01..2022-09 (public domain; outputs/v9).
Writes outputs/b7/horizon_power.json.
"""
import csv
import json
import math
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT, load_all, PIP

B7 = os.path.join(ROOT, "outputs", "b7")
SYM = ("AUDUSD", "EURUSD", "GBPUSD", "NZDUSD")
COST = {"AUDUSD": 3.05, "EURUSD": 2.2, "GBPUSD": 2.9, "NZDUSD": 3.05}     # batch-6 BASE fix-hour costs (liquid hours)


def rms(v):
    return math.sqrt(sum(x * x for x in v) / len(v))


def main():
    d = load_all(); h10 = list(csv.DictReader(open(os.path.join(ROOT, "outputs", "v9", "FX_H10_DAILY.csv"))))
    res = {}
    for s in SYM:
        b = d[s]
        idx = {t: i for i, t in enumerate(b.ts)}
        hr = []                                   # every clock hour whose four M15 bars all exist (time-aligned, not index-stepped)
        for i, t in enumerate(b.ts):
            if t.year >= 2023 and t.minute == 0:
                j = idx.get(t.replace(minute=45))
                if j is not None and j == i + 3:
                    hr.append((b.c[j] - b.o[i]) / PIP)
        day = {}
        for t, c in zip(b.ts, b.c):
            if t.year >= 2023:
                day[t.date()] = c
        dk = sorted(day); dr = [(day[k2] - day[k1]) / PIP for k1, k2 in zip(dk, dk[1:])]
        px = [(datetime.fromisoformat(r["date"]), float(r[s])) for r in h10 if r[s] not in ("", "ND")]
        wk = {}; mo = {}
        for t, v in px:
            wk[t.isocalendar()[:2]] = v; mo[(t.year, t.month)] = v
        wv = [wk[k] for k in sorted(wk)]; mv = [mo[k] for k in sorted(mo)]
        wr = [(b2 - a2) / PIP for a2, b2 in zip(wv, wv[1:])]; mr = [(b2 - a2) / PIP for a2, b2 in zip(mv, mv[1:])]
        out = {}
        for name, v, n_obs, note in (("1h (2023-24 candles, every hour)", hr, None, "hourly, but only a few hours/day carry any hypothesis"),
                                     ("1 day (2023-24 candles)", dr, None, ""), ("1 week (H.10 1999-2022)", wr, None, ""),
                                     ("1 month (H.10 1999-2022)", mr, None, "")):
            r = rms(v); n = len(v); c = COST[s]
            out[name] = {"rms_pips": r, "obs": n, "cost_over_sd": c / r,
                         "MDE_net_pips_all_obs": 3.34 * r / math.sqrt(n), "MDE_over_sd": 3.34 / math.sqrt(n),
                         "required_gross_sharpe_per_trade": (3.34 * r / math.sqrt(n) + c) / r}
        res[s] = out
    json.dump(res, open(os.path.join(B7, "horizon_power.json"), "w"), indent=1)
    for s in res:
        for k, v in res[s].items():
            print(s, k, {kk: round(vv, 3) for kk, vv in v.items()})


if __name__ == "__main__":
    main()
