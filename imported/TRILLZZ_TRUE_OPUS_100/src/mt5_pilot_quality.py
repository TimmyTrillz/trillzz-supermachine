"""Validate the MT5 demo-server PILOT export (TRILLZZ_HistoryPilot) before any full export.

Checks per file: chronology, duplicates, OHLC integrity, 15-minute grid, intraweek missing bars, weekend gaps, spread field
(points; zeros; extremes), abnormal jumps. Clock: per-day best whole-hour shift of MT5 server time against UTC, measured
against (a) the authorised HistData bid bars (HISTDATA_V12 convention, outputs/v12/ticks_v12/BIDASK_M15_SAMPLE) and
(b) the project's development candles (broker UTC+2/+3), for overlapping months.
Ticks: quote coverage (bid and ask present), spread distribution vs HistData for the same week.
Bars' 'spread' is MqlRates.spread: a stored bar-level value, NOT an execution tape.
Writes outputs/mt5/pilot_quality.json. Prices after 2024-12-31 are rejected if present (none should be).
"""
import csv
import glob
import json
import math
import os
import sys
from collections import defaultdict
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT, load_all
from fxlab import tz

PILOT = os.path.join(ROOT, "external_data", "mt5_demo", "pilot")
OUT = os.path.join(ROOT, "outputs", "mt5")
CUTOFF = datetime(2025, 1, 1)
PIP = 0.0001


def q(v, p):
    v = sorted(v)
    if not v:
        return None
    k = (len(v) - 1) * p; f = int(k); c = min(f + 1, len(v) - 1)
    return v[f] + (v[c] - v[f]) * (k - f)


def read_rates(path):
    rows = []
    for r in csv.DictReader(open(path)):
        t = datetime.strptime(r["server_time"], "%Y.%m.%d %H:%M")
        rows.append((t, float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"]), int(r["tick_volume"]), int(r["spread_points"])))
    return rows


def check_rates(rows):
    res = {"bars": len(rows), "post_cutoff": sum(1 for r in rows if r[0] >= CUTOFF)}
    ts = [r[0] for r in rows]
    res["non_increasing"] = sum(1 for a, b in zip(ts, ts[1:]) if b <= a)
    res["duplicates"] = len(ts) - len(set(ts))
    res["off_grid"] = sum(1 for t in ts if t.minute % 15 or t.second)
    res["ohlc_violations"] = sum(1 for _, o, h, l, c, *_ in rows if not (l <= min(o, c) + 1e-9 and h + 1e-9 >= max(o, c) and l <= h))
    gaps = [(a, b) for a, b in zip(ts, ts[1:]) if (b - a) > timedelta(minutes=15)]
    weekend = [(a, b) for a, b in gaps if (b - a) >= timedelta(hours=40)]
    intraweek = [(a, b) for a, b in gaps if (b - a) < timedelta(hours=40)]
    res["weekend_gaps"] = len(weekend)
    res["intraweek_gaps"] = len(intraweek)
    res["intraweek_missing_bars"] = int(sum((b - a) / timedelta(minutes=15) - 1 for a, b in intraweek))
    res["intraweek_gap_examples"] = [(a.isoformat(), b.isoformat()) for a, b in intraweek[:5]]
    res["first_bar_after_weekend_server_time"] = sorted({b.strftime("%a %H:%M") for _, b in weekend})
    res["last_bar_before_weekend_server_time"] = sorted({a.strftime("%a %H:%M") for a, _ in weekend})
    sp = [r[6] for r in rows]
    res["spread_points_median"] = q(sp, .5); res["spread_points_p90"] = q(sp, .9); res["spread_points_max"] = max(sp)
    res["spread_zero_share"] = sum(1 for x in sp if x == 0) / len(sp)
    res["spread_pips_median"] = res["spread_points_median"] / 10.0
    jumps = [abs(b[1] - a[4]) / PIP for a, b in zip(rows, rows[1:]) if (b[0] - a[0]) == timedelta(minutes=15)]
    res["open_vs_prev_close_jump_over_20pips"] = sum(1 for j in jumps if j > 20)
    res["bar_range_p99_pips"] = q([(r[2] - r[3]) / PIP for r in rows], .99)
    return res


def best_shift_per_day(mt5_rows, ref_close_by_utc):
    """For each server-calendar day: whole-hour k (UTC = server - k) minimising median |close diff| (pips) vs reference."""
    byday = defaultdict(list)
    for t, o, h, l, c, *_ in mt5_rows:
        byday[t.date()].append((t, c))
    out = []
    for d, items in sorted(byday.items()):
        errs = {}
        for k in range(0, 5):
            diffs = sorted(abs(c - ref_close_by_utc[t - timedelta(hours=k)]) / PIP for t, c in items if (t - timedelta(hours=k)) in ref_close_by_utc)
            if len(diffs) >= 20:
                errs[k] = (diffs[len(diffs) // 2], len(diffs))
        if len(errs) >= 2:
            best = min(errs, key=lambda k: errs[k][0])
            second = min(v[0] for kk, v in errs.items() if kk != best)
            out.append({"day": d.isoformat(), "best_utc_offset_h": best, "median_absdiff_pips": errs[best][0], "n": errs[best][1],
                        "decisiveness": second / max(errs[best][0], 0.05)})
    return out


def eu_dst_offset(day):
    a, b = tz._eu_bounds(day.year)
    noon = datetime(day.year, day.month, day.day, 12)
    return 3 if a <= noon < b else 2


def main():
    os.makedirs(OUT, exist_ok=True)
    res = {"files": {}, "clock_vs_histdata": {}, "clock_vs_project": {}, "ticks": {}}
    d = load_all()
    proj_utc = {}
    for s in d:
        proj_utc[s] = {tz.to_utc(t): c for t, c in zip(d[s].ts, d[s].c)}
    hist_utc = defaultdict(dict)
    for p in glob.glob(os.path.join(ROOT, "outputs", "v12", "ticks_v12", "BIDASK_M15_SAMPLE", "*_BIDASK_M15_broker.csv")):
        sym = os.path.basename(p).split("_")[0]
        for r in csv.DictReader(open(p)):
            bt = datetime.strptime(r["broker_time"], "%Y.%m.%d %H:%M:%S")
            hist_utc[sym][tz.to_utc(bt)] = float(r["bid_c"])
    for p in sorted(glob.glob(os.path.join(PILOT, "rates_*_M15_*.csv"))):
        name = os.path.basename(p); sym = name.split("_")[1]
        rows = read_rates(p)
        if not rows:
            res["files"][name] = {"bars": 0}
            continue
        res["files"][name] = check_rates(rows)
        for label, ref, store in (("histdata", hist_utc[sym], res["clock_vs_histdata"]), ("project", proj_utc[sym], res["clock_vs_project"])):
            days = best_shift_per_day(rows, ref)
            if days:
                agree = sum(1 for x in days if x["best_utc_offset_h"] == eu_dst_offset(datetime.fromisoformat(x["day"])))
                store[name] = {"days": len(days), "agree_with_EU_DST_UTC+2/+3": agree, "median_absdiff_pips": q([x["median_absdiff_pips"] for x in days], .5),
                               "min_decisiveness": min(x["decisiveness"] for x in days),
                               "disagreeing_days": [x for x in days if x["best_utc_offset_h"] != eu_dst_offset(datetime.fromisoformat(x["day"]))][:5]}
    for p in sorted(glob.glob(os.path.join(PILOT, "ticks_*.csv"))):
        name = os.path.basename(p)
        n = both = 0; sp = []; last_t = None; nonmono = 0; post = 0
        for r in csv.DictReader(open(p)):
            n += 1; t = int(r["time_msc_server"])
            if last_t is not None and t < last_t:
                nonmono += 1
            last_t = t
            if datetime(1970, 1, 1) + timedelta(milliseconds=t) >= CUTOFF:
                post += 1
            b, a = float(r["bid"]), float(r["ask"])
            if b > 0 and a > 0:
                both += 1; sp.append((a - b) / PIP)
        res["ticks"][name] = {"ticks": n, "with_bid_and_ask": both, "non_monotonic": nonmono, "post_cutoff": post,
                              "spread_pips_median": q(sp, .5), "spread_pips_p90": q(sp, .9), "spread_pips_p99": q(sp, .99), "zero_or_negative_spread": sum(1 for x in sp if x <= 0)}
    json.dump(res, open(os.path.join(OUT, "pilot_quality.json"), "w"), indent=1, default=str)
    return res


if __name__ == "__main__":
    r = main()
    for k, v in r["files"].items():
        print(k, {x: v.get(x) for x in ("bars", "post_cutoff", "duplicates", "ohlc_violations", "intraweek_missing_bars", "spread_points_median", "spread_zero_share")})
    print("clock vs histdata", {k: (v["days"], v["agree_with_EU_DST_UTC+2/+3"], v["median_absdiff_pips"]) for k, v in r["clock_vs_histdata"].items()})
    print("clock vs project", {k: (v["days"], v["agree_with_EU_DST_UTC+2/+3"], v["median_absdiff_pips"]) for k, v in r["clock_vs_project"].items()})
    print("ticks", r["ticks"])
