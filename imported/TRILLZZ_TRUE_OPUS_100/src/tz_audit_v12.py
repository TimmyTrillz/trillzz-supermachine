"""HistData time-zone audit, day by day (v12). Decides between three readings of HistData's raw stamps:
  EST_FIXED : UTC = raw + 5 h always (HistData's written specification)
  NY_LOCAL  : UTC = raw + 4 h during US daylight saving, else + 5 h
  EU_DST    : UTC = raw + 4 h during EU summer time, else + 5 h
The three readings differ only in specific weeks (US-summer weeks: EST_FIXED differs; March and late-Oct/early-Nov
mismatch weeks: NY_LOCAL and EU_DST differ). The decisive evidence is therefore PER DAY, not a monthly median.

Method (per pair-file, per raw calendar day with >= 20 matched bars):
  for k in 3..6 h: map each raw 15-minute bucket to UTC = raw + k, then to broker time (UTC+2/+3 EU rule, fxlab.ticks),
  compare HistData's bucket-close BID with the project's M15 close BID; median |diff| in pips. best_k = argmin.
  Each convention "predicts" a k for that day; we count agreements by day type.
The project's broker clock is itself a hypothesis (supported by FOMC/NFP timing, fxlab/tz.py); the test is joint.

Gap register UTC columns use the v12 convention (fxlab.ticks.histdata_v12_to_utc).
Also: Friday-last / Sunday-first raw stamps per week, the unexplained Sunday ticks, and a complete register of
intraweek gaps (> 10 min) with BOTH source stamps and converted UTC stamps.
Reads only manifest-listed files (hash re-verified), all <= 2024-11. Outputs to outputs/v12/.
"""
import csv
import hashlib
import io
import json
import os
import sys
import zipfile
from collections import defaultdict
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT, load_all
from fxlab import ticks as T
from fxlab.tz import _eu_bounds, _us_bounds

OUT = os.path.join(ROOT, "outputs", "v12")
CONV = ("EST_FIXED", "NY_LOCAL", "EU_DST")


def conv_offset(raw, conv):
    """Hours k with UTC = raw + k under a convention (DST state judged at raw + 5 h, i.e. at standard time)."""
    u = raw + timedelta(hours=5)
    if conv == "EST_FIXED":
        return 5
    a, b = (_us_bounds if conv == "NY_LOCAL" else _eu_bounds)(u.year)
    return 4 if a <= u < b else 5


def day_type(raw_day):
    u = raw_day + timedelta(hours=17)          # mid-session
    ua, ub = _us_bounds(u.year); ea, eb = _eu_bounds(u.year)
    us, eu = ua <= u < ub, ea <= u < eb
    if us and eu:
        return "both_summer"
    if not us and not eu:
        return "both_winter"
    return "mismatch_US_summer_EU_winter" if us else "mismatch_EU_summer_US_winter"


def parse_raw(s):
    return datetime(int(s[0:4]), int(s[4:6]), int(s[6:8]), int(s[9:11]), int(s[11:13]), int(s[13:15]))


def load_manifest():
    recs = {}
    for line in open(os.path.join(ROOT, "external_data", "raw_ticks", "HISTDATA_MANIFEST.jsonl")):
        r = json.loads(line); recs[(r["pair"], r["month"])] = r
    return recs


def scan(path):
    """One pass: raw 15-min bucket -> last bid; per-day first/last; Sunday ticks; gaps (raw)."""
    z = zipfile.ZipFile(path); name = [n for n in z.namelist() if n.endswith(".csv")][0]
    buckets = {}; first = {}; last = {}; sunday = defaultdict(list); gaps = []; prev = None; n = 0
    with z.open(name) as f:
        for line in io.TextIOWrapper(f, encoding="ascii"):
            if len(line) < 20:
                continue
            n += 1
            s = line[:18]; bid = line[19:line.index(",", 19)]
            day = s[:8]; hh = int(s[9:11]); mm = int(s[11:13])
            buckets[(day, hh, mm - mm % 15)] = bid
            if day not in first:
                first[day] = s
            last[day] = s
            if prev is None or prev[:13] != s[:13]:          # new raw minute: check gap / Sunday cheaply
                t = parse_raw(s)
                if t.weekday() == 6:
                    ask = line.rstrip().split(",")[2]
                    sunday[day].append((s, bid, ask))
                if prev is not None:
                    tp = parse_raw(prev)
                    if (t - tp).total_seconds() > 600:
                        gaps.append((prev, s))
            prev = s
    return n, buckets, first, last, sunday, gaps


def main():
    os.makedirs(OUT, exist_ok=True)
    man = load_manifest(); data = load_all()
    proj = {p: {t: c for t, c in zip(data[p].ts, data[p].c)} for p in data}
    day_rows, week_rows, sun_rows, gap_rows = [], [], [], []
    for (pair, ym), r in sorted(man.items()):
        path = os.path.join(ROOT, r["local_path"])
        assert hashlib.sha256(open(path, "rb").read()).hexdigest() == r["sha256"], path
        n, buckets, first, last, sunday, gaps = scan(path)
        print(pair, ym, n, flush=True)
        # ---- per-day offset test (project candles exist from 2022-10-27)
        byday = defaultdict(list)
        for (day, hh, mm), bid in buckets.items():
            byday[day].append((datetime(int(day[:4]), int(day[4:6]), int(day[6:8]), hh, mm), float(bid)))
        for day, items in sorted(byday.items()):
            rd = datetime(int(day[:4]), int(day[4:6]), int(day[6:8]))
            if rd < datetime(2022, 10, 28):
                continue
            errs = {}
            for k in (3, 4, 5, 6):
                d = sorted(abs(bid - proj[pair][T.utc_to_broker(t + timedelta(hours=k))]) / T.PIP
                           for t, bid in items if T.utc_to_broker(t + timedelta(hours=k)) in proj[pair])
                if len(d) >= 20:
                    errs[k] = (d[len(d) // 2], len(d))
            if len(errs) < 2:
                continue
            best = min(errs, key=lambda k: errs[k][0])
            second = min((errs[k][0] for k in errs if k != best), default=None)
            noon = rd + timedelta(hours=12)
            pred = {c: conv_offset(noon, c) for c in CONV}
            day_rows.append([pair, ym, day, rd.strftime("%a"), day_type(rd), best, f"{errs[best][0]:.2f}", errs[best][1],
                             f"{second:.2f}", f"{second / max(errs[best][0], 0.05):.1f}"] +
                            [pred[c] for c in CONV] + [int(pred[c] == best) for c in CONV])
        # ---- weekly structure: Friday last / Sunday first raw stamps
        for day in sorted(first):
            rd = datetime(int(day[:4]), int(day[4:6]), int(day[6:8]))
            if rd.weekday() in (4, 6):
                s = last[day] if rd.weekday() == 4 else first[day]
                raw = parse_raw(s)
                week_rows.append([pair, ym, day, "Friday last tick" if rd.weekday() == 4 else "Sunday first tick", day_type(rd),
                                  f"{s[9:11]}:{s[11:13]}:{s[13:15]}"] +
                                 [(raw + timedelta(hours=conv_offset(raw, c))).strftime("%a %H:%M") for c in CONV])
        # ---- Sunday ticks (one row per Sunday): minute-sampled source stamps
        for day, v in sorted(sunday.items()):
            rd = datetime(int(day[:4]), int(day[4:6]), int(day[6:8]))
            pre = [x for x in v if x[0][9:11] < "17"]                 # before 17:00 raw (the usual NY-17:00 open)
            spr = sorted((float(a) - float(b)) / T.PIP for _, b, a in pre)
            sun_rows.append([pair, ym, day, day_type(rd), f"{v[0][0][9:11]}:{v[0][0][11:13]}", len(v), len(pre),
                             f"{pre[0][0][9:11]}:{pre[0][0][11:13]}" if pre else "", len({x[1] for x in pre}),
                             f"{spr[len(spr)//2]:.1f}" if spr else "",
                             (parse_raw(v[0][0]) + timedelta(hours=4 if day_type(rd).startswith("both_summer") or day_type(rd) == "mismatch_US_summer_EU_winter" else 5)).strftime("%H:%M")])
        # ---- gap register (source + UTC under NY_LOCAL), intraweek only
        for a, b in gaps:
            ta, tb = parse_raw(a), parse_raw(b)
            ua, ub = T.histdata_v12_to_utc(ta), T.histdata_v12_to_utc(tb)
            if T._weekend_gap(ua, ub):
                continue
            gap_rows.append([pair, ym, a, b, ua.strftime("%Y-%m-%d %H:%M:%S"), ub.strftime("%Y-%m-%d %H:%M:%S"),
                             round((tb - ta).total_seconds() / 60, 1), "MISSING_IN_HISTDATA (provider gap; not filled, not interpolated)"])
    H = ["pair", "file_month", "raw_day", "dow", "day_type", "best_k_hours (UTC=raw+k)", "best_median_absdiff_pips", "matched_bars",
         "second_best_median_absdiff_pips", "decisiveness_ratio"] + [f"pred_k_{c}" for c in CONV] + [f"agree_{c}" for c in CONV]
    w = csv.writer(open(os.path.join(OUT, "TZ_AUDIT_DAILY.csv"), "w", newline="")); w.writerow(H); w.writerows(day_rows)
    w = csv.writer(open(os.path.join(OUT, "TZ_AUDIT_WEEKLY_EDGES.csv"), "w", newline=""))
    w.writerow(["pair", "file_month", "raw_day", "edge", "day_type", "source_stamp_raw"] + [f"utc_{c}" for c in CONV]); w.writerows(week_rows)
    w = csv.writer(open(os.path.join(OUT, "TZ_AUDIT_SUNDAY_TICKS.csv"), "w", newline=""))
    w.writerow(["pair", "file_month", "raw_day", "day_type", "first_raw_stamp", "sunday_minutes_with_ticks", "minutes_before_17_raw",
                "first_pre17_raw", "distinct_bids_pre17", "median_spread_pre17_pips", "first_tick_utc_NY_LOCAL"]); w.writerows(sun_rows)
    w = csv.writer(open(os.path.join(OUT, "HISTDATA_MISSING_INTERVALS.csv"), "w", newline=""))
    w.writerow(["pair", "file_month", "last_tick_before_gap_source_stamp", "first_tick_after_gap_source_stamp", "utc_before_HISTDATA_V12",
                "utc_after_HISTDATA_V12", "gap_minutes", "status"]); w.writerows(gap_rows)
    # ---- summary
    summ = defaultdict(lambda: {"days": 0, **{c: 0 for c in CONV}})
    for r in day_rows:
        s = summ[r[4]]; s["days"] += 1
        for i, c in enumerate(CONV):
            s[c] += r[13 + i]
    res = {"by_day_type": summ, "days_total": len(day_rows),
           "min_decisiveness_ratio": min(float(r[9]) for r in day_rows),
           "days_with_ratio_below_3": [r[:6] + [r[9]] for r in day_rows if float(r[9]) < 3],
           "days_disagreeing_with_NY_LOCAL": [r[:8] for r in day_rows if not r[14]]}
    json.dump(res, open(os.path.join(OUT, "tz_audit_summary.json"), "w"), indent=1, default=str)
    print(json.dumps(res, indent=1, default=str)[:4000])


if __name__ == "__main__":
    main()
