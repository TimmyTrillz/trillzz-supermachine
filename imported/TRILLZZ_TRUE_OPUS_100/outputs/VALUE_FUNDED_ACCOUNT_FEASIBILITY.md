# Currency value: funded-account feasibility (research only)

Date: 2026-11-20. Model: claude-opus-5-5.

**Run:** `python -I src/b8_value_account.py` → `outputs/b8/value_account.json`. This is volatility arithmetic only: no
signal and no returns.

**Constraints (unchanged):**
- $12.50 cost-inclusive stop risk per trade; $25 aggregate; $50 daily; $150 overall;
- P0 $1,000 notional (baseline); P1 $5,000 (research simulation only).

**Assumptions:**
- 0.01 lot = 1,000 units; the minimum lot is **assumed**, because the broker specification is unconfirmed.
- Swaps are **UNKNOWN**. Scenario S3 is used: 0.5 pip per night, 7 charges a week including triple Wednesday, about
  $18.25 per 0.01 lot per year.

## 1. A per-trade stop cannot survive a value hold
| Holding horizon | Stop room left inside $12.50 after costs and S3 swaps | Probability the stop is hit before the horizon (driftless) |
|---|---|---|
| 3 months | about 76 pips | **87-90%** |
| 6 months | about 31 pips | **96-97%** |
| 12 months | **negative (−60 pips)**: swaps alone exceed the $12.50 budget | **certain** |
| 24 / 36 months | −240 / −425 pips | certain |

- **The hold doesn't fit the stop:** annual volatility is 900-1,200 pips per pair, and a $12.50 stop is about 120 pips.
  A months-to-years position cannot be held under a $12.50 cost-inclusive stop. Either the stop is hit almost surely
  (and the "value" trade becomes a random short-term trade), or the stop is removed, which would breach policy.
- **Swaps alone break the budget:** under S3, cumulative swap charges on a single 0.01-lot leg exceed the whole
  $12.50 per-trade risk budget after about 8 months.

## 2. Account-level limits
| Book | Annual sd (USD) | P(reach −$150) within 3 / 12 / 36 months | P(at least one day below −$50) in 1 year |
|---|---|---|---|
| P0: one leg (AUD or NZD only; EUR ≈ $1,082 and GBP ≈ $1,261 notional exceed $1,000) | about $90-93 | 0% / 10-11% / 34-35% | small |
| P1: 4 legs, same direction vs USD | $355 | **40% / 67% / 81%** | **about 96%** |
| P1: 2 long / 2 short cross-section (MSSS-style) | $122 | 1% / 22% / 48% | about 0% |

Gaps add to this. Single-day moves of several percent (e.g. GBP in June 2016) cost about $80-100 on one 0.01-lot leg
overnight, beyond both the $12.50 and $50 limits. **Stops do not guarantee limits during gaps.**

## 3. Liquidation before convergence and the $400 Phase-1 target
- **Liquidation:** with half-lives of 3-5 years, convergence takes years. The probabilities above show that a P1
  cross-section book has about a 48% chance of hitting the $150 overall stop within 3 years, before value has converged.
- **The $400 target, under the optimistic power model** (Model A implies a Sharpe of about 0.33 on the cross-sectional
  book):
  - expected gain is about **$40 a year before swaps**, i.e. about **10 years** to $400;
  - **after S3 swaps on four legs it is negative** (about −$33 a year).
- **The literature result does not transfer:** MSSS's financing-inclusive premium can't be carried over to a CFD
  account with unknown swaps.

## Conclusion
**Independently of the power result, a months-to-years value hold is ECONOMICALLY INCOMPATIBLE** with the $12.50
per-trade stop policy, the swap uncertainty and the Phase-1 timeline.
