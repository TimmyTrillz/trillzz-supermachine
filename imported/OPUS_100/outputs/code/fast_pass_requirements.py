"""Analytic/Monte-Carlo: what per-trade edge and trade frequency would give >=50% chance of passing BOTH FundedNext Stellar Lite
phases (+8% then +4%; -4% daily; -8% total) within 2 months (42 trading days), with daily-limit breach risk < 10%.
Each trade risks r% of the INITIAL balance and wins RR*r or loses r (gross of costs). Trades are spread evenly over trading days.
Percent rules make the result identical for $5k and $25k."""
import random, json, os, sys
sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def sim(p, rr, risk, tpm, n=4000, seed=1):
    rng = random.Random(seed); passes = daily_breach = 0; days = 42; per_day = tpm / 21.0
    for _ in range(n):
        phase, eq, ok, breached = 1, 0.0, None, False
        carry = 0.0
        for d in range(days):
            carry += per_day; k = int(carry); carry -= k; day = 0.0
            for _t in range(k):
                x = rr * risk if rng.random() < p else -risk
                eq += x; day += x
                if day <= -4.0: breached = True; ok = False; break
                if eq <= -8.0: ok = False; break
                if phase == 1 and eq >= 8.0: phase, eq, day = 2, 0.0, 0.0
                elif phase == 2 and eq >= 4.0: ok = True; break
            if ok is not None: break
        passes += ok is True; daily_breach += breached
    return passes / n, daily_breach / n
OUT = {}
for rr in (1.0, 2.0):
    for tpm in (5, 10, 20, 40, 80):
        best = None
        for p100 in range(30, 81):
            p = p100 / 100
            for risk in (0.25, 0.5, 0.75, 1.0, 1.5, 2.0):
                ps, br = sim(p, rr, risk, tpm, n=1500)
                if ps >= 0.5 and br < 0.10:
                    best = dict(win_rate=p, risk_per_trade_pct=risk, pass_share=round(ps, 3), daily_breach=round(br, 3), edge_R=round(p * rr - (1 - p), 3)); break
            if best: break
        OUT[f"RR1:{rr:g}|{tpm}/month"] = best
        print(f"RR 1:{rr:g}  {tpm:>3} trades/month ->", best)
json.dump(OUT, open(os.path.join(ROOT, "outputs", "fast_pass_requirements.json"), "w"), indent=1)
