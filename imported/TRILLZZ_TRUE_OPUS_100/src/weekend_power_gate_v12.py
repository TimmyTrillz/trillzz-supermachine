"""Weekend-reopen power gate (v12), exactly as frozen in outputs/v12/WEEKEND_POWER_GATE_PREREGISTRATION.md.
Refuses to run unless the preregistration hash matches the seal.

ONLY second-moment / unconditional quantities are produced: counts, |gap|, spreads, RMS of post-entry returns and
UNCENTRED cross-pair products of reversal-signed returns. No mean of a signed trade return is computed or written
(enforced by tests/test_v12_weekend_gate.py, which scans this file's outputs for forbidden keys).
Outputs: outputs/v12/weekend_power_gate.json, outputs/v12/WEEKEND_EVENTS_UNSIGNED.csv, outputs/v12/REOPEN_SPREAD_PROFILE.csv
"""
import csv
import glob
import hashlib
import json
import math
import os
import sys
from collections import defaultdict
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT, load_all, PIP
from fxlab import tz

V12 = os.path.join(ROOT, "outputs", "v12")
PREREG = os.path.join(V12, "WEEKEND_POWER_GATE_PREREGISTRATION.md")
SEAL = os.path.join(V12, "WEEKEND_GATE_SEAL_SHA256.txt")
SYM = ("AUDUSD", "EURUSD", "GBPUSD", "NZDUSD")
ENTRY_DELAY = timedelta(minutes=60)
HORIZONS = {"A_4h": timedelta(hours=4), "B_20h": timedelta(hours=20)}
LARGE = 10.0
SLIP_SIDE = 0.3
COMM_PIPS = {"BASE_$0.14": 1.4, "SENS_$0.07": 0.7}
T_CRIT, Z_POW = 2.5, 0.84
THETA = 0.25
USD_PER_PIP_001 = 0.10


def check_seal():
    h = hashlib.sha256(open(PREREG, "rb").read()).hexdigest()
    if h not in open(SEAL).read():
        raise SystemExit(f"preregistration hash {h} does not match seal; refusing to run")
    return h


def mde(rms, n_eff):
    return (T_CRIT + Z_POW) * rms / math.sqrt(n_eff)


def find_at_or_before(ts, start, target):
    j = start
    while j + 1 < len(ts) and ts[j + 1] <= target:
        j += 1
    return j


def events(d):
    ev = []
    for s in SYM:
        b = d[s]
        for k in range(1, b.n):
            if b.ts[k].year < 2023 or b.ts[k] - b.ts[k - 1] <= timedelta(hours=40):
                continue
            g = (b.o[k] - b.c[k - 1]) / PIP
            e = k
            while e < b.n and b.ts[e] < b.ts[k] + ENTRY_DELAY:
                e += 1
            if e >= b.n:
                continue
            row = {"pair": s, "friday_last_bar": b.ts[k - 1], "reopen_bar": b.ts[k], "entry_bar": b.ts[e], "gap_pips": g,
                   "week": (b.ts[k] - timedelta(days=b.ts[k].weekday())).date()}
            for hn, hd in HORIZONS.items():
                x = find_at_or_before(b.ts, e, b.ts[e] + hd - timedelta(minutes=15))
                if b.ts[x] - b.ts[e] > timedelta(hours=40):            # crosses a weekend: not allowed
                    raise RuntimeError("horizon crosses weekend")
                row[f"exit_{hn}"] = b.ts[x]
                row[f"r_{hn}"] = (b.c[x] - b.o[e]) / PIP                 # raw (unsigned-by-gap) bid return, used only squared
            ev.append(row)
    return ev


def second_moments(ev, hn):
    """RMS of returns and uncentred cross-pair correlation of reversal-signed returns (no mean is formed)."""
    rms = math.sqrt(sum(r[f"r_{hn}"] ** 2 for r in ev) / len(ev))
    byw = defaultdict(dict)
    for r in ev:
        byw[r["week"]][r["pair"]] = -math.copysign(1, r["gap_pips"]) * r[f"r_{hn}"]
    num = cnt = 0
    sq = {p: sum(v[p] ** 2 for v in byw.values() if p in v) / max(1, sum(1 for v in byw.values() if p in v)) for p in SYM}
    for v in byw.values():
        ps = sorted(v)
        for i in range(len(ps)):
            for j in range(i + 1, len(ps)):
                num += v[ps[i]] * v[ps[j]] / math.sqrt(sq[ps[i]] * sq[ps[j]]); cnt += 1
    rho = num / cnt if cnt else 0.0
    m = len(ev) / len(byw)
    n_eff = len(ev) / (1 + (m - 1) * max(rho, 0.0))
    return rms, rho, m, len(byw), n_eff


def load_sample_bars():
    out = {}
    for p in glob.glob(os.path.join(ROOT, "outputs", "v11", "BIDASK_M15_SAMPLE", "*_BIDASK_M15_broker.csv")):
        pair, ym = os.path.basename(p).split("_")[:2]
        if int(ym) < 202301:
            continue
        for r in csv.DictReader(open(p)):
            t = datetime.strptime(r["broker_time"], "%Y.%m.%d %H:%M:%S")
            out[(pair, t)] = (float(r["bid_o"]), float(r["ask_o"]), float(r["bid_c"]), float(r["ask_c"]))
    return out


def load_missing():
    rows = list(csv.DictReader(open(os.path.join(V12, "HISTDATA_MISSING_INTERVALS.csv"))))
    return [(r["pair"], datetime.fromisoformat(r["utc_before_HISTDATA_V12"]), datetime.fromisoformat(r["utc_after_HISTDATA_V12"])) for r in rows]


def q(v, p):
    v = sorted(v)
    if not v:
        return None
    k = (len(v) - 1) * p; f = int(k); c = min(f + 1, len(v) - 1)
    return v[f] + (v[c] - v[f]) * (k - f)


def main():
    seal = check_seal()
    d = load_all(); ev = events(d); sb = load_sample_bars(); miss = load_missing()
    # RUN-2 FIX (implementation bug, thresholds unchanged): run 1 built this set from bar timestamps, so a file's last
    # broker-time bars spilling into the next month (e.g. Feb file -> 1 Mar) wrongly marked that month as sampled,
    # adding 80 weekends with no HistData data to the G3 denominators. Run-1 output: weekend_power_gate_RUN1_G3_DENOMINATOR_BUG.json
    sample_months = {(os.path.basename(p).split("_")[0], int(os.path.basename(p).split("_")[1]))
                     for p in glob.glob(os.path.join(ROOT, "outputs", "v11", "BIDASK_M15_SAMPLE", "*_BIDASK_M15_broker.csv"))
                     if int(os.path.basename(p).split("_")[1]) >= 202301}
    # ---- reopen spread profile + observability (sampled weekends only)
    prof = defaultdict(lambda: defaultdict(list)); obs = []; touched = []
    for r in ev:
        p, k = r["pair"], r["reopen_bar"]
        if (p, k.year * 100 + k.month) not in sample_months:
            continue
        hd_first = None
        for m in range(0, 24 * 60, 15):                   # first HistData bar of the week at/after broker's first bar
            t = k + timedelta(minutes=m)
            if (p, t) in sb:
                hd_first = m; break
        obs.append((p, k, hd_first))
        fri = sb.get((p, r["friday_last_bar"]))
        if fri:
            prof[p]["Friday last bar (close)"].append((fri[3] - fri[2]) / PIP)
        for lab, m in (("reopen bar (open)", 0), ("+15 min", 15), ("+30 min", 30), ("+60 min", 60), ("+120 min", 120)):
            x = sb.get((p, k + timedelta(minutes=m)))
            if x:
                prof[p][lab].append((x[1] - x[0]) / PIP)
        x = sb.get((p, r["entry_bar"]))
        if x:
            prof[p]["ENTRY bar (open)"].append((x[1] - x[0]) / PIP)
        for hn in HORIZONS:
            x = sb.get((p, r[f"exit_{hn}"]))
            if x:
                prof[p][f"EXIT {hn} (close)"].append((x[3] - x[2]) / PIP)
        eu, xu = tz.to_utc(r["entry_bar"]), tz.to_utc(r["exit_B_20h"]) + timedelta(minutes=15)
        touched.append(any(mp == p and a < xu and b > eu for mp, a, b in miss))
    prof_rows = []
    for p in SYM:
        for lab, v in prof[p].items():
            prof_rows.append([p, lab, len(v), f"{q(v,.5):.2f}", f"{q(v,.9):.2f}", f"{max(v):.2f}"])
    with open(os.path.join(V12, "REOPEN_SPREAD_PROFILE.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["pair", "point_in_timeline", "sampled_weekends", "spread_median_pips", "spread_p90_pips", "spread_max_pips"])
        w.writerows(prof_rows)
    lag_ok = [m is not None and m <= 15 for _, _, m in obs]
    lag_hist = defaultdict(int)
    for _, _, m in obs:
        lag_hist["none within 24h" if m is None else f"{m} min"] += 1
    # ---- per-design power
    res = {"preregistration_sha256": seal, "computed_utc": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
           "events_total": len(ev), "events_by_pair": {p: sum(1 for r in ev if r["pair"] == p) for p in SYM},
           "G3a_histdata_first_bar_lag_vs_broker_reopen": dict(sorted(lag_hist.items())),
           "G3a_share_within_15min": sum(lag_ok) / len(lag_ok), "G3a_sampled_weekends": len(obs),
           "G3b_share_windows_touching_provider_gaps": sum(touched) / len(touched), "designs": {}}
    spread_med = {p: {lab: q(v, .5) for lab, v in prof[p].items()} for p in SYM}
    for design, sel in (("PRIMARY_large_gaps_ge10", lambda r: abs(r["gap_pips"]) >= LARGE), ("SECONDARY_all_weekends", lambda r: True)):
        sub = [r for r in ev if sel(r)]
        out = {"n_events": len(sub), "abs_gap_mean_pips": sum(abs(r["gap_pips"]) for r in sub) / len(sub),
               "abs_gap_median_pips": q([abs(r["gap_pips"]) for r in sub], .5), "horizons": {}}
        ceiling = THETA * out["abs_gap_mean_pips"]
        for hn in HORIZONS:
            rms, rho, m, weeks, n_eff = second_moments(sub, hn)
            sp = sum(sum(1 for r in sub if r["pair"] == p) * 0.5 * (spread_med[p]["ENTRY bar (open)"] + spread_med[p][f"EXIT {hn} (close)"])
                     for p in SYM) / len(sub)
            costs = {k: sp + 2 * SLIP_SIDE + c for k, c in COMM_PIPS.items()}
            costs["SENS_$0.07_zero_slip"] = sp + 0.7
            mn = mde(rms, n_eff)
            out["horizons"][hn] = {"rms_return_pips": rms, "uncentred_crosspair_rho": rho, "mean_pairs_per_weekend": m,
                                   "independent_weekends": weeks, "N_eff": n_eff, "MDE_net_pips": mn,
                                   "spread_cost_half_entry_plus_half_exit_pips": sp, "round_trip_cost_pips": costs,
                                   "required_gross_pips_BASE": mn + costs["BASE_$0.14"], "ceiling_0.25_mean_abs_gap_pips": ceiling,
                                   "required_as_share_of_mean_abs_gap": (mn + costs["BASE_$0.14"]) / out["abs_gap_mean_pips"],
                                   "G2_pass": mn + costs["BASE_$0.14"] <= ceiling,
                                   "G2_pass_even_at_SENS_$0.07_zero_slip": mn + costs["SENS_$0.07_zero_slip"] <= ceiling}
        hB = out["horizons"]["B_20h"]
        stop = 2 * hB["rms_return_pips"] + hB["round_trip_cost_pips"]["BASE_$0.14"]
        out["G1_pass"] = max(h["N_eff"] for h in out["horizons"].values()) >= 60
        out["G2_pass"] = any(h["G2_pass"] for h in out["horizons"].values())
        out["G5_stop_pips_2xRMS_B_plus_cost"] = stop
        out["G5_stop_risk_usd_0.01lot"] = stop * USD_PER_PIP_001
        out["G5_pass"] = stop * USD_PER_PIP_001 <= 12.5 and 2 * stop * USD_PER_PIP_001 <= 25
        res["designs"][design] = out
    res["G3_pass"] = res["G3a_share_within_15min"] >= 0.8 and res["G3b_share_windows_touching_provider_gaps"] <= 0.2
    res["G4_pass_weak_abstract_only"] = True
    pr = res["designs"]["PRIMARY_large_gaps_ge10"]
    res["GATE_PASS"] = bool(pr["G1_pass"] and pr["G2_pass"] and res["G3_pass"] and res["G4_pass_weak_abstract_only"] and pr["G5_pass"])
    res["failed_conditions"] = [c for c, ok in (("G1", pr["G1_pass"]), ("G2", pr["G2_pass"]), ("G3", res["G3_pass"]),
                                                 ("G4", True), ("G5", pr["G5_pass"])) if not ok]
    with open(os.path.join(V12, "WEEKEND_EVENTS_UNSIGNED.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["pair", "friday_last_bar_broker", "reopen_bar_broker", "entry_bar_broker", "abs_gap_pips", "large_gap_ge10"])
        for r in ev:
            w.writerow([r["pair"], r["friday_last_bar"], r["reopen_bar"], r["entry_bar"], f"{abs(r['gap_pips']):.1f}", int(abs(r["gap_pips"]) >= LARGE)])
    json.dump(res, open(os.path.join(V12, "weekend_power_gate.json"), "w"), indent=1, default=str)
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
