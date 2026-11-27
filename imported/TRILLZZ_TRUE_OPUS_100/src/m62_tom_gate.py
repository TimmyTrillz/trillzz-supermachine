"""Gate M62 (equity-index turn-of-month) exactly as sealed in outputs/m62_tom/M62_TOM_PREREGISTRATION.md (refuses on mismatch).
Unconditional only: window count, window RMS, costs incl. real demo swap debits, cross-index |corr|, min-lot feasibility.
The window MEAN return is deliberately never written or printed. Writes outputs/m62_tom/m62_tom_gate.json."""
import hashlib
import json
import math
import os
import sys
from datetime import timedelta
from statistics import NormalDist

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import multi_trend as mt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "outputs", "m62_tom")
PRE, SEAL = os.path.join(OUT, "M62_TOM_PREREGISTRATION.md"), os.path.join(OUT, "M62_TOM_SEAL_SHA256.txt")
IDX = ["US500", "US30", "DE40"]
SPREAD = {"US500": 0.8, "US30": 3.0, "DE40": 2.0}
SWAP_LONG = {"US500": (0.31, "USD"), "US30": (2.21, "USD"), "DE40": (0.70, "EUR")}
MIN_LOT = {"US500": 0.1, "US30": 0.1, "DE40": 1.0}
N_TESTS, CEIL, LIT, RISK = 34, 0.15, 0.25, 187.5


def check_seal():
    h = hashlib.sha256(open(PRE, "rb").read()).hexdigest()
    if h not in open(SEAL, encoding="utf-8").read():
        raise SystemExit("preregistration hash mismatch")
    return h


def windows(bars):
    """{(y, m): (entry_time, entry_px, exit_time, exit_px)} per the sealed window definition."""
    days = {}
    for t, o, *_ in bars:
        days.setdefault(t.date(), []).append((t, o))
    by_month = {}
    for d in sorted(days):
        by_month.setdefault((d.year, d.month), []).append(d)

    def open_at_10(d):
        for t, o in days[d]:
            if t.hour >= 10:
                return t, o
        return None

    out = {}
    keys = sorted(by_month)
    for i in range(len(keys) - 1):
        ym, nxt = keys[i], keys[i + 1]
        if not ((2012, 9) <= ym <= (2024, 11)) or len(by_month[nxt]) < 3:
            continue
        a, b = open_at_10(by_month[ym][-1]), open_at_10(by_month[nxt][2])
        if a and b:
            out[ym] = (a[0], a[1], b[0], b[1])
    return out


def nights_charged(t0, t1):
    n, d = 0, t0.date()
    while d < t1.date():
        if d.weekday() < 5:
            n += 3 if d.weekday() == 4 else 1
        d += timedelta(days=1)
    return n


def main():
    seal = check_seal()
    sp = mt.specs()
    fxb = {"EURUSD": mt.CloseLookup(mt.load_bars("EURUSD"))}
    per, rets = {}, {}
    for s in IDX:
        w = windows(mt.load_bars(s))
        r = {k: math.log(v[3] / v[1]) for k, v in w.items()}
        rets[s] = r
        rms = math.sqrt(sum(x * x for x in r.values()) / len(r))
        costs, nights = [], []
        for k, (t0, p0, t1, p1) in w.items():
            spr = SPREAD[s]
            trade = (spr + 2 * 0.25 * spr) / p0
            n = nights_charged(t0, t1)
            nights.append(n)
            sw, ccy = SWAP_LONG[s]
            fx = mt.fx_to_usd(ccy, t0, fxb)
            swap_frac = n * sw * fx / (sp[s]["contract"] * p0 * fx)        # per unit, as a fraction of price
            costs.append(trade + swap_frac)
        cost = sum(costs) / len(costs)
        avgp = sum(v[1] for v in w.values()) / len(w)
        fx_avg = 1.1 if SWAP_LONG[s][1] == "EUR" else 1.0
        stop = 3 * rms * avgp
        rt = (SPREAD[s] * 1.5) * MIN_LOT[s] * sp[s]["contract"] * fx_avg
        risk_min = stop * MIN_LOT[s] * sp[s]["contract"] * fx_avg + rt
        per[s] = {"windows": len(r), "first": f"{min(w)[0]}-{min(w)[1]:02d}", "last": f"{max(w)[0]}-{max(w)[1]:02d}",
                  "rms_window_ret": rms, "rms_points_at_avg_price": rms * avgp, "cost_over_rms": cost / rms,
                  "median_nights_charged": sorted(nights)[len(nights) // 2], "min_lot_planned_risk_usd": risk_min,
                  "min_lot_fits_187_50": risk_min <= RISK}
    cors = []
    for i, a in enumerate(IDX):
        for b in IDX[i + 1:]:
            c = sorted(set(rets[a]) & set(rets[b]))
            x, y = [rets[a][k] for k in c], [rets[b][k] for k in c]
            mx, my = sum(x) / len(x), sum(y) / len(y)
            sxy = sum((u - mx) * (v - my) for u, v in zip(x, y))
            cors.append(abs(sxy / math.sqrt(sum((u - mx) ** 2 for u in x) * sum((v - my) ** 2 for v in y))))
    rho = sum(cors) / len(cors)
    n = min(v["windows"] for v in per.values())
    breadth = 3 / (1 + 2 * rho)
    n_eff = n * breadth
    nd = NormalDist()
    K = nd.inv_cdf(1 - 0.05 / N_TESTS) + nd.inv_cdf(0.8)
    mde = K / math.sqrt(n_eff)
    mc = sum(v["cost_over_rms"] for v in per.values()) / len(per)
    s_req = mde + mc
    need_n = (K / (CEIL - mc)) ** 2 / breadth if CEIL > mc else None
    res = {"preregistration_sha256": seal, "per_index": per, "mean_abs_corr": rho, "breadth": breadth, "windows": n,
           "N_eff": n_eff, "K": K, "MDE_sharpe": mde, "mean_cost_over_rms": mc, "S_req": s_req,
           "P1_ceiling_0.15": s_req <= CEIL, "P2_literature_0.25": s_req <= LIT,
           "P3_min_lot_fits": all(v["min_lot_fits_187_50"] for v in per.values()),
           "windows_needed_for_P1": need_n, "years_needed_for_P1": need_n / 12 if need_n else None}
    res["PASS"] = res["P1_ceiling_0.15"] and res["P2_literature_0.25"] and res["P3_min_lot_fits"]
    os.makedirs(OUT, exist_ok=True)
    json.dump(res, open(os.path.join(OUT, "m62_tom_gate.json"), "w", encoding="utf-8"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
