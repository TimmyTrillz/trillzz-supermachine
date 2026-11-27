"""Data validation for the four development CSVs (stdlib only). Writes outputs/data_checks/*.
Run: python outputs/code/validate_data.py   (from workspace root)"""
import csv, os, json, glob, collections
from datetime import datetime, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "outputs", "data_checks")
os.makedirs(OUT, exist_ok=True)
FMT = "%Y.%m.%d %H:%M:%S"
files = sorted(glob.glob(os.path.join(ROOT, "DATA", "*_M15_BID_DEV_ONLY.csv")))
summary = {"n_files": len(files), "pairs": {}}
gaps_rows = []
for f in files:
    sym = os.path.basename(f).split("_")[0]
    rows = list(csv.DictReader(open(f)))
    ts = [datetime.strptime(r["broker_time"], FMT) for r in rows]
    issues = collections.Counter()
    dup = len(ts) - len(set(ts))
    if dup: issues["duplicate_ts"] = dup
    if any(b <= a for a, b in zip(ts, ts[1:])): issues["non_monotonic"] = 1
    bad_ohlc = zero_spread = nonpos = 0
    for r in rows:
        o, h, l, c = (float(r[k]) for k in ("open_bid", "high_bid", "low_bid", "close_bid"))
        if not (h >= max(o, c, l) and l <= min(o, c, h)): bad_ohlc += 1
        if min(o, h, l, c) <= 0: nonpos += 1
        if int(r["spread_points"]) == 0: zero_spread += 1
    # gaps
    big = []
    for a, b in zip(ts, ts[1:]):
        d = b - a
        if d > timedelta(minutes=15):
            big.append((a, b, d))
            gaps_rows.append([sym, a.strftime(FMT), b.strftime(FMT), int(d.total_seconds() // 60)])
    weekend = [g for g in big if g[2] <= timedelta(hours=72) and g[0].weekday() in (4, 5)]
    intraweek = [g for g in big if not (g[0].weekday() == 4 and g[2] >= timedelta(hours=40)) and g[2] > timedelta(minutes=15)]
    # hour-of-day bar counts and tick volume profile (timezone clue)
    hv = collections.defaultdict(list)
    for t, r in zip(ts, rows): hv[t.hour].append(int(r["tick_volume"]))
    prof = {h: sum(v) / len(v) for h, v in sorted(hv.items())}
    # weekend-open clue: first bar of each week
    firsts = collections.Counter()
    last_fri = collections.Counter()
    for a, b in zip(ts, ts[1:]):
        if (b - a) > timedelta(hours=40):
            firsts[b.strftime("%a %H:%M")] += 1
            last_fri[a.strftime("%a %H:%M")] += 1
    spreads = [int(r["spread_points"]) for r in rows]
    summary["pairs"][sym] = {
        "rows": len(rows), "first": ts[0].strftime(FMT), "last": ts[-1].strftime(FMT),
        "max_year": max(t.year for t in ts), "rows_2022": sum(t.year == 2022 for t in ts),
        "rows_2023": sum(t.year == 2023 for t in ts), "rows_2024": sum(t.year == 2024 for t in ts),
        "bad_ohlc": bad_ohlc, "nonpositive": nonpos, "issues": dict(issues),
        "zero_spread_frac": round(zero_spread / len(rows), 4),
        "spread_median": sorted(spreads)[len(spreads) // 2], "spread_max": max(spreads),
        "n_gaps_gt15m": len(big), "n_gaps_gt_1h_not_weekend": len([g for g in intraweek if g[2] > timedelta(hours=1)]),
        "weekend_reopen_times": dict(firsts.most_common(5)), "weekend_last_bar": dict(last_fri.most_common(5)),
        "hour_tickvol_mean": {str(h): round(v, 1) for h, v in prof.items()},
    }
with open(os.path.join(OUT, "data_summary.json"), "w") as fh: json.dump(summary, fh, indent=1)
with open(os.path.join(OUT, "gaps.csv"), "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["symbol", "gap_start_bar", "next_bar", "minutes"]); w.writerows(gaps_rows)
for s, d in summary["pairs"].items():
    print(s, d["rows"], d["first"], d["last"], "max_year", d["max_year"], "bad", d["bad_ohlc"],
          "zero_spread", d["zero_spread_frac"], "gaps", d["n_gaps_gt15m"], d["n_gaps_gt_1h_not_weekend"],
          d["weekend_reopen_times"], d["weekend_last_bar"])
