# Gate M01-TSMOM result: FAIL (power), 2026-11-26

The preregistration (sha 72554366) was sealed before any number was computed. The script is
`src/m01_tsmom_gate.py` and the numbers are in `m01_tsmom_gate.json`. No signal was combined with a future return,
and no strategy was frozen.

## Results
| Check | Needed | Got | Result |
|---|---|---|---|
| P1 power: required per-trade Sharpe | <= 0.15 | 0.227 | **FAIL** |
| P2 plausibility: within the literature effect | <= 0.115 | 0.227 | **FAIL** |
| P3 Sleeve C: median chance of the stop hit within a month | <= 25% | 5% (2-13% by pair) | PASS |

## Why it failed
- **Not cost.** Costs, including a month of swap, are only 3.7% of a monthly move. That is the first time costs have
  been small in this project.
- **Not the stop.** Sleeve C works: the $50 stop (about 470-610 pips) is hit by noise only 2-13% of the time.
- **Too few independent bets.** The cause is sample size:
  - 168 months x about 2.36 independent pairs is about 397 independent trades. The 7 USD pairs move together, so
    breadth is about 2.4, not 7.
  - Proving a realistic edge (annual Sharpe 0.4 per pair) at the project's multiple-testing bar (K = 3.78, 30 tests)
    needs about **83 years** of monthly data at this breadth.
  - Even the looser 0.15 ceiling needs about 39 years.
  - Sleeve C's 3-position cap means a wider universe cannot fix this: breadth is capped at 3.

## Meaning
On free data at a monthly horizon, a backtest can never prove this mechanism to the project's standard. This is a
property of slow strategies generally, not of momentum alone. Every other open slow mechanism (M19 carry, M38 value,
M30 COT) faces the same arithmetic.

M01 is closed at the monthly horizon on this data. The decision does not change if all 69 cross-project tests are
counted (S_req 0.239).

## Options for the owner (not decided)
1. **Change the evidence standard for slow ideas.** Accept decades of published out-of-sample evidence in place of
   our own in-sample proof. Then go straight to a demo forward test judged on mechanics and costs. This is weaker
   evidence, and 6 months of monthly trades (about 15-18) proves nothing about profit.
2. **Stop gating slow ideas on free data.** Accept that the project's standard cannot be met at 0.01 lot and 3
   positions.
