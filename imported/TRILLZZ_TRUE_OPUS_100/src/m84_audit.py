"""Post-result AUDIT of M84 (diagnostic only; cannot change the sealed verdict, select parameters or rescue anything).
1 placebo: the same GBPUSD rule on every non-FOMC Tue/Wed/Thu 2010-2022, and on the same weekday one week earlier.
2 drift-adjusted test: how often do 103 randomly drawn placebo days match the FOMC-day total?
3 same rule on 2023-2024 (already-seen S011 development period, information only). Never reads 2025+."""
import csv
import json
import math
import os
import random
import sys
from datetime import date, datetime, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from fxlab.strategies.s011_fomc_short_usd import FOMC_DAYS, _broker_from_ny  # noqa: E402

OUT = os.path.join(ROOT, "outputs", "m84_fomc_recovery")
HIST = os.path.join(ROOT, "external_data", "mt5_demo", "hist")
COST = (0.35 + 0.40) * 0.10 + 0.14


def load():
    bars = []
    for y in range(2010, 2025):
        with open(os.path.join(HIST, f"GBPUSD_M15_{y}.csv"), newline="") as f:
            for r in csv.DictReader(f):
                t = r["server_time"]
                if t[:4] > "2024":
                    raise SystemExit("2025+ row: refusing")
                bars.append((datetime(int(t[:4]), int(t[5:7]), int(t[8:10]), int(t[11:13]), int(t[14:16])),
                             float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"])))
    return bars


def main():
    bars = load()
    idx = {b[0]: i for i, b in enumerate(bars)}
    daily = {}
    for t, o, h, l, c in bars:
        x = daily.setdefault(t.date(), [h, l, c])
        x[0], x[1], x[2] = max(x[0], h), min(x[1], l), c
    dd = sorted(daily)
    pos = {d: i for i, d in enumerate(dd)}
    tr = {dd[i]: max(daily[dd[i]][0] - daily[dd[i]][1], abs(daily[dd[i]][0] - daily[dd[i - 1]][2]),
                     abs(daily[dd[i]][1] - daily[dd[i - 1]][2])) for i in range(1, len(dd))}

    def gross(d):
        if d not in pos or pos[d] < 15:
            return None
        a, b = datetime(d.year, d.month, d.day, 2, 15), _broker_from_ny(d, 11, 45)
        if a not in idx or b not in idx:
            return None
        atr = sum(tr[x] for x in dd[pos[d] - 14:pos[d]]) / 14
        e = bars[idx[a]][1]
        stop, tgt = e - atr, e + 2 * atr
        for k in range(idx[a], idx[b]):
            _, o, h, l, _ = bars[k]
            if k > idx[a] and (o <= stop or o >= tgt):
                return 1000 * (o - e)
            if l <= stop:
                return 1000 * (stop - e)
            if h >= tgt:
                return 1000 * (tgt - e)
        return 1000 * (bars[idx[b]][1] - e)

    ev = [date.fromisoformat(r["statement_day"]) for r in csv.DictReader(open(os.path.join(OUT, "fomc_scheduled_2010_2022.csv")))]
    evs = set(ev)

    def summ(v):
        m = sum(v) / len(v)
        sd = math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1))
        return {"n": len(v), "gross": round(sum(v), 2), "net": round(sum(v) - COST * len(v), 2), "mean_gross": round(m, 3), "t": round(m / sd * math.sqrt(len(v)), 2)}

    f = [gross(d) for d in ev]
    assert None not in f and abs(sum(f) - 101.29) < 0.02, sum(x for x in f if x is not None)   # reproduces sealed result
    plc = [x for x in (gross(d) for d in dd if 2010 <= d.year <= 2022 and d.weekday() in (1, 2, 3) and d not in evs) if x is not None]
    wk = [x for x in (gross(d - timedelta(days=7)) for d in ev) if x is not None]
    rng = random.Random(20261127)
    N = 20000
    p_draw = sum(sum(rng.sample(plc, len(f))) >= sum(f) for _ in range(N)) / N
    seen = [x for x in (gross(d) for d in FOMC_DAYS) if x is not None]
    res = {"label": "DIAGNOSTIC AFTER RESULT - cannot change the sealed verdict", "fomc_2010_2022": summ(f),
           "placebo_all_other_TueWedThu": summ(plc), "placebo_one_week_before": summ(wk),
           "p_random_103_placebo_days_beat_fomc": p_draw, "seen_2023_2024_info_only": summ(seen),
           "halves": {"2010-2016": summ([x for d, x in zip(ev, f) if d.year <= 2016]), "2017-2022": summ([x for d, x in zip(ev, f) if d.year >= 2017])}}
    json.dump(res, open(os.path.join(OUT, "audit.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
