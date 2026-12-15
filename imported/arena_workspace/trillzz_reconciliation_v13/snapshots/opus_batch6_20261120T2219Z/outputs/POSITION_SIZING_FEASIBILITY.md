# Position-sizing feasibility under P0 / P1 / P2

Date: 2026-11-20. Model: claude-opus-5-5.

**Inputs:** prices and the cost model only; no strategy returns.

**Scripts:**
- `src/risk_policy_scenarios.py` writes `RISK_POLICY_SCENARIOS.csv` and `outputs/v8/BINDING_CONSTRAINT_TABLE.csv`.
- `src/position_sizing_feasibility.py` writes `outputs/v8/SIZING_TABLE.csv`.

## Four separate questions
These are different questions and must not be mixed:

| Question | What decides it | Where answered |
|---|---|---|
| **Strategy edge**: does the rule have positive expected return after costs? | The signals and market behaviour. A ceiling or lot size cannot create edge | Earlier batches; RISK_COMPLIANT_REPLAY.csv (unit t-stats) |
| **Risk policy**: how much may be lost per trade, per day, overall, and on a gap? | Owner limits: $12.50 / $25 / $50 / $150, and the notional ceiling | RISK_POLICY_SCENARIOS.csv |
| **Position sizing**: how many lots per trade? | The per-trade stop-risk budget ÷ (stop + costs), capped by the ceiling and the $25 aggregate cap | BINDING_CONSTRAINT_TABLE.csv |
| **Execution feasibility**: can the order be placed at all? | Broker minimum (0.01 lot = 1,000 units) × price versus the ceiling; mandatory baskets need every leg | RISK_POLICY_SCENARIOS.csv column C1 |

## 1. Notional, margin and stop-risk are three different quantities
For 0.01 lot of GBPUSD at 1.27:
- **Notional** = 1,000 × 1.27 = **$1,270**. This is what the internal ceiling counts.
- **Initial margin** = $1,270 ÷ 100 = **$12.70** at the provisional 1:100, or $42.33 at 1:30. This is what the broker
  counts.
- **Stop-risk** (stop 40 pips) = $0.10 × (40 + 1.4 spread + 0.1 + 0.3 slippage + 5 gap allowance) + $0.07 = **$4.75**.
  This is what the $12.50 and $25 limits count.

Margin is never the binding constraint. At full use, P2 needs $100 (2% of equity) at 1:100, or $333 (6.7%) at 1:30.

## 2. Which limit binds (BINDING_CONSTRAINT_TABLE.csv, BASE costs)
| Stop distance | P0 ($1,000) | P1 ($5,000) | P2 ($10,000) |
|---|---|---|---|
| 10-50 pips | AUD/NZD: **ceiling binds at 0.01**; EUR/GBP: **blocked** | Mostly the **$12.50 risk budget** (0.02-0.07 lot). EUR/GBP at 10-20 pips are ceiling-bound at 0.03-0.04 | Risk budget (0.02-0.07 lot) |
| 80-113 pips | 0.01 lot (risk budget); EUR/GBP blocked | 0.01 lot (risk budget) | 0.01 lot (risk budget) |
| > ~113 pips | Blocked by the $12.50 risk budget even at 0.01 | same | same |

**What the table shows:**
- The ceiling only matters for short-stop trades and for whether EURUSD and GBPUSD can be traded at all.
- For daily and longer holds, the **$12.50 per-trade budget** sets the size (0.01 lot), whatever the ceiling.
- In the replay, **P1 and P2 gave identical results for every strategy at 0.01 lot**. The $25 aggregate stop-risk cap
  limits concurrency to about 2-5 positions before notional reaches $5,000. The highest concurrent notional observed
  was $3,787.

## 3. Hypothetical-strategy arithmetic (SIZING_TABLE.csv)
**Setup:**
- A hypothetical strategy with a stop of 1.5 standard deviations, BASE costs, and sized as above.
- Concurrent positions are treated as independent. That is an optimistic upper bound, because the four USD pairs are
  positively correlated.
- "SR needed" is the annual Sharpe ratio required to make $400 in 12 months.
- The probabilities come from a fixed-seed Monte Carlo of Brownian motion. They assume the edge is known and constant,
  which is never true in practice.

| AUDUSD example | P0 | P1 | P2 |
|---|---|---|---|
| 1-hour holds, 500/yr | 0.01 lot; $19/yr vol; SR needed **21.3** | 0.06 lot; $113/yr; SR **3.5** | 0.06 lot × 2; $160/yr; SR **2.5** |
| 1-day holds, 250/yr | 0.01 lot; $63/yr; SR **6.3** | 0.01 lot × 3 concurrent; $109/yr; SR **3.7** | same as P1 |
| 5-day holds | blocked (stop risk > $12.50) | blocked | blocked |
| P(+$400 before −$150 within 12 months), SR 1 | ~0% | ~1% | 1-10% |
| Years to $400 at SR 1 (no compounding) | 6-21 | 3.5-3.7 | 2.5-3.7 |

**Interpretation:**
- Even under P2, a strategy as good as the best real-world FX strategies (SR 0.5-1) would need roughly **2.5-7 years**
  of development-data-level performance to reach $400.
- Within one year it would very probably not reach $400 before the internal −$150 stop or the end of the year.
- Loosening the ceiling roughly halves the time compared with P0. It does not turn an infeasible target into a
  feasible one, because the **per-trade $12.50 (0.25%) budget** is the real limit.
- These numbers describe the risk policy, not any strategy. No frozen strategy has shown positive edge.

## 4. What would change the picture (owner decisions; none taken here)
- **A larger per-trade risk budget** (for example 0.5-1% instead of 0.25%) scales dollar volatility linearly, which is
  how most traders approach an 8% target. It also scales losses. The firm allows up to 4% a day and 8% in total. Our
  internal $50/$150 stops would need to be revisited too.
- **More independent bets** (more pairs or more uncorrelated signals) raise volatility by √N, but only if a real edge
  exists.
- No sizing choice can create edge. With zero edge, a larger size only reaches either barrier faster: with a $400
  target and a $150 stop, roughly 27% of zero-edge paths reach the target first, by luck alone.

**Data used:** 2023-2024 development bid closes only; no holdout data.
