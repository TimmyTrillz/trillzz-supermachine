"""Prop-challenge pass-odds calculator (stdlib only; run with `python -I`).

Simulates a 2-phase challenge on CLOSED trades: phase 1 target, then phase 2 target on a fresh account, with a daily
loss limit (from day-start balance) and a static max loss (from the initial balance), within a time limit.

Trade models (pick one):
  --winrate P --rr R           fixed stop/target: win +R*risk, loss -1*risk
  --sharpe S                   annual Sharpe of the strategy; per-trade return ~ Normal(mu, risk) with
                               mu = S / sqrt(trades per year) * risk
Common: --risk 1.0 (% of account per trade), --tpm 20 (trades per month), --months 6
Rules (defaults = FundedNext 2-step as read by OPUS 1 on 2026-11-27; check before relying on them):
  --t1 8 --t2 4 --daily 4 --maxloss 8
--solve winrate|sharpe   find the smallest win rate (given --rr) or Sharpe giving P(pass both) >= --target (0.5)
--table                  print the owner table: Sharpe needed vs trades/month and months
Assumptions (stated in every output): closed-trade equity only (no floating), 21 trading days/month, trades spread
evenly over days, no costs beyond what the inputs already include, trades independent.
"""
import argparse
import math
import random


def simulate(a, winrate=None, sharpe=None, sims=None, seed=7):
    rng = random.Random(seed)
    sims = sims or a.sims
    tpd = a.tpm / 21.0
    days = int(a.months * 21)
    r = a.risk / 100.0
    if sharpe is not None:
        mu = sharpe / math.sqrt(a.tpm * 12) * r
    p1 = p_both = fail = 0
    months_to_pass = []
    for _ in range(sims):
        phase, bal, start, d, carry = 1, 1.0, 1.0, 0, 0.0
        done = False
        while d < days and not done:
            day_start = bal
            carry += tpd
            n = int(carry)
            carry -= n
            for _ in range(n):
                if sharpe is not None:
                    x = rng.gauss(mu, r)
                else:
                    x = a.rr * r if rng.random() < winrate else -r
                bal += x * start          # risk is % of the phase's initial balance
                if bal <= start * (1 - a.maxloss / 100) or bal <= day_start - start * a.daily / 100:
                    fail += 1
                    done = True
                    break
                tgt = a.t1 if phase == 1 else a.t2
                if bal >= start * (1 + tgt / 100):
                    if phase == 1:
                        p1 += 1
                        phase, bal, start = 2, 1.0, 1.0
                        day_start = bal
                    else:
                        p_both += 1
                        months_to_pass.append((d + 1) / 21)
                        done = True
                    break                 # stop trading for the day after hitting a target
            d += 1
    months_to_pass.sort()
    med = months_to_pass[len(months_to_pass) // 2] if months_to_pass else None
    return {"p_phase1": p1 / sims, "p_both": p_both / sims, "p_fail": fail / sims,
            "p_timeout": 1 - p_both / sims - fail / sims, "median_months_if_pass": med}


def solve(a, kind):
    lo, hi = (0.05, 0.95) if kind == "winrate" else (0.0, 8.0)
    for _ in range(18):
        mid = (lo + hi) / 2
        res = simulate(a, winrate=mid if kind == "winrate" else None, sharpe=mid if kind == "sharpe" else None, sims=3000)
        if res["p_both"] >= a.target:
            hi = mid
        else:
            lo = mid
    return hi


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--winrate", type=float)
    ap.add_argument("--rr", type=float, default=2.0)
    ap.add_argument("--sharpe", type=float)
    ap.add_argument("--risk", type=float, default=1.0)
    ap.add_argument("--tpm", type=float, default=20)
    ap.add_argument("--months", type=float, default=6)
    ap.add_argument("--t1", type=float, default=8)
    ap.add_argument("--t2", type=float, default=4)
    ap.add_argument("--daily", type=float, default=4)
    ap.add_argument("--maxloss", type=float, default=8)
    ap.add_argument("--sims", type=int, default=10000)
    ap.add_argument("--target", type=float, default=0.5)
    ap.add_argument("--solve", choices=["winrate", "sharpe"])
    ap.add_argument("--table", action="store_true")
    a = ap.parse_args()
    print(f"rules: phase1 +{a.t1}%, phase2 +{a.t2}%, daily {a.daily}%, max loss {a.maxloss}% static; "
          f"closed-trade equity, 21 days/month, independent trades")
    if a.table:
        print(f"Smallest annual Sharpe giving >= {a.target:.0%} chance to pass BOTH phases (risk {a.risk}%/trade):")
        print("trades/month | within 3 months | within 6 months | within 12 months")
        for tpm in (5, 10, 20, 40, 80):
            row = []
            for m in (3, 6, 12):
                a.tpm, a.months = tpm, m
                row.append(f"{solve(a, 'sharpe'):.2f}")
            print(f"{tpm:>12} | {row[0]:>15} | {row[1]:>15} | {row[2]:>16}")
        return
    if a.solve:
        v = solve(a, a.solve)
        print(f"smallest {a.solve} for P(pass both) >= {a.target:.0%}: {v:.3f}"
              + (f" at reward:risk {a.rr}" if a.solve == "winrate" else "")
              + f", risk {a.risk}%/trade, {a.tpm} trades/month, {a.months} months")
        return
    if a.winrate is None and a.sharpe is None:
        ap.error("give --winrate (with --rr) or --sharpe, or use --solve / --table")
    res = simulate(a, winrate=a.winrate, sharpe=a.sharpe)
    for k, v in res.items():
        print(f"{k}: {v:.3f}" if isinstance(v, float) else f"{k}: {v}")


if __name__ == "__main__":
    main()
