"""Run tick quality checks, bid/ask M15 aggregation, reconciliation with the project's M15 BID candles, and observed spread
distributions by session. Inputs: external_data/raw_ticks/HISTDATA_MANIFEST.jsonl (+ the zip files it lists).
Outputs: outputs/v11/TICK_QC.csv, outputs/v11/M15_RECONCILIATION.csv, outputs/v11/BIDASK_M15_SAMPLE/*.csv (derived bars),
outputs/EXECUTION_COST_DISTRIBUTIONS.csv, outputs/v11/tick_quality.json, outputs/v11/OBSERVED_SPREAD_BY_HOUR.json
"""
import csv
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

OUT = os.path.join(ROOT, "outputs")
CONVENTION = sys.argv[1] if len(sys.argv) > 1 else "NY_LOCAL"
V11 = os.path.join(OUT, "v11")
# v12 addition (defaults unchanged): optional output directory and restriction to the 52 v11 sample files, so a rerun
# under the v12 time-zone convention isolates the convention effect without overwriting v11 outputs.
if len(sys.argv) > 2:
    V11 = os.path.join(ROOT, sys.argv[2]); OUT = V11
V11_SET_ONLY = len(sys.argv) > 3 and sys.argv[3] == "V11_SET"
V11_MONTHS = {201803, 201903, 202003, 202103, 202203, 202302, 202305, 202308, 202311, 202402, 202405, 202408, 202411}


def load_manifest():
    recs = {}
    for line in open(os.path.join(ROOT, "external_data", "raw_ticks", "HISTDATA_MANIFEST.jsonl")):
        r = json.loads(line); recs[(r["pair"], r["month"])] = r      # last retrieval wins
    return recs


def main():
    os.makedirs(os.path.join(V11, "BIDASK_M15_SAMPLE"), exist_ok=True)
    man = load_manifest()
    data = load_all()
    qc_rows, rec_rows = [], []
    sess = defaultdict(lambda: defaultdict(list))        # (pair, era) -> session -> minute spreads
    hour_spreads = defaultdict(list)                       # (pair, broker hour) -> minute spreads (2023-24 only)
    summary = {}
    for (pair, ym), r in sorted(man.items()):
        if V11_SET_ONLY and ym not in V11_MONTHS:
            continue
        path = os.path.join(ROOT, r["local_path"])
        import hashlib
        assert hashlib.sha256(open(path, "rb").read()).hexdigest() == r["sha256"], f"hash mismatch {path}"
        z = zipfile.ZipFile(path)
        name = [n for n in z.namelist() if n.endswith(".csv")][0]
        q = T.TickQC(pair)
        with z.open(name) as f:
            for line in io.TextIOWrapper(f, encoding="ascii"):
                if line.strip():
                    q.add(*T.parse_line(line, CONVENTION))
        era = "2023-24" if ym >= 202301 else "2018-22"
        for m, s in q.minute_spread.items():
            sess[(pair, era)][T.session(m)].append(s)
            if era == "2023-24":
                hour_spreads[(pair, T.utc_to_broker(m).hour)].append(s)
        # bad-tick candidates that revert: jump followed by an opposite jump within the list (simple flag)
        jumps = q.jumps
        revert = sum(1 for a, b in zip(jumps, jumps[1:]) if (b[0] - a[0]).total_seconds() < 5 and a[1] * b[1] < 0)
        ts = q.tick_spreads
        extreme_thr = max(10 * T.quantile(ts, 0.5), T.quantile(ts, 0.999))
        qc_rows.append([pair, ym, r["sha256"][:16], q.n, q.first, q.last, q.dup, q.out_of_order, q.crossed, q.zero_spread,
                        sum(1 for s in ts if s > extreme_thr), f"{extreme_thr:.1f}", len(q.gaps),
                        max((g[2] for g in q.gaps), default=0) / 60, q.weekend, len(jumps), revert, q.embargo,
                        f"{T.quantile(ts, 0.5):.2f}", f"{T.quantile(ts, 0.99):.2f}", f"{max(ts):.1f}"])
        # derived bid/ask M15 bars (broker time) + reconciliation with project BID candles
        b = data[pair]; idx = {t: i for i, t in enumerate(b.ts)}
        with open(os.path.join(V11, "BIDASK_M15_SAMPLE", f"{pair}_{ym}_BIDASK_M15_broker.csv"), "w", newline="") as f:
            w = csv.writer(f); w.writerow(["broker_time", "bid_o", "bid_h", "bid_l", "bid_c", "ask_o", "ask_h", "ask_l", "ask_c", "ticks"])
            for k in sorted(q.bars):
                w.writerow([k.strftime("%Y.%m.%d %H:%M:%S")] + [f"{x:.5f}" for x in q.bars[k][:8]] + [q.bars[k][8]])
        if ym >= 202210:
            month_bars = [t for t in b.ts if t.year * 100 + t.month == ym]
            both = [t for t in month_bars if t in q.bars]
            dc = sorted(abs(q.bars[t][3] - b.c[idx[t]]) / T.PIP for t in both)
            dh = sorted(abs(q.bars[t][1] - b.h[idx[t]]) / T.PIP for t in both)
            dl = sorted(abs(q.bars[t][2] - b.l[idx[t]]) / T.PIP for t in both)
            # clock check: which whole-hour shift of the HistData bars best matches project closes?
            best = None
            for sh in (-2, -1, 0, 1, 2):
                tt = [t for t in month_bars[::7] if (t + timedelta(hours=sh)) in q.bars]
                if tt:
                    e = sorted(abs(q.bars[t + timedelta(hours=sh)][3] - b.c[idx[t]]) / T.PIP for t in tt)[len(tt) // 2]
                    best = min(best or (9e9, 0), (e, sh))
            dsp = [q.bars[t][7] - q.bars[t][3] for t in both]
            rec_rows.append([pair, ym, len(month_bars), len(both), len([t for t in q.bars if t.year * 100 + t.month == ym]) - len(both),
                             len(month_bars) - len(both), f"{dc[len(dc)//2]:.2f}", f"{dc[int(.95*len(dc))]:.2f}", f"{dh[len(dh)//2]:.2f}",
                             f"{dl[len(dl)//2]:.2f}", best[1] if best else "", f"{best[0]:.2f}" if best else "",
                             f"{T.quantile([s/T.PIP for s in dsp], .5):.2f}",
                             f"{T.quantile([b.spr_pts[idx[t]]/10 for t in both], .5):.2f}"])
        summary[f"{pair}_{ym}"] = {"ticks": q.n, "gaps_over_10min": [(a.isoformat(), c.isoformat(), round(g / 60, 1)) for a, c, g in q.gaps[:10]]}
        print(pair, ym, q.n, "dups", q.dup, "crossed", q.crossed, "gaps", len(q.gaps), "embargo", q.embargo, flush=True)
    with open(os.path.join(V11, "TICK_QC.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["pair", "month", "sha256_16", "ticks", "first_utc", "last_utc", "exact_duplicates", "out_of_order", "crossed_ask_lt_bid",
                    "zero_spread", "extreme_spread_ticks", "extreme_threshold_pips", "intraweek_gaps_over_10min", "max_gap_min",
                    "weekend_ticks", "mid_jumps_over_20pips", "jump_reversals_within_5s", "embargo_ticks_2025plus",
                    "tick_spread_median_pips", "tick_spread_p99_pips", "tick_spread_max_pips"])
        w.writerows(qc_rows)
    with open(os.path.join(V11, "M15_RECONCILIATION.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["pair", "month", "project_bars", "matched_bars", "histdata_only_bars", "project_only_bars", "close_absdiff_median_pips",
                    "close_absdiff_p95_pips", "high_absdiff_median_pips", "low_absdiff_median_pips", "best_hour_shift (0 = broker UTC+2/+3 confirmed)",
                    "best_shift_close_median_absdiff", "histdata_close_spread_median_pips", "project_recorded_spread_median_pips"])
        w.writerows(rec_rows)
    with open(os.path.join(OUT, "EXECUTION_COST_DISTRIBUTIONS.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["pair", "sample_era", "session_utc", "minutes_sampled", "spread_median_pips", "spread_p75_pips", "spread_p90_pips",
                    "spread_p99_pips", "spread_mean_pips", "BASE_assumed_pips", "STRESS_assumed_pips", "source"])
        from fxlab.engine import BASE, STRESS
        for (pair, era), d in sorted(sess.items()):
            for sname, _, _ in T.SESSIONS_UTC:
                v = d.get(sname, [])
                if not v:
                    continue
                w.writerow([pair, era, sname, len(v), f"{T.quantile(v,.5):.2f}", f"{T.quantile(v,.75):.2f}", f"{T.quantile(v,.9):.2f}",
                            f"{T.quantile(v,.99):.2f}", f"{sum(v)/len(v):.2f}", BASE.spread_pips[pair], STRESS.spread_pips[pair],
                            "HistData quotes (third-party; NOT FundedNext); minute-sampled last quote"])
    hourly = {f"{p}|{h}": {"median": T.quantile(v, .5), "p90": T.quantile(v, .9), "n": len(v)} for (p, h), v in sorted(hour_spreads.items())}
    json.dump(hourly, open(os.path.join(V11, "OBSERVED_SPREAD_BY_HOUR.json"), "w"), indent=1)
    json.dump(summary, open(os.path.join(V11, "tick_quality.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
