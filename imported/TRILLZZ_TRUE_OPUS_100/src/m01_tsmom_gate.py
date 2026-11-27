"""Gate M01-TSMOM exactly as frozen in outputs/m01_tsmom/M01_TSMOM_GATE_PREREGISTRATION.md (refuses on hash mismatch).

Unconditional quantities only: RMS of monthly log returns, cross-pair correlation breadth (m_eff), costs incl. one month
of swap, Sleeve C stop feasibility. No signal is combined with a future return; the mean return is not computed.
Data: external_data/mt5_demo/hist/<PAIR>_M15_<YEAR>.csv (MetaQuotes-Demo, 2010-2024). Writes outputs/m01_tsmom/m01_tsmom_gate.json.
"""
import csv
import hashlib
import json
import math
import os
import sys
from statistics import NormalDist

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT
from fxlab import risk_policies as rp

OUT = os.path.join(ROOT, "outputs", "m01_tsmom")
PRE = os.path.join(OUT, "M01_TSMOM_GATE_PREREGISTRATION.md")
SEAL = os.path.join(OUT, "M01_TSMOM_GATE_SEAL_SHA256.txt")
HIST = os.path.join(ROOT, "external_data", "mt5_demo", "hist")

PAIRS = ["AUDUSD", "NZDUSD", "EURUSD", "GBPUSD", "USDJPY", "USDCHF", "USDCAD"]
USD_BASE = {"USDJPY", "USDCHF", "USDCAD"}
SPREAD = {"EURUSD": 1.0, "AUDUSD": 1.2, "GBPUSD": 1.4, "NZDUSD": 1.6, "USDJPY": 1.0, "USDCHF": 1.5, "USDCAD": 1.5}
SWAP_PTS = {"AUDUSD": (6.3, -14.8), "NZDUSD": (2.8, -6.7), "EURUSD": (-0.7, -1.0), "GBPUSD": (-0.2, -2.2),
            "USDJPY": (-0.1, -0.6), "USDCHF": (0.1, -1.0), "USDCAD": (-0.8, -0.4)}
SLIP_SIDE, COMM_RT_USD, SWAP_CHARGES_PER_MONTH = 0.3, 0.14, 30
N_TESTS, N_TESTS_ALL, CEIL, LIT_SHARPE_MONTH, MAX_POS = 30, 69, 0.15, 0.4 / math.sqrt(12), 3
UNITS = 1000  # 0.01 lot


def check_seal():
    h = hashlib.sha256(open(PRE, "rb").read()).hexdigest()
    if h not in open(SEAL, encoding="utf-8").read():
        raise SystemExit("preregistration hash mismatch")
    return h


def pip(pair):
    return 0.01 if pair.endswith("JPY") else 0.0001


def pip_value_usd(pair, price):
    return UNITS * pip(pair) / price if pair in USD_BASE else UNITS * pip(pair)


def month_end_closes(pair):
    last = {}
    for y in range(2010, 2025):
        p = os.path.join(HIST, f"{pair}_M15_{y}.csv")
        with open(p, newline="") as f:
            for r in csv.DictReader(f):
                t = r["server_time"]
                if t[:4] > "2024":
                    raise SystemExit("2025+ row found: refusing")
                last[t[:7]] = float(r["close"])  # files are chronological; last write per month wins
    return dict(sorted(last.items()))


def main():
    seal = check_seal()
    closes = {p: month_end_closes(p) for p in PAIRS}
    months = sorted(set.intersection(*(set(c) for c in closes.values())))
    assert months[0] == "2010.01" and months[-1] == "2024.12", (months[0], months[-1])
    eval_months = [m for m in months if m >= "2011.01"]
    rets, per = {}, {}
    for p in PAIRS:
        c = closes[p]
        r = [math.log(c[m] / c[months[months.index(m) - 1]]) for m in eval_months]
        rets[p] = r
        prices = [c[m] for m in eval_months]
        rms = math.sqrt(sum(x * x for x in r) / len(r))
        avgp = sum(prices) / len(prices)
        lo, sh = SWAP_PTS[p]
        swap_pips = SWAP_CHARGES_PER_MONTH * (max(0.0, -lo) + max(0.0, -sh)) / 2 / 10
        trade_pips = SPREAD[p] + 2 * SLIP_SIDE
        cost_ret = []
        for px in prices:
            comm_pips = COMM_RT_USD / pip_value_usd(p, px)
            cost_ret.append((trade_pips + comm_pips + swap_pips) * pip(p) / px)
        cost = sum(cost_ret) / len(cost_ret)
        pv = pip_value_usd(p, avgp)
        rt_usd = (trade_pips + COMM_RT_USD / pv) * pv
        stop_pips = (rp.SLEEVE_C["per_trade"] - rt_usd) / pv
        sd_pips = rms * avgp / pip(p)
        p_stop = 2 * NormalDist().cdf(-stop_pips / sd_pips)
        notional_usd = UNITS * avgp if p not in USD_BASE else UNITS
        per[p] = {"months": len(r), "rms_monthly_ret": rms, "rms_monthly_pips_at_avg_price": sd_pips, "avg_price": avgp,
                  "cost_ret_mean": cost, "cost_over_rms": cost / rms, "swap_pips_month_conservative": swap_pips,
                  "trade_cost_pips_ex_swap": trade_pips + COMM_RT_USD / pv,
                  "sleeveC_stop_pips_for_50usd": stop_pips, "sleeveC_target_4R_pips": 4 * stop_pips,
                  "P_stop_hit_within_month": p_stop, "annual_vol_usd_0.01lot": rms * math.sqrt(12) * notional_usd}
    # breadth: participation ratio of the correlation matrix (tr C)^2 / tr(C^2) = n^2 / sum(c_ij^2)
    n, T = len(PAIRS), len(eval_months)
    z = {p: [(x - sum(rets[p]) / T) for x in rets[p]] for p in PAIRS}
    sd = {p: math.sqrt(sum(x * x for x in z[p]) / T) for p in PAIRS}
    corr = {a: {b: sum(x * y for x, y in zip(z[a], z[b])) / T / (sd[a] * sd[b]) for b in PAIRS} for a in PAIRS}
    m_eff = n * n / sum(corr[a][b] ** 2 for a in PAIRS for b in PAIRS)
    breadth = min(m_eff, MAX_POS)
    n_eff = T * breadth
    nd = NormalDist()
    K = nd.inv_cdf(1 - 0.05 / N_TESTS) + nd.inv_cdf(0.8)
    K_all = nd.inv_cdf(1 - 0.05 / N_TESTS_ALL) + nd.inv_cdf(0.8)
    mean_cost_over_rms = sum(v["cost_over_rms"] for v in per.values()) / n
    s_req = K / math.sqrt(n_eff) + mean_cost_over_rms
    s_req_all = K_all / math.sqrt(n_eff) + mean_cost_over_rms
    p_stops = sorted(v["P_stop_hit_within_month"] for v in per.values())
    med_stop = p_stops[len(p_stops) // 2]
    vol_book = sorted((v["annual_vol_usd_0.01lot"] for v in per.values()))
    exp_usd_yr = MAX_POS * 0.4 * (sum(vol_book) / n)
    P1, P2, P3 = s_req <= CEIL, s_req <= LIT_SHARPE_MONTH, med_stop <= 0.25
    res = {"preregistration_sha256": seal, "eval_months": [eval_months[0], eval_months[-1], T], "pairs": per,
           "correlation": corr, "m_eff": m_eff, "tradable_breadth": breadth, "N_eff": n_eff,
           "K_binding_30_tests": K, "K_sensitivity_69_tests": K_all, "MDE_sharpe_per_trade": K / math.sqrt(n_eff),
           "mean_cost_over_rms": mean_cost_over_rms, "S_req": s_req, "S_req_if_69_tests": s_req_all,
           "ceiling_P1": CEIL, "literature_P2": LIT_SHARPE_MONTH, "median_P_stop": med_stop,
           "illustrative_expected_usd_per_year_at_lit_sharpe_3pos": exp_usd_yr,
           "P1_power": P1, "P2_plausible": P2, "P3_account": P3, "PASS": P1 and P2 and P3}
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "m01_tsmom_gate.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    print(json.dumps({k: v for k, v in res.items() if k not in ("pairs", "correlation")}, indent=1))
    for p, v in per.items():
        print(f"{p}: rms {v['rms_monthly_pips_at_avg_price']:.0f}p cost/rms {v['cost_over_rms']:.3f} "
              f"swap {v['swap_pips_month_conservative']:.1f}p stop {v['sleeveC_stop_pips_for_50usd']:.0f}p "
              f"P(stop) {v['P_stop_hit_within_month']:.0%}")


if __name__ == "__main__":
    main()
