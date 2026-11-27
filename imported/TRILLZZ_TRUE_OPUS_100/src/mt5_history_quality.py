"""Quality and manifest for the guarded full MT5 export (yearly M15 chunks from TRILLZZ_HistoryExport v2).

Reads external_data/mt5_demo/hist/<SYM>_M15_<YEAR>.csv (copied from the terminal's MQL5\\Files\\TRILLZZ_OPUS\\hist),
rejects any record >= 2025-01-01, hashes every file, and applies the pilot checks per chunk. Also measures, per year,
the share of expected weekday M15 bars that are missing, and the server's weekend-edge times (DST convention evidence).
Writes outputs/mt5/history_quality.json and outputs/mt5/HISTORY_MANIFEST.csv.
"""
import csv
import glob
import hashlib
import json
import os
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT
from mt5_pilot_quality import check_rates, read_rates, CUTOFF

HIST = os.path.join(ROOT, "external_data", "mt5_demo", "hist")
OUT = os.path.join(ROOT, "outputs", "mt5")


def expected_weekday_bars(year):
    """Mon 00:00 .. Fri 23:45 server-time M15 slots in a calendar year (upper bound; holidays not removed)."""
    d = datetime(year, 1, 1); n = 0
    while d.year == year:
        if d.weekday() < 5:
            n += 96
        d += timedelta(days=1)
    return n


def main():
    os.makedirs(OUT, exist_ok=True)
    files = sorted(glob.glob(os.path.join(HIST, "*_M15_*.csv")))
    man, per = [], {}
    for p in files:
        name = os.path.basename(p); sym, _, year = name[:-4].split("_")
        rows = read_rates(p)
        rows_ok = [r for r in rows if r[0] < CUTOFF]
        chk = check_rates(rows_ok) if rows_ok else {"bars": 0}
        chk["rejected_post_cutoff"] = len(rows) - len(rows_ok)
        exp = expected_weekday_bars(int(year))
        wk = sum(1 for r in rows_ok if r[0].weekday() < 5)
        chk["weekday_bars"] = wk; chk["expected_weekday_slots"] = exp
        chk["missing_weekday_share"] = round(1 - wk / exp, 4) if exp else None
        chk["sunday_bars"] = sum(1 for r in rows_ok if r[0].weekday() == 6)
        chk["first"] = rows_ok[0][0].isoformat() if rows_ok else None
        chk["last"] = rows_ok[-1][0].isoformat() if rows_ok else None
        per[name] = chk
        man.append([name, sym, year, len(rows_ok), chk["first"], chk["last"], hashlib.sha256(open(p, "rb").read()).hexdigest(), "MetaQuotes-Demo (MetaQuotes Ltd.)", "M15 bid OHLC + MqlRates.spread (points; bar-level, not an execution tape)"])
    with open(os.path.join(OUT, "HISTORY_MANIFEST.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["file", "symbol", "year", "bars", "first_server_time", "last_server_time", "sha256", "provider", "content"]); w.writerows(man)
    summary = defaultdict(dict)
    for name, c in per.items():
        sym, _, year = name[:-4].split("_")
        summary[sym][year] = {k: c.get(k) for k in ("bars", "missing_weekday_share", "intraweek_missing_bars", "duplicates", "ohlc_violations", "non_increasing",
                                                    "rejected_post_cutoff", "spread_points_median", "spread_zero_share", "open_vs_prev_close_jump_over_20pips",
                                                    "first_bar_after_weekend_server_time", "last_bar_before_weekend_server_time")}
    json.dump({"files": len(files), "per_chunk": per, "summary": summary}, open(os.path.join(OUT, "history_quality.json"), "w"), indent=1, default=str)
    return summary


if __name__ == "__main__":
    s = main()
    for sym, ys in s.items():
        print(sym, {y: (v["bars"], v["missing_weekday_share"], v["spread_points_median"]) for y, v in sorted(ys.items())})
