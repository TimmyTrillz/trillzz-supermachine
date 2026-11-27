"""Gate M30-COT exactly as frozen in outputs/m30_cot/M30_COT_GATE_PREREGISTRATION.md (refuses on hash mismatch).
Unconditional only: weekly RMS (Tue 10:00 -> Tue 10:00 server), mean |corr|, COT-only trade counts, costs incl. 7 swap
charges, Sleeve C stop feasibility. No signal is combined with a future return. Writes outputs/m30_cot/m30_cot_gate.json."""
import hashlib
import json
import math
import os
import sys
from datetime import date, timedelta
from statistics import NormalDist

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab import cot
from fxlab import risk_policies as rp
from m01_tsmom_replay import load_bars, pip, pip_value, rt_cost_usd, SPREAD, SWAP_PTS, SLIP, COMM_RT, UNITS, USD_BASE

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "outputs", "m30_cot")
PRE = os.path.join(OUT, "M30_COT_GATE_PREREGISTRATION.md")
SEAL = os.path.join(OUT, "M30_COT_GATE_SEAL_SHA256.txt")
N_TESTS, N_TESTS_ALL, CEIL, MIN_NEFF, SWAP_CHARGES_WEEK = 31, 70, 0.15, 300, 7


def check_seal():
    h = hashlib.sha256(open(PRE, "rb").read()).hexdigest()
    if h not in open(SEAL, encoding="utf-8").read():
        raise SystemExit("preregistration hash mismatch")
    return h


def tuesday_opens(bars):
    out = {}
    for t, o, *_ in bars:
        if t.weekday() == 1 and t.hour >= 10 and t.date() not in out:
            out[t.date()] = o
    return out


def main():
    seal = check_seal()
    pairs = list(cot.PAIR.values())
    tue = {p: tuesday_opens(load_bars(p)) for p in pairs}
    rets, per = {}, {}
    for p in pairs:
        r = {}
        for d, px in tue[p].items():
            nx = d + timedelta(days=7)
            if nx in tue[p] and date(2010, 1, 1) <= d and nx <= date(2024, 12, 31):
                r[d] = math.log(tue[p][nx] / px)
        rets[p] = r
        vals = list(r.values())
        rms = math.sqrt(sum(x * x for x in vals) / len(vals))
        prices = [tue[p][d] for d in r]
        avgp = sum(prices) / len(prices)
        lo, sh = SWAP_PTS[p]
        swap_pips = SWAP_CHARGES_WEEK * (max(0.0, -lo) + max(0.0, -sh)) / 2 / 10
        cost = sum((SPREAD[p] + 2 * SLIP + COMM_RT / pip_value(p, px) + swap_pips) * pip(p) / px for px in prices) / len(prices)
        pv = pip_value(p, avgp)
        stop = (rp.SLEEVE_C["per_trade"] - rt_cost_usd(p, avgp)) / pv
        sd_pips = rms * avgp / pip(p)
        per[p] = {"weeks": len(vals), "rms_weekly_ret": rms, "rms_weekly_pips": sd_pips, "cost_over_rms": cost / rms,
                  "swap_pips_week": swap_pips, "stop_pips": stop, "P_stop_week": 2 * NormalDist().cdf(-stop / sd_pips)}
    cors = []
    for i, a in enumerate(pairs):
        for b in pairs[i + 1:]:
            common = sorted(set(rets[a]) & set(rets[b]))
            x, y = [rets[a][d] for d in common], [rets[b][d] for d in common]
            mx, my = sum(x) / len(x), sum(y) / len(y)
            sxy = sum((u - mx) * (v - my) for u, v in zip(x, y))
            sx, sy = math.sqrt(sum((u - mx) ** 2 for u in x)), math.sqrt(sum((v - my) ** 2 for v in y))
            cors.append(abs(sxy / (sx * sy)))
    rho = sum(cors) / len(cors)
    crowd = cot.load_crowding()
    z = {c: cot.zscores(s) for c, s in crowd.items()}
    picks = cot.weekly_picks(z)
    weeks = {d: v for d, v in picks.items() if date(2010, 1, 1) <= d + timedelta(days=7) <= date(2024, 12, 24)}
    hist = {}
    n_eff = 0.0
    for d, sel in weeks.items():
        n = len(sel)
        hist[n] = hist.get(n, 0) + 1
        if n:
            n_eff += n / (1 + (n - 1) * rho)
    nd = NormalDist()
    K = nd.inv_cdf(1 - 0.05 / N_TESTS) + nd.inv_cdf(0.8)
    K_all = nd.inv_cdf(1 - 0.05 / N_TESTS_ALL) + nd.inv_cdf(0.8)
    mc = sum(v["cost_over_rms"] for v in per.values()) / len(per)
    s_req = K / math.sqrt(n_eff) + mc
    ps = sorted(v["P_stop_week"] for v in per.values())
    med = ps[len(ps) // 2]
    first_z = {c: min(v) for c, v in z.items() if v}
    res = {"preregistration_sha256": seal, "pairs": per, "mean_abs_corr_weekly": rho, "weeks_counted": len(weeks),
           "trades_per_week_histogram": dict(sorted(hist.items())), "pair_trades_total": sum(k * v for k, v in hist.items()),
           "N_eff": n_eff, "K_binding_31": K, "K_sensitivity_70": K_all, "MDE_sharpe": K / math.sqrt(n_eff),
           "mean_cost_over_rms": mc, "S_req": s_req, "S_req_if_70_tests": K_all / math.sqrt(n_eff) + mc,
           "median_P_stop_week": med, "first_z_date": {c: str(d) for c, d in first_z.items()},
           "P1_power": s_req <= CEIL, "P2_sample": n_eff >= MIN_NEFF, "P3_account": med <= 0.25}
    res["PASS"] = res["P1_power"] and res["P2_sample"] and res["P3_account"]
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "m30_cot_gate.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != "pairs"}, indent=1))
    for p, v in per.items():
        print(f"{p}: rms {v['rms_weekly_pips']:.0f}p cost/rms {v['cost_over_rms']:.3f} swap {v['swap_pips_week']:.1f}p P(stop) {v['P_stop_week']:.1%}")


if __name__ == "__main__":
    main()
