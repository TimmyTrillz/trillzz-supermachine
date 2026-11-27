# What a strategy needs to pass FundedNext $5k in ≤ 6 months under ACCOUNT_C v6 (2026-11-27)

- **Status:** pure maths. **No market data and no strategy returns** were used.
- **Code:** `outputs/code/v6_requirements.py` (Monte Carlo, 20,000 runs per cell, seed 20261127). **Data:** `v6_requirements.json`.
- **Setup:**
  - **Risk:** 1R = 0.8% = $40.
  - **Targets:** phase 1 = +10R, phase 2 = +5R.
  - **Fail line:** v6's own 6% stop = −7.5R per phase.
  - **Cost:** 0.1R per trade.
  - **Trade outcomes:** each trade wins the take-profit or loses 1R.
- **Goal:** at least a 50% chance to pass within 6 months, with at most a 10% chance to fail.

## Results (✓ = meets the goal)
| Risk per trade | Take-profit | Trades/month | Edge per trade (net) | Win rate needed | Pass ≤ 6 mo | Fail | |
|---|---|---|---|---|---|---|---|
| 0.8% | **4R (v6 default)** | 20 | +0.20R | 26% | 43% | **57%** | ✗ |
| 0.8% | 4R | 40 | +0.50R | 32% | 71% | 29% | ✗ (no setting meets it) |
| 0.8% | 2R | 20 | +0.20R | 43% | 64% | 32% | ✗ |
| 0.8% | 1R | 8 | +0.30R | 70% | 51% | 0.7% | ✓ |
| 0.8% | 1R | 20 | +0.20R | 65% | 84% | 6% | ✓ |
| 0.4% | 1R | 40 | +0.15R | 62.5% | 71% | 1.3% | ✓ |
| 0.4% | 2R | 40 | +0.20R | 43% | 81% | 9% | ✓ |

## What it says
1. **Needed edge:** a net edge of about **+0.15R to +0.30R on every trade**, and **20–40 trades a month** (240–480 a year).
   - **For comparison:** CVM makes roughly 0.02–0.05R per trade at about 3 trades a month.
2. **The 4R take-profit never meets the goal.** At the same edge, it causes long losing streaks that hit the 6% stop. A 1R–2R exit passes far more often.
   - **Owner decision:** v6 says "4R by default, fixed per strategy", so a strategy may preregister a different exit. Nothing is changed here.
3. **In statistics terms:** the edge must be about **0.2 standard deviations per trade, after costs**. The gate's ceiling for a realistic market edge is **0.15 SD before costs**, so the requirement sits **above what real, documented edges deliver.**
