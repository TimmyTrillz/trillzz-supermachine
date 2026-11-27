"""Power-first gates G1-G3 exactly as frozen in outputs/mt5/NEXT_GATES_PREREGISTRATION.md (refuses on hash mismatch).
Unconditional quantities only (counts, RMS of window returns, uncentred cross-pair second moments, costs). No signal is
combined with a future return. Data: MetaQuotes-Demo M15 bid bars external_data/mt5_demo/hist (<= 2024-12-31).
Writes outputs/mt5/next_gates.json.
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
from fxlab.data import ROOT
from fxlab import tz
from mt5_pilot_quality import read_rates, q

PRE = os.path.join(ROOT, "outputs", "mt5", "NEXT_GATES_PREREGISTRATION.md")
SEAL = os.path.join(ROOT, "outputs", "mt5", "NEXT_GATES_SEAL_SHA256.txt")
SYM = ("AUDUSD", "EURUSD", "GBPUSD", "NZDUSD")
PIP = 0.0001
SLIP2, COMM = 0.6, 1.4
K = 3.34


def check_seal():
    h = hashlib.sha256(open(PRE, "rb").read()).hexdigest()
    if h not in open(SEAL).read():
        raise SystemExit("preregistration hash mismatch")
    return h


def load(sym, y0, y1):
    rows = []
    for y in range(y0, y1 + 1):
        rows += read_rates(os.path.join(ROOT, "external_data", "mt5_demo", "hist", f"{sym}_M15_{y}.csv"))
    return rows


def spreads():
    out = defaultdict(dict)
    for r in csv.DictReader(open(os.path.join(ROOT, "outputs", "v12", "ticks_v12", "EXECUTION_COST_DISTRIBUTIONS.csv"))):
        if r["sample_era"] == "2023-24":
            out[r["pair"]][r["session_utc"].split(" (")[0]] = float(r["spread_median_pips"])
    prof = defaultdict(dict)
    for r in csv.DictReader(open(os.path.join(ROOT, "outputs", "v12", "REOPEN_SPREAD_PROFILE.csv"))):
        prof[r["pair"]][r["point_in_timeline"]] = float(r["spread_median_pips"])
    return out, prof


def rms(v):
    return math.sqrt(sum(x * x for x in v) / len(v))


def g1(data, prof):
    ev = []
    for s in SYM:
        rows = data[s]; ts = [r[0] for r in rows]; idx = {t: i for i, t in enumerate(ts)}
        for k in range(1, len(rows)):
            if ts[k].year < 2015 or ts[k] - ts[k - 1] < timedelta(hours=40):
                continue
            gap = (rows[k][1] - rows[k - 1][4]) / PIP
            if abs(gap) < 10:
                continue
            e = k
            while e < len(rows) and ts[e] < ts[k] + timedelta(minutes=60):
                e += 1
            if e >= len(rows):
                continue
            rec = {"pair": s, "week": (ts[k] - timedelta(days=ts[k].weekday())).date(), "absgap": abs(gap), "sign": 1 if gap > 0 else -1}
            for hn, hrs in (("A_4h", 4), ("B_20h", 20)):
                x = e
                while x + 1 < len(rows) and ts[x + 1] <= ts[e] + timedelta(hours=hrs) - timedelta(minutes=15):
                    x += 1
                rec[hn] = (rows[x][4] - rows[e][1]) / PIP
            ev.append(rec)
    out = {"events": len(ev), "abs_gap_mean": sum(e["absgap"] for e in ev) / len(ev)}
    for hn in ("A_4h", "B_20h"):
        r = rms([e[hn] for e in ev])
        byw = defaultdict(dict)
        for e in ev:
            byw[e["week"]][e["pair"]] = -e["sign"] * e[hn]
        sq = {p: sum(v[p] ** 2 for v in byw.values() if p in v) / max(1, sum(1 for v in byw.values() if p in v)) for p in SYM}
        num = cnt = 0
        for v in byw.values():
            ps = sorted(v)
            for i in range(len(ps)):
                for j in range(i + 1, len(ps)):
                    num += v[ps[i]] * v[ps[j]] / math.sqrt(sq[ps[i]] * sq[ps[j]]); cnt += 1
        rho = num / cnt if cnt else 0; m = len(ev) / len(byw)
        neff = len(ev) / (1 + (m - 1) * max(rho, 0))
        cost = sum(0.5 * (prof[e["pair"]]["ENTRY bar (open)"] + prof[e["pair"]][f"EXIT {hn} (close)"]) + SLIP2 + COMM for e in ev) / len(ev)
        mde = K * r / math.sqrt(neff); ceil = 0.25 * out["abs_gap_mean"]
        out[hn] = {"rms": r, "rho": rho, "weeks": len(byw), "N_eff": neff, "MDE_net": mde, "cost": cost, "required_gross": mde + cost, "ceiling": ceil,
                   "pass": mde + cost <= ceil and neff >= 60}
    out["PASS"] = out["A_4h"]["pass"] or out["B_20h"]["pass"]
    return out


def g2(data, sp):
    """Return 00:00->01:00 UTC (bars 00:00..00:45 UTC) each weekday 2015-2024; server time = UTC+2/+3 (EU rule)."""
    rets = {}
    for s in ("AUDUSD", "NZDUSD"):
        rows = data[s]; idx = {r[0]: r for r in rows}; out = {}
        d = datetime(2015, 1, 1)
        while d.year <= 2024:
            if d.weekday() < 5:
                u0 = d  # 00:00 UTC of day d
                b0 = tz.broker_offset_hours(u0 + timedelta(hours=2)); s0 = u0 + timedelta(hours=b0)
                a = idx.get(s0); z = idx.get(s0 + timedelta(minutes=45))
                if a and z:
                    out[d.date()] = (z[4] - a[1]) / PIP
            d += timedelta(days=1)
        rets[s] = out
    days = sorted(set(rets["AUDUSD"]) & set(rets["NZDUSD"]))
    a = [rets["AUDUSD"][x] for x in days]; n = [rets["NZDUSD"][x] for x in days]
    ma, mn = sum(a) / len(a), sum(n) / len(n)
    rho = sum((x - ma) * (y - mn) for x, y in zip(a, n)) / math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mn) ** 2 for y in n))
    meff = 2 / (1 + rho)
    res = {"days": len(days), "rho_AUD_NZD": rho, "m_eff": meff}
    for s, v in (("AUDUSD", a), ("NZDUSD", n)):
        r = rms(v); cost = sp[s]["Asia"] + SLIP2 + COMM
        mde = K * r / math.sqrt(len(days) * meff)
        res[s] = {"rms": r, "cost": cost, "MDE_net": mde, "required_gross": mde + cost, "ceiling_0.15_rms": 0.15 * r, "required_per_trade_sharpe": (mde + cost) / r,
                  "pass": mde + cost <= 0.15 * r}
    res["PASS"] = res["AUDUSD"]["pass"] or res["NZDUSD"]["pass"]
    return res


def g3(data, sp):
    """Weekly equal-weight basket of the 4 XXXUSD pairs, Friday last bar close to next Friday last bar close, 2010-2024."""
    closes = {}
    for s in SYM:
        rows = data[s]; wk = {}
        for t, o, h, l, c, *_ in rows:
            if t.weekday() == 4:
                wk[(t - timedelta(days=4)).date()] = (t, c)       # keyed by Monday of the week; keep last Friday bar
        closes[s] = {k: v[1] for k, v in wk.items()}
    weeks = sorted(set.intersection(*[set(v) for v in closes.values()]))
    rets = []
    for w0, w1 in zip(weeks, weeks[1:]):
        if (w1 - w0).days != 7:
            continue
        rets.append(sum(math.log(closes[s][w1] / closes[s][w0]) for s in SYM) / 4)
    r = rms(rets)
    price = {s: sum(closes[s].values()) / len(closes[s]) for s in SYM}
    cost = sum((sp[s]["Rollover"] + SLIP2 + COMM) * PIP / price[s] for s in SYM) / 4       # % of notional, equal weight
    mde = K * r / math.sqrt(len(rets))
    return {"weeks": len(rets), "rms_weekly_basket_pct": 100 * r, "cost_pct": 100 * cost, "MDE_net_pct": 100 * mde, "required_gross_pct": 100 * (mde + cost),
            "ceiling_0.15_rms_pct": 15 * r, "required_per_trade_sharpe": (mde + cost) / r, "PASS": mde + cost <= 0.15 * r}


def main():
    seal = check_seal()
    sp, prof = spreads()
    data = {s: load(s, 2010, 2024) for s in SYM}
    res = {"preregistration_sha256": seal, "G1_weekend_reopen_regate": g1(data, prof), "G2_tokyo_fix": g2(data, sp), "G3_weekly_dollar_reversal": g3(data, sp)}
    json.dump(res, open(os.path.join(ROOT, "outputs", "mt5", "next_gates.json"), "w"), indent=1, default=str)
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
