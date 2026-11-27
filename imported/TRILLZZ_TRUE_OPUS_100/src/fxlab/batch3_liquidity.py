"""Batch 3: causal daily stress proxies (no returns are computed in this module).

All values for broker day D use only bars of completed days <= D. z-scores for day D use the 60 completed trading
days BEFORE D (D itself is excluded from its own baseline).

PROXY (primary, frozen in BATCH3_FROZEN_REGISTER.md):
  Corwin-Schultz (2012) high-low estimator applied to consecutive M15 BID bars within broker hours 03:00-21:45.
  For bars (1, 2): beta = ln(H1/L1)^2 + ln(H2/L2)^2 ; gamma = ln(max(H1,H2)/min(L1,L2))^2 ;
  alpha = (sqrt(2 beta) - sqrt(beta)) / (3 - 2 sqrt2) - sqrt(gamma / (3 - 2 sqrt2)) ; S = 2(e^alpha - 1)/(1 + e^alpha);
  negative S set to 0 (as in Corwin-Schultz). Daily pair value = mean S (basis points) over valid adjacent pairs.
  IMPORTANT: the data are BID-only. Corwin-Schultz assumes highs are buyer-initiated (ask) and lows seller-initiated
  (bid). On bid-only quotes that assumption fails, so this number is NOT a spread measurement. It is a range-ratio
  proxy for short-horizon price noise / transient price pressure. It is labelled as a proxy throughout.
BENCHMARKS (same construction, same z-score, same threshold):
  RV   : realised variance = sum of squared M15 log returns within the same hours (volatility-clustering benchmark)
  SPR  : mean recorded broker spread_points within the same hours (the broker's own spread field; often 0)
Cross-pair stress uses the REFERENCE pairs EURUSD, GBPUSD, NZDUSD (AUDUSD excluded to avoid a mechanical link
between the traded pair's own range and the signal): stress_D = mean over refs of z_ref,D.
"""
import math
from collections import defaultdict
from datetime import timedelta

REFS = ("EURUSD", "GBPUSD", "NZDUSD")
TRADED = "AUDUSD"
HOURS = (3, 21)          # inclusive broker hours used inside a day
Z_WINDOW = 60
K = 3 - 2 * math.sqrt(2)
Q = timedelta(minutes=15)


def cs_pair(h1, l1, h2, l2):
    if min(h1, l1, h2, l2) <= 0 or h1 < l1 or h2 < l2:
        return None
    beta = math.log(h1 / l1) ** 2 + math.log(h2 / l2) ** 2
    gamma = math.log(max(h1, h2) / min(l1, l2)) ** 2
    alpha = (math.sqrt(2 * beta) - math.sqrt(beta)) / K - math.sqrt(gamma / K)
    s = 2 * (math.exp(alpha) - 1) / (1 + math.exp(alpha))
    return max(0.0, s)


def daily_measures(b):
    """{date: {'cs': bps, 'rv': sum r^2 *1e8, 'spr': mean points, 'n': bars}} using hours HOURS only."""
    by = defaultdict(lambda: {"cs": [], "r2": 0.0, "spr": [], "n": 0})
    for k in range(b.n):
        t = b.ts[k]
        if t.weekday() >= 5 or not (HOURS[0] <= t.hour <= HOURS[1]):
            continue
        d = by[t.date()]
        d["n"] += 1
        d["spr"].append(b.spr_pts[k])
        if k > 0 and b.ts[k - 1] == t - Q and b.ts[k - 1].date() == t.date() and HOURS[0] <= b.ts[k - 1].hour:
            d["r2"] += math.log(b.c[k] / b.c[k - 1]) ** 2
            s = cs_pair(b.h[k - 1], b.l[k - 1], b.h[k], b.l[k])
            if s is not None:
                d["cs"].append(s)
    out = {}
    for day, d in by.items():
        if d["n"] < 60 or not d["cs"]:   # partial day (holiday/outage): not a valid observation
            continue
        out[day] = {"cs": 1e4 * sum(d["cs"]) / len(d["cs"]), "rv": 1e8 * d["r2"], "spr": sum(d["spr"]) / len(d["spr"]),
                    "n": d["n"]}
    return out


def zscores(series_by_day, key):
    """z for each day D vs the previous Z_WINDOW valid days (D excluded)."""
    days = sorted(series_by_day)
    z = {}
    for i, d in enumerate(days):
        if i < Z_WINDOW:
            continue
        hist = [series_by_day[x][key] for x in days[i - Z_WINDOW:i]]
        m = sum(hist) / len(hist)
        sd = (sum((v - m) ** 2 for v in hist) / (len(hist) - 1)) ** 0.5
        if sd > 0:
            z[d] = (series_by_day[d][key] - m) / sd
    return z


def cross_pair_mean_z(data, key):
    """FROZEN PRIMARY CONSTRUCTION: z-score (60 prior valid days, D excluded) of the mean across REFS of the daily
    measure. Only days where all three reference pairs have a valid measure are used."""
    ms = [daily_measures(data[s]) for s in REFS]
    common = sorted(set(ms[0]).intersection(*ms[1:]))
    avg = {d: {key: sum(m[d][key] for m in ms) / len(ms)} for d in common}
    return zscores(avg, key)


def cross_pair_stress(data, key):
    """(Pre-freeze construction, superseded on event-count grounds before any return was computed.)"""
    """{date: mean z across REFS} for days where every reference pair has a valid z."""
    zs = [zscores(daily_measures(data[s]), key) for s in REFS]
    common = set(zs[0]).intersection(*zs[1:])
    return {d: sum(z[d] for z in zs) / len(zs) for d in sorted(common)}
