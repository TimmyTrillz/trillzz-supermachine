"""Batch 4 / H-RD: do changes in cross-country policy-rate differentials predict subsequent FX drift?
Design frozen in outputs/v9/V9_PREREGISTRATION.md BEFORE this script's results were computed. Modes:
  python src/event_study_v9.py power   -> outputs/v9/power_numbers.json (uses NO event-conditional returns)
  python src/event_study_v9.py run     -> event study, controls, diagnostics, decision

Event: for pair XXXUSD, a date E on which the in-force differential d = i_XXX - i_USD changes (official point-in-time
series, outputs/v9/POLICY_RATES_DAILY.csv). Same-date changes are netted; zero net change = no event.
Point-in-time: the series is dated by the date in force; every decision is public by the end of that date, so the
signal is used only from the first price strictly after E (pre-test: first H.10 noon fixing on a later date; dev:
broker 19:00 bar, ~noon New York, on the first broker business day after E).
Side: sign(delta d) (foreign rate up relative to USD -> BUY XXXUSD).
PRIMARY: pre-test sample 2000-01-01..2022-09-30 (Fed H.10 daily, disjoint from the M15 development data), horizon 5
fixings, signed return, clustered by event date (mean across pairs on that date).
"""
import csv
import json
import math
import os
import random
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT, load_all
from fxlab.engine import BASE

OUT = os.path.join(ROOT, "outputs", "v9")
PAIRS = {"AUDUSD": "AUD", "EURUSD": "EUR", "GBPUSD": "GBP", "NZDUSD": "NZD"}
H_PRIMARY, HORIZONS = 5, (1, 5, 10, 20)
PRE_START, PRE_END = date(2000, 1, 1), date(2022, 9, 30)
SWAP_PIPS_NIGHT, NIGHTS_5D = 0.5, 7
T_GATE = 2.5
SUBPERIODS = ((date(2000, 1, 1), date(2007, 12, 31)), (date(2008, 1, 1), date(2014, 12, 31)), (date(2015, 1, 1), date(2022, 9, 30)))
SEED, N_PLACEBO = 20261120, 1000


def cost_pips(pair):
    """Round trip, time exit (no stop slip): spread + entry slip + commission in pips, plus a 7-night swap charge."""
    return BASE.spread_pips[pair] + BASE.entry_slip_pips + BASE.commission_usd_rt / 0.10 + SWAP_PIPS_NIGHT * NIGHTS_5D


def load_rates():
    rates = {}
    for r in csv.DictReader(open(os.path.join(OUT, "POLICY_RATES_DAILY.csv"))):
        rates[date.fromisoformat(r["date_in_force"])] = {c: (float(r[c]) if r[c] else None) for c in ("USD", "EUR", "GBP", "AUD", "NZD")}
    return rates


def events(rates, start, end):
    """[(E, pair, delta_d_bp, d_after)] where the in-force differential changes on date E."""
    ds = sorted(rates)
    out = []
    for a, b in zip(ds, ds[1:]):
        if not (start <= b <= end):
            continue
        for p, c in PAIRS.items():
            r0, r1 = rates[a], rates[b]
            if None in (r0[c], r1[c], r0["USD"], r1["USD"]):
                continue
            dd = (r1[c] - r1["USD"]) - (r0[c] - r0["USD"])
            if abs(dd) >= 0.05 - 1e-9:
                out.append((b, p, round(100 * dd, 1), r1[c] - r1["USD"]))
    return out


def load_h10():
    fx = defaultdict(dict)
    for r in csv.DictReader(open(os.path.join(OUT, "FX_H10_DAILY.csv"))):
        d = date.fromisoformat(r["date"])
        for p in PAIRS:
            if r[p]:
                fx[p][d] = float(r[p])
    return {p: (sorted(v), v) for p, v in fx.items()}


def fwd(fxp, E, h):
    ds, v = fxp
    import bisect
    k = bisect.bisect_right(ds, E)            # first fixing strictly after E
    if k + h >= len(ds):
        return None
    return ds[k], v[ds[k]], ds[k + h], v[ds[k + h]]


def cluster_stats(rows, key="signed"):
    by = defaultdict(list)
    for r in rows:
        by[r["E"]].append(r[key])
    m = [sum(v) / len(v) for v in by.values()]
    n = len(m)
    if n < 3:
        return {"clusters": n, "mean": (sum(m) / n if n else None), "t": None}
    mu = sum(m) / n; sd = (sum((x - mu) ** 2 for x in m) / (n - 1)) ** 0.5
    return {"clusters": n, "pair_events": len(rows), "mean": mu, "sd": sd, "t": mu / (sd / math.sqrt(n)) if sd > 0 else None,
            "pos_share": sum(1 for x in m if x > 0) / n}


def pretest_rows(ev, fx, h):
    rows = []
    for E, p, dd, dlev in ev:
        f = fwd(fx[p], E, h)
        if f is None or f[2] > PRE_END:
            continue
        t0, p0, t1, p1 = f
        sgn = 1 if dd > 0 else -1
        ret = p1 / p0 - 1
        rows.append({"E": E, "pair": p, "dd_bp": dd, "entry": t0, "exit": t1, "signed": sgn * ret, "signed_pips": sgn * (p1 - p0) / 0.0001,
                     "net_pips": sgn * (p1 - p0) / 0.0001 - cost_pips(p)})
    return rows


def power():
    rates = load_rates(); fx = load_h10()
    ev = events(rates, PRE_START, PRE_END)
    clusters = sorted({e[0] for e in ev})
    sds = {}
    for p in PAIRS:
        ds, v = fx[p]
        r = [v[ds[i + 5]] / v[ds[i]] - 1 for i in range(0, len(ds) - 5, 5) if PRE_START <= ds[i] and ds[i + 5] <= PRE_END]
        mu = sum(r) / len(r); sds[p] = (sum((x - mu) ** 2 for x in r) / (len(r) - 1)) ** 0.5
    sd5 = sum(sds.values()) / 4
    # cluster sd: USD-driven clusters average 4 correlated pairs (assume avg pairwise corr 0.6 -> var factor (1+3*0.6)/4)
    n = len(clusters)
    usd_share = sum(1 for d in clusters if sum(1 for e in ev if e[0] == d) >= 3) / n
    sd_cl = sd5 * math.sqrt(usd_share * (1 + 3 * 0.6) / 4 + (1 - usd_share))
    se = sd_cl / math.sqrt(n)
    mde = (T_GATE + 0.84) * se
    out = {"pretest_event_dates_clusters": n, "pretest_pair_events": len(ev), "share_clusters_usd_driven": usd_share,
           "uncond_5d_return_sd_by_pair": sds, "assumed_cross_pair_corr": 0.6, "cluster_sd": sd_cl, "se_of_mean": se,
           "MDE_80pct_power_at_t_2.5_pct": 100 * mde, "MDE_in_pips_at_price_0.75": mde * 0.75 / 0.0001,
           "mean_cost_pips_incl_swap": sum(cost_pips(p) for p in PAIRS) / 4,
           "dev_pair_events_2023_24": len(events(rates, date(2022, 12, 20), date(2024, 12, 20))),
           "dev_mde_note": "dev sample is ~ 40-50 pair-events / ~ 30 dates: directional confirmation only, no power for significance"}
    json.dump(out, open(os.path.join(OUT, "power_numbers.json"), "w"), indent=1, default=str)
    print(json.dumps(out, indent=1, default=str))


def placebo(ev, fx, rng):
    """Shift each event date by a random +-[20,60] calendar-business-day offset, keep its sign; return clustered mean."""
    shifted = []
    for E, p, dd, dlev in ev:
        k = rng.choice([-1, 1]) * rng.randint(20, 60)
        E2 = E + timedelta(days=int(k * 7 / 5))
        shifted.append((E2, p, dd, dlev))
    rows = [r for r in pretest_rows(shifted, fx, H_PRIMARY) if r["E"] >= PRE_START]
    return cluster_stats(rows)["mean"]


def dev_rows(ev):
    """M15 development data, 2023-2024: entry broker 19:00 bar on the first broker business day after E; exit 19:00 bar
    5 broker business days later. Bid opens; net of BASE costs incl. 7-night swap (same cost rule as the pre-test)."""
    data = load_all()
    idx = {s: {t: i for i, t in enumerate(b.ts)} for s, b in data.items()}
    rows = []
    for E, p, dd, dlev in ev:
        d = E + timedelta(days=1)
        while d.weekday() >= 5:
            d += timedelta(days=1)
        x = d
        for _ in range(H_PRIMARY):
            x += timedelta(days=1)
            while x.weekday() >= 5:
                x += timedelta(days=1)
        t0, t1 = datetime(d.year, d.month, d.day, 19, 0), datetime(x.year, x.month, x.day, 19, 0)
        if t0.year < 2023 or t1 > data[p].ts[-1]:
            continue
        i0, i1 = idx[p].get(t0), idx[p].get(t1)
        if i0 is None or i1 is None:
            rows.append({"E": E, "pair": p, "dd_bp": dd, "entry": t0, "exit": t1, "missing_bar": True}); continue
        b = data[p]; sgn = 1 if dd > 0 else -1
        pips = sgn * (b.o[i1] - b.o[i0]) / 0.0001
        rows.append({"E": E, "pair": p, "dd_bp": dd, "entry": t0, "exit": t1, "signed": sgn * (b.o[i1] / b.o[i0] - 1),
                     "signed_pips": pips, "net_pips": pips - cost_pips(p), "missing_bar": False})
    return rows


def carry_diag(rates, fx):
    """D1 (secondary): weekly carry. sign(level of d) x 1-week spot return, and with financing d/52."""
    out = {}
    for p, c in PAIRS.items():
        ds, v = fx[p]
        spot, tot = [], []
        for i in range(0, len(ds) - 5, 5):
            if not (PRE_START <= ds[i] and ds[i + 5] <= PRE_END):
                continue
            prev = max(x for x in rates if x < ds[i]) if ds[i] not in rates else ds[i] - timedelta(days=1)
            r = rates.get(prev)
            if not r or r[c] is None:
                continue
            dlev = r[c] - r["USD"]
            if abs(dlev) < 1e-9:
                continue
            s = 1 if dlev > 0 else -1
            ret = v[ds[i + 5]] / v[ds[i]] - 1
            spot.append(s * ret); tot.append(s * ret + abs(dlev) / 100 / 52)
        f = lambda a: {"n_weeks": len(a), "mean_pct_per_week": 100 * sum(a) / len(a),
                       "t_iid": (sum(a) / len(a)) / ((sum((x - sum(a) / len(a)) ** 2 for x in a) / (len(a) - 1)) ** 0.5 / math.sqrt(len(a)))}
        out[p] = {"spot_only": f(spot), "spot_plus_financing": f(tot)}
    return out


def financing_table(rates):
    """D3: theoretical overnight financing for 0.01 lot (1,000 units, ~price) from the point-in-time differential, 2023-24."""
    data = load_all()
    out = {}
    for p, c in PAIRS.items():
        ds = [d for d in rates if date(2023, 1, 1) <= d <= date(2024, 12, 31)]
        dif = [rates[d][c] - rates[d]["USD"] for d in ds]
        px = sum(data[p].c[-5000:]) / 5000
        avg = sum(dif) / len(dif)
        out[p] = {"avg_differential_pct": avg, "min": min(dif), "max": max(dif),
                  "long_financing_usd_per_night_0.01lot_ACT360": 1000 * px * avg / 100 / 360,
                  "in_pips_per_night": (1000 * px * avg / 100 / 360) / 0.10,
                  "model_swap_cost_used_pips_per_night": SWAP_PIPS_NIGHT,
                  "note": "broker swap = financing minus broker markup; FundedNext swap rates are not published in readable text"}
    return out


def run():
    rates = load_rates(); fx = load_h10()
    ev = events(rates, PRE_START, PRE_END)
    res = {"pretest": {}, "gates": {}}
    rows = {h: pretest_rows(ev, fx, h) for h in HORIZONS}
    for h in HORIZONS:
        res["pretest"][f"h{h}"] = cluster_stats(rows[h])
        res["pretest"][f"h{h}_net_pips_mean_pair_events"] = sum(r["net_pips"] for r in rows[h]) / len(rows[h])
        res["pretest"][f"h{h}_gross_pips_mean_pair_events"] = sum(r["signed_pips"] for r in rows[h]) / len(rows[h])
    prim = res["pretest"][f"h{H_PRIMARY}"]
    sub = []
    for a, b in SUBPERIODS:
        s = cluster_stats([r for r in rows[H_PRIMARY] if a <= r["E"] <= b])
        sub.append({"from": a.isoformat(), "to": b.isoformat(), **s})
    res["pretest"]["subperiods"] = sub
    res["pretest"]["by_pair"] = {p: cluster_stats([r for r in rows[H_PRIMARY] if r["pair"] == p]) for p in PAIRS}
    res["pretest"]["usd_driven_vs_foreign_driven"] = {
        "usd_driven(>=3 pairs same date)": cluster_stats([r for r in rows[H_PRIMARY] if sum(1 for x in rows[H_PRIMARY] if x["E"] == r["E"]) >= 3]),
        "foreign_driven": cluster_stats([r for r in rows[H_PRIMARY] if sum(1 for x in rows[H_PRIMARY] if x["E"] == r["E"]) < 3])}
    rng = random.Random(SEED)
    pl = sorted(placebo(ev, fx, rng) for _ in range(N_PLACEBO))
    p95 = pl[int(0.95 * N_PLACEBO)]
    res["placebo"] = {"draws": N_PLACEBO, "p05": pl[int(0.05 * N_PLACEBO)], "p50": pl[N_PLACEBO // 2], "p95": p95,
                      "actual_percentile": 100 * sum(1 for x in pl if x < prim["mean"]) / N_PLACEBO}
    dev_ev = events(rates, date(2022, 12, 20), date(2024, 12, 31))
    dr = dev_rows(dev_ev)
    ok = [r for r in dr if not r["missing_bar"]]
    res["dev_confirmation"] = {"pair_events": len(ok), "missing_bar_events": len(dr) - len(ok), **cluster_stats(ok),
                               "mean_net_pips": (sum(r["net_pips"] for r in ok) / len(ok)) if ok else None,
                               "mean_gross_pips": (sum(r["signed_pips"] for r in ok) / len(ok)) if ok else None}
    g = res["gates"]
    g["G1_primary_t_ge_2.5_and_mean_gt_0"] = bool(prim["t"] is not None and prim["t"] >= T_GATE and prim["mean"] > 0)
    g["G2_positive_in_ge_2_of_3_subperiods"] = sum(1 for s in sub if s["mean"] and s["mean"] > 0) >= 2
    g["G3_mean_net_pips_after_costs_gt_0"] = res["pretest"][f"h{H_PRIMARY}_net_pips_mean_pair_events"] > 0
    g["G4_actual_above_placebo_p95"] = prim["mean"] > p95
    g["G5_dev_2023_24_mean_net_pips_gt_0"] = bool(res["dev_confirmation"]["mean_net_pips"] is not None and res["dev_confirmation"]["mean_net_pips"] > 0)
    res["decision"] = "PASS_IMPLEMENT_ONE_FROZEN_STRATEGY" if all(g.values()) else "REJECT"
    res["secondary_D1_carry_level"] = carry_diag(rates, fx)
    res["secondary_D3_financing_2023_24"] = financing_table(rates)
    with open(os.path.join(OUT, "EVENT_STUDY_PAIR_EVENTS.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["sample", "effective_date_E", "pair", "delta_differential_bp", "entry", "exit", "signed_return_pct", "signed_pips",
                    "net_pips_after_costs", "missing_bar"])
        for r in rows[H_PRIMARY]:
            w.writerow(["PRETEST_H10", r["E"], r["pair"], r["dd_bp"], r["entry"], r["exit"], f"{100 * r['signed']:.4f}",
                        f"{r['signed_pips']:.1f}", f"{r['net_pips']:.1f}", ""])
        for r in dr:
            w.writerow(["DEV_M15_2023_24", r["E"], r["pair"], r["dd_bp"], r["entry"], r["exit"],
                        "" if r["missing_bar"] else f"{100 * r['signed']:.4f}", "" if r["missing_bar"] else f"{r['signed_pips']:.1f}",
                        "" if r["missing_bar"] else f"{r['net_pips']:.1f}", r["missing_bar"]])
    json.dump(res, open(os.path.join(OUT, "event_study_results.json"), "w"), indent=1, default=str)
    print(json.dumps({k: v for k, v in res.items() if not k.startswith("secondary")}, indent=1, default=str))
    print(json.dumps({k: v for k, v in res.items() if k.startswith("secondary")}, indent=1, default=str))


if __name__ == "__main__":
    {"power": power, "run": run}[sys.argv[1]]()
