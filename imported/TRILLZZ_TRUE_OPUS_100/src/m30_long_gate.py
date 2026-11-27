"""Gate M30-LONG exactly as sealed (prereg 3709a3ce + amendment RA1 4e7554f3; refuses on mismatch).
Unconditional only: weekly RMS of Tue->Tue H.10 returns, mean |corr|, COT-only trade counts, today's retail costs incl.
7 swap charges, Sleeve C stop feasibility. No signal is combined with a future return; no mean return is written.
Writes outputs/m30_long/m30_long_gate.json."""
import csv
import glob
import hashlib
import io
import json
import math
import os
import sys
import zipfile
from datetime import date, timedelta
from statistics import NormalDist

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "outputs", "m30_long")
SEALS = [("M30_LONG_PREREGISTRATION.md", "M30_LONG_SEAL_SHA256.txt"),
         ("M30_LONG_AMENDMENT_RA1.md", "M30_LONG_AMENDMENT_RA1_SEAL_SHA256.txt")]
ZIPS = os.path.join(ROOT, "external_data", "raw", "cftc_legacy", "zips")
H10 = os.path.join(ROOT, "external_data", "raw", "fred_h10_long")
ORDER = ["AUD", "NZD", "EUR", "GBP", "JPY", "CHF", "CAD"]
PAIR = {"EUR": "EURUSD", "GBP": "GBPUSD", "AUD": "AUDUSD", "NZD": "NZDUSD", "JPY": "USDJPY", "CHF": "USDCHF", "CAD": "USDCAD"}
SERIES = {"AUDUSD": "DEXUSAL", "NZDUSD": "DEXUSNZ", "GBPUSD": "DEXUSUK", "USDJPY": "DEXJPUS", "USDCHF": "DEXSZUS",
          "USDCAD": "DEXCAUS", "EURUSD": "DEXUSEU"}
USD_BASE = {"USDJPY", "USDCHF", "USDCAD"}
SPREAD = {"EURUSD": 1.0, "AUDUSD": 1.2, "GBPUSD": 1.4, "NZDUSD": 1.6, "USDJPY": 1.0, "USDCHF": 1.5, "USDCAD": 1.5}
SWAP_PTS = {"AUDUSD": (6.3, -14.8), "NZDUSD": (2.8, -6.7), "EURUSD": (-0.7, -1.0), "GBPUSD": (-0.2, -2.2),
            "USDJPY": (-0.1, -0.6), "USDCHF": (0.1, -1.0), "USDCAD": (-0.8, -0.4)}
EUR_FROM = date(1999, 1, 5)
N_TESTS, CEIL, MIN_NEFF, LOOKBACK = 35, 0.15, 300, 156


def check_seals():
    hs = []
    for pre, seal in SEALS:
        h = hashlib.sha256(open(os.path.join(OUT, pre), "rb").read()).hexdigest()
        if h not in open(os.path.join(OUT, seal), encoding="utf-8").read():
            raise SystemExit(f"hash mismatch: {pre}")
        hs.append(h)
    return hs


def load_cot():
    x = {c: {} for c in ORDER}
    for f in sorted(glob.glob(os.path.join(ZIPS, "*.zip"))):
        with zipfile.ZipFile(f) as z:
            for n in z.namelist():
                for r in csv.DictReader(io.TextIOWrapper(z.open(n), encoding="latin-1")):
                    code = r["CFTC Contract Market Code"].strip()
                    s = r["As of Date in Form YYMMDD"].strip()
                    d = date((1900 if s[:2] > "50" else 2000) + int(s[:2]), int(s[2:4]), int(s[4:6]))
                    if d > date(2024, 12, 31):
                        raise SystemExit("COT row after 2024: refusing")
                    c = {"232741": "AUD", "112741": "NZD", "096742": "GBP", "097741": "JPY", "092741": "CHF",
                         "090741": "CAD"}.get(code)
                    if code == "094741" and d <= date(1998, 12, 31):
                        c = "EUR"
                    if code == "099741" and d >= date(1999, 1, 1):
                        c = "EUR"
                    if not c:
                        continue
                    oi = float(r["Open Interest (All)"] or 0)
                    if oi > 0:
                        x[c][d] = (float(r["Noncommercial Positions-Long (All)"]) - float(r["Noncommercial Positions-Short (All)"])) / oi
    return x


def zscores(series):
    ds = sorted(series)
    out = {}
    for i in range(LOOKBACK - 1, len(ds)):
        w = [series[d] for d in ds[i - LOOKBACK + 1:i + 1]]
        mu = sum(w) / LOOKBACK
        sd = math.sqrt(sum((v - mu) ** 2 for v in w) / (LOOKBACK - 1))
        if sd > 0:
            out[ds[i]] = (series[ds[i]] - mu) / sd
    return out


def load_h10(pair):
    out = {}
    with open(os.path.join(H10, SERIES[pair] + ".csv"), newline="") as f:
        for r in csv.reader(f):
            if not r or not r[0][:1].isdigit() or r[1] in (".", ""):
                continue
            d = date.fromisoformat(r[0])
            if d > date(2024, 12, 31):
                raise SystemExit("H.10 row after 2024: refusing")
            out[d] = float(r[1])
    return out


def price_on_or_before(px, d, maxback=6):
    for k in range(maxback + 1):
        v = px.get(d - timedelta(days=k))
        if v:
            return v
    return None


def main():
    seals = check_seals()
    px = {p: load_h10(p) for p in PAIR.values()}
    z = {c: zscores(s) for c, s in load_cot().items()}
    first_z = min(min(v) for v in z.values() if v)
    # Tuesdays from first possible entry to last full week of 2024
    t = date(1986, 1, 7)
    while t.weekday() != 1:
        t += timedelta(days=1)
    rets, weeks, n_hist = {p: {} for p in PAIR.values()}, [], {}
    while t + timedelta(days=7) <= date(2024, 12, 31):
        for p in PAIR.values():
            a, b = price_on_or_before(px[p], t), price_on_or_before(px[p], t + timedelta(days=7))
            if a and b:
                rets[p][t] = math.log(b / a)
        # picks: latest report with as-of <= t - 7, per currency
        cand = []
        for c in ORDER:
            if c == "EUR" and t < EUR_FROM:
                continue
            ds = [d for d in z[c] if d <= t - timedelta(days=7)]
            if not ds:
                continue
            d = max(ds)
            if (t - d).days > 28:          # stale beyond 4 weeks: not usable
                continue
            zz = z[c][d]
            if abs(zz) >= 1.0 and PAIR[c] in rets and t in rets[PAIR[c]]:
                cand.append((abs(zz), ORDER.index(c), c))
        cand.sort(key=lambda q: (-q[0], q[1]))
        n = min(len(cand), 3)
        if any(z[c] and min(z[c]) <= t - timedelta(days=7) for c in ORDER):
            weeks.append((t, n))
            n_hist[n] = n_hist.get(n, 0) + 1
        t += timedelta(days=7)
    per = {}
    for p, r in rets.items():
        v = list(r.values())
        rms = math.sqrt(sum(x * x for x in v) / len(v))
        pip = 0.01 if p.endswith("JPY") else 0.0001
        prices = [price_on_or_before(px[p], d) for d in r]
        lo, sh = SWAP_PTS[p]
        swap = 7 * (max(0.0, -lo) + max(0.0, -sh)) / 2 / 10
        costs = []
        for pr in prices:
            pv = 1000 * pip / pr if p in USD_BASE else 1000 * pip
            costs.append((SPREAD[p] + 0.6 + 0.14 / pv + swap) * pip / pr)
        cost = sum(costs) / len(costs)
        avgp = sum(prices) / len(prices)
        pv = 1000 * pip / avgp if p in USD_BASE else 1000 * pip
        stop = (50 - (SPREAD[p] + 0.6) * pv - 0.14) / pv
        sd_pips = rms * avgp / pip
        per[p] = {"weeks": len(v), "rms_weekly_ret": rms, "rms_pips": sd_pips, "cost_over_rms": cost / rms,
                  "P_stop_week": 2 * NormalDist().cdf(-stop / sd_pips)}
    cors = []
    ps = list(rets)
    for i, a in enumerate(ps):
        for b in ps[i + 1:]:
            c = sorted(set(rets[a]) & set(rets[b]))
            x, y = [rets[a][k] for k in c], [rets[b][k] for k in c]
            mx, my = sum(x) / len(x), sum(y) / len(y)
            sxy = sum((u - mx) * (w - my) for u, w in zip(x, y))
            cors.append(abs(sxy / math.sqrt(sum((u - mx) ** 2 for u in x) * sum((w - my) ** 2 for w in y))))
    rho = sum(cors) / len(cors)
    n_eff = sum(n / (1 + (n - 1) * rho) for _, n in weeks if n)
    nd = NormalDist()
    K = nd.inv_cdf(1 - 0.05 / N_TESTS) + nd.inv_cdf(0.8)
    mc = sum(v["cost_over_rms"] for v in per.values()) / len(per)
    s_req = K / math.sqrt(n_eff) + mc
    stops = sorted(v["P_stop_week"] for v in per.values())
    active = [t for t, n in weeks if n]
    res = {"seals": [h[:8] for h in seals], "first_usable_z": str(first_z), "weeks_counted": len(weeks),
           "first_trade_week": str(active[0]) if active else None, "last_trade_week": str(active[-1]) if active else None,
           "trades_per_week_histogram": dict(sorted(n_hist.items())), "pair_trades_total": sum(k * v for k, v in n_hist.items()),
           "mean_abs_corr_weekly": rho, "N_eff": n_eff, "K": K, "MDE_sharpe": K / math.sqrt(n_eff),
           "mean_cost_over_rms": mc, "S_req": s_req, "median_P_stop_week": stops[len(stops) // 2],
           "P1_power": s_req <= CEIL, "P2_sample": n_eff >= MIN_NEFF, "P3_account": stops[len(stops) // 2] <= 0.25,
           "per_pair": per}
    res["PASS"] = res["P1_power"] and res["P2_sample"] and res["P3_account"]
    json.dump(res, open(os.path.join(OUT, "m30_long_gate.json"), "w", encoding="utf-8"), indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != "per_pair"}, indent=1))
    for p, v in per.items():
        print(f"{p}: weeks {v['weeks']} rms {v['rms_pips']:.0f}p cost/rms {v['cost_over_rms']:.3f}")


if __name__ == "__main__":
    main()
