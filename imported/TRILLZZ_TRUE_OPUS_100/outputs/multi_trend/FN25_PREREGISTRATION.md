# S-MT2 (final test): multi-asset weekly trend on a FundedNext-sized $25k account

Date: 2026-11-26. Model: claude-opus-5-5. Sealed in `FN25_SEAL_SHA256.txt` before this test computes anything.
The owner said "Yes, last test" to the following:
- the same trend rules as S-MT1;
- a realistic FundedNext account with its own limits;
- the real overnight fees;
- a finish line.

## Relationship to S-MT1 (disclosed)
- S-MT1 (sealed 569d322b) **did not win**. That verdict stands.
- **What this test changes, and why:**
  - **Account size and limits.** $25,000, because FundedNext allows EAs only below $50k. Sized to FundedNext's
    published limits instead of the $5k Sleeve C.
  - **Overnight fees.** Real demo swap rates (exported 2026-11-26, `multi5_TRILLZZ_spec_export_...1795728802.csv`)
    replace the 6%/yr guess.
- These changes were decided **after** seeing S-MT1. That is a researcher degree of freedom, and it is disclosed
  here. This is the last test on this route, whatever the result. The signal rules are **unchanged**.

## Rules
**Unchanged from S-MT1:**
- the 12-market universe;
- 52-week signal and score;
- Monday 10:00 rebalance, keeping re-selected positions;
- 3-weekly-vol stop and 4R target;
- the affordability filter;
- worst-extreme equity marks;
- stop before target in the same bar.

**Account policy FN25_RESEARCH** (research and demo only; not adopted for trading):

| Limit | Value | FundedNext rule it sits inside |
|---|---|---|
| Starting balance | $25,000 | |
| Risk per trade | **0.75% = $187.50** | |
| Positions | max **4** | |
| Total planned risk | **$750** | = FN funded 3% rule |
| Internal daily stop | **3% = $750** | FN 4% |
| Internal overall stop, permanent | **7% = $1,750** | FN 8% |
| Notional cap | $100,000 | leverage 1:100 |
| Lots | at least the minimum lot, on the volume grid | |
| Target | >= 3R (4R used) | |

**Costs:**
- **Spreads:** the larger of the S-MT1 assumption and the demo snapshot (captured during a US holiday session):
  XAUUSD 2.92, XAGUSD 0.035, US500 0.8, US30 3.0, DE40 2.0. FX uses the E table as before.
- **Slippage:** 0.25 x spread per side.
- **Commission:** $7 per lot per side for FX and metals; $0 for indices.
- **The FundedNext EA usage fee is not modelled** (its amount is unknown).
- **Overnight carry, from real demo swaps (debits charged; credits counted as 0):**
  - **FX:** demo points, with Wednesday x3.
  - **XAUUSD:** long -12.6, short -4.6 points per lot per night (point 0.01, contract 100), Wednesday x3.
  - **XAGUSD:** long -2.3 points, short +0.2 (counted as 0) (point 0.001, contract 5000), Wednesday x3.
  - **US500:** long -0.31, short -0.26 USD per lot per night, Friday x3.
  - **US30:** long -2.21, short -1.99 USD per lot per night, Friday x3.
  - **DE40:** long -0.70, short -1.12 EUR per lot per night, Friday x3, converted at EURUSD.
  - These are today's rates applied to 2011-2024. When rates were near zero (2011-2021) real swaps were probably
    smaller for longs and different for shorts. This limitation is disclosed.

## Gate number
S_req is computed as in S-MT1, with breadth 4 / (1 + 3 x rho_bar). It is reported. The gate FAIL of S-MT1 already
stands for this mechanism.

## "Winning" (decided now; all four must hold)
- **W1:** the internal 7% overall stop is never hit, so the FundedNext 8% maximum loss is never approached.
- **W2:** net profit after all modelled costs > $0.
- **W3:** at least 9 of the 14 calendar years net positive.
- **W4:** average net profit >= **4% a year** ($1,000/yr). This is the smallest pace at which a Phase-1 +8% target is
  reachable in about 2 years.

**Also reported (descriptive, not a win rule):** for every start month from 2011-01 to 2023-12, whether the
closed-trade equity reaches +8% ($2,000) before -8%, and how long it takes. This roughly estimates the chance of
passing Phase 1 with this bot.

## Finish line (agreed with the owner before the run)
- **If W1-W4 all hold**, the strategy goes to a sealed 6-month MT5 demo forward test (`trillzz-forward-test`). Still
  no purchase.
- **If any fails**, the strategy search on free data stops. The project keeps its tools, data and safety system.
- The test runs once. No rule is changed after the result is seen.
