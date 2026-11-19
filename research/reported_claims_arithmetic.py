"""Arithmetic consistency checks on REPORTED numbers in PROJECT_STATE.md.

THIS IS NOT A BACKTEST RERUN. No market data is read. Every input below is
copied from PROJECT_STATE.md (frozen 2026-11-19) and every output is a pure
derivation; any conclusion inherits the unverified status of its inputs.
Assumption flagged per block. Deterministic, standard library only.
"""
import math

def wilson(k, n, z=1.959964):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h

def expected_max_std_normal(n, steps=20000, lo=-10.0, hi=10.0):
    """E[max of n iid N(0,1)] by numerical integration of x * n*phi(x)*Phi(x)^(n-1)."""
    dx = (hi - lo) / steps
    s = 0.0
    for i in range(steps + 1):
        x = lo + i * dx
        phi = math.exp(-x * x / 2) / math.sqrt(2 * math.pi)
        Phi = 0.5 * (1 + math.erf(x / math.sqrt(2)))
        w = 0.5 if i in (0, steps) else 1.0
        s += w * x * n * phi * Phi ** (n - 1)
    return s * dx

def run():
    out = []
    p = out.append
    p("== R21 (reported: 102 trades, +$175.40 base, +$134.60 doubled costs) ==")
    n, base, dbl = 102, 175.40, 134.60
    cost = base - dbl                     # ASSUMPTION: 'doubled' = every cost item x2, linear
    gross = base + cost
    p(f"implied total base cost        = ${cost:.2f}  (${cost/n:.3f}/trade)")
    p(f"implied gross pre-cost P&L     = ${gross:.2f}; cost share of gross = {cost/gross:.1%}")
    p(f"mean net per trade (base)      = ${base/n:.3f}")
    p(f"cost multiple that zeroes P&L  = {gross/cost:.2f}x base costs")
    sd_t2 = (base / n) * math.sqrt(n) / 2
    p("ILLUSTRATIVE ONLY: the per-trade P&L distribution is NOT available, so no t-statistic")
    p("for R21 can be computed. The rows below are hypothetical what-ifs, not inference.")
    p(f"  per-trade SD at which a naive iid t would equal 2 = ${sd_t2:.2f}")
    for sd in (5, 8, 10, 12.5, 15):
        p(f"  IF per-trade SD were ${sd:>5}: naive iid t would be {(base/n)*math.sqrt(n)/sd:.2f}")
    p("== Multiple-testing illustration (NOT a finding) ==")
    p("Assumes k INDEPENDENT, equally powered trials with zero edge. The project's real trial")
    p("count, their correlation and protocol are UNKNOWN; R-numbering does not establish k.")
    for k in (10, 26):
        p(f"  E[max of {k:>2} independent N(0,1)] = {expected_max_std_normal(k):.2f}")
    p("== R23 (reported: +$33.90 base, +$8.50 doubled) ==")
    c23 = 33.90 - 8.50
    p(f"implied cost ${c23:.2f}; gross ${33.90+c23:.2f}; cost share {c23/(33.90+c23):.1%}; breakeven at {(33.90+c23)/c23:.2f}x costs")
    p("== AUDUSD H1 D05 (reported: 630 trades, PF 0.83, -$150.07) ==")
    p(f"mean per trade = ${-150.07/630:.4f}")
    gl = 150.07 / (1 - 0.83)              # PF = GW/GL, GW-GL = -150.07
    p(f"implied gross losses = ${gl:.2f}, gross wins = ${0.83*gl:.2f}")
    p("== GOLD02 (reported: 35 trades, 60% wins, PF 2.63, provider economics) ==")
    k = round(0.60 * 35)
    lo, hi = wilson(k, 35)
    p(f"wins = {k}/35; Wilson 95% CI on win rate = [{lo:.3f}, {hi:.3f}]")
    p(f"implied avg win / avg loss = {2.63*(1-k/35)/(k/35):.3f}")
    p("NOTE: a win-rate interval says nothing about expectancy by itself (payoff ratio matters);")
    p("  this neither confirms nor refutes positive expectancy. GOLD02 is rejected on G0/G5, not on this CI.")
    p("XAUUSD min-lot notional: 0.01 lot x 100 oz contract (ASSUMED, verify) = 1 oz -> notional = gold price;")
    p("  gold has traded above $1,000/oz continuously since ~2010 (general market history) -> 0 trades can pass a $1,000 cap. Consistent with reported 0/35.")
    p("== FX min-lot feasibility under internal $1,000 gross-notional cap ==")
    p("ASSUMED contract 100,000 units, min lot 0.01 -> 1,000 units of BASE currency (verify per broker symbol).")
    p("Notional_USD = 1,000 x (BASE/USD rate). Feasible only if BASE/USD <= 1.000, and then only ONE position at a time.")
    p("  USD-base (USDJPY, USDCHF, USDCAD): notional exactly $1,000 -> passes at limit (code uses '>' 1000).")
    p("  EUR, GBP base: BASE/USD > 1 historically -> INFEASIBLE at min lot.")
    p("  AUD, NZD base (AUDUSD, NZDUSD, AUDJPY, NZDJPY, AUDCAD, AUDNZD...): feasible while BASE/USD < 1.")
    p("Stop-risk at min lot (xxxUSD, 0.00001 tick, ASSUMED $0.10 per pip per 0.01 lot):")
    p(f"  $12.50 cap allows stop + cost buffer up to {12.50/0.10:.0f} pips -> stop cap rarely binding; notional cap is binding.")
    p("== Challenge arithmetic vs internal caps ($5k Stellar Lite) ==")
    p(f"phase-1 target $400 = {400/1000:.0%} of the maximum $1,000 gross notional; phase 2 $200 = {200/1000:.0%}")
    p(f"IF the true edge equalled R21's reported in-sample mean ${base/n:.3f}/trade (unverified, likely optimistic):")
    p(f"  expected trades to target: phase 1 {400/(base/n):.0f}, phase 2 {200/(base/n):.0f} (expectation only, no variance).")
    p("  Attainability is a function of (edge, per-trade SD, trades per day, horizon); see target_attainability.py.")
    p("== R26 tick-value discrepancy (theoretical $1.00 vs snapshot $0.743389) ==")
    r = 1 / 0.743389
    p(f"1/0.743389 = {r:.5f}. Candidate explanations (each falsifiable from the snapshot's symbol spec):")
    p(f"  (a) quote currency CAD with USD deposit: implies USDCAD ~ {r:.4f}")
    p(f"  (b) JPY-quoted symbol, tick 0.001, USD deposit: implies USDJPY ~ {100*r:.2f}")
    p(f"  (c) deposit currency GBP on an xxxUSD symbol: implies GBPUSD ~ {r:.4f}")
    p("  (d) EUR deposit on xxxUSD: implies EURUSD ~ 1.345 (less plausible for 2025-26, verify)")
    p("  Test: read SYMBOL_CURRENCY_PROFIT, ACCOUNT_CURRENCY, SYMBOL_TRADE_TICK_SIZE/VALUE, SYMBOL_TRADE_CONTRACT_SIZE")
    p("  and the conversion-pair price at the snapshot timestamp. Whichever reproduces 0.743389 to 6 dp is the explanation.")
    return out

if __name__ == "__main__":
    print("\n".join(run()))
