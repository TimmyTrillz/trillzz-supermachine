# Updated final status (after the v8 risk-policy recalibration audit)

Date: 2026-11-20. Model: claude-opus-5-5 (system-stated; the user's `/status` row in MODEL_ID.md is still blank).

The previous version is archived in `outputs/archive_pre_v8/UPDATED_FINAL_STATUS_after_v7.md`; earlier ones are in
`archive_pre_v7/`, `archive_pre_batch3/` and `FINAL_STATUS.md`.

## Counts
| Item | Count |
|---|---|
| Mechanism IDs registered | 17 (S001-S017) |
| Implemented strategies (frozen) | 12, plus the S008R post-defect reconstruction (not a new strategy) |
| Engines | v1-v8, all preserved. v8 = risk-policy layer; v7 unchanged (sha256 `14a95f3a…`) |
| Tests | 80 passed, 5 strict xfails (2 v6 defects, 3 newly found v7 limitations) |

## Decisions
| Status | IDs |
|---|---|
| Eligible for independent holdout | **none** |
| RESEARCH ONLY | S011. Its four-leg basket is rejected under P0 and is mostly blocked by the $25 aggregate stop-risk cap under P1/P2 (2 of 16 dates execute, net −$2.16) |
| REJECTED | S001-S003, S005-S010, S012, S013, S017. **S008 is now rejected on corrected evidence**: its original results are INVALID_FOR_REGISTERED_STRATEGY |
| BLOCKED_DATA | S004, S014, S015, S016 |

## Findings this round
1. **The $1,000 ceiling is an internal rule.**
   - FundedNext publishes no fixed lot cap.
   - Its mandatory limits are 4% daily ($200) and 8% overall ($400) on floating equity, plus 3% simultaneous risk in the
     funded stage.
   - Stellar Lite leverage (the owner's 1:100) could not be confirmed: the official table is an image. The minimum lot
     and forex commission are also unconfirmed.

   See RISK_POLICY_FACT_CHECK.md.
2. **Engine v7 verified and preserved.**
   - All-or-none baskets, order invariance, cost-inclusive risk, unrealised data-end positions and portfolio-level
     sharing all hold.
   - Three new limitations were found and fixed in v8: admission used the fill bar's spread (look-ahead); P&L was booked
     at 0.01 lot regardless of size; floating equity was marked at closes only.
   - See ENGINE_V7_ADVERSARIAL_TESTS.md.
3. **S008 root cause.**
   - v1's per-symbol overlap filter used `<=` and treated a position exiting at the close of the new decision bar as
     still open. It dropped one leg in 42 of 82 weeks.
   - The frozen file is reproduced byte for byte from the raw signals plus that filter.
   - Corrected two-leg basket: **−$124.59** (unconstrained, BASE) versus the invalid **+$53.08**.
   - See S008_PAIR_INTEGRITY_AUDIT.md.
4. **Replay under P0/P1/P2** (RISK_COMPLIANT_REPLAY.csv):
   - No valid strategy is profitable after costs under any ceiling or sizing.
   - No mandatory basket was ever partially executed.
   - At 0.01 lot, P1 and P2 are identical for every strategy: the $25 aggregate stop-risk cap binds before notional
     reaches about $3,800.
   - Several strategies are positive before costs (S003 +$173.87, S005 +$87.70 under P1) and negative after.
5. **Profit-target arithmetic corrected** (PROFIT_TARGET_MATH_ERRATA.md):
   - "$64/year" is volatility, not profit.
   - "About 6 years" holds only under P0 with full-time exposure at Sharpe 1; under P1/P2 it is about 2.5-3.7 years.
   - The $12.50 (0.25%) per-trade budget, not the ceiling, is the main brake.

## Policy recommendation (risk criteria fixed before any replay; RISK_POLICY_SCENARIOS.csv)
| | P0 $1,000 | P1 $5,000 | P2 $10,000 |
|---|---|---|---|
| C1 everything executable at the minimum lot | **FAIL** (EURUSD, GBPUSD, all baskets) | PASS | PASS |
| C2 worst observed 15-min move on a full book within the $50 daily stop | PASS ($13.50) | **FAIL** ($67.50) | FAIL ($135) |
| C3 5% shock within the firm's $400 maximum loss | PASS ($50) | PASS ($250) | **FAIL** ($500) |
| C4 margin at 1:30 within 20% of equity | PASS | PASS | PASS |

**Recommendation: keep P0.** No ceiling passes all four criteria, so the preregistered rule selects the largest ceiling
that passes C2-C4, which is P0. The P1 trade-off is reported rather than hidden:
- P1 is the only ceiling that makes every registered pair and basket executable while surviving a 5% crash.
- Its C2 breach ($67.50) assumes a worst-case 15-minute move against a fully used book with no stop acting. In practice
  the $25 aggregate stop-risk cap kept concurrent notional at or below $3,787.
- The worst pure open-gap seen, 0.78%, would cost $39 on a full book. This statistic was added after the first
  scenario run, for information only.
- A P1 exception is a legitimate **owner decision**. It must not be made silently.

**P2 is not recommended under any reading:** a 5% shock would breach the firm's mandatory maximum loss.

Whatever the ceiling, keep $12.50 / $25 / $50 / $150, the minimum-volume rules and floating-equity enforcement
(engine v8). None of these limits was changed in production or anywhere else.

## Standing constraints (unchanged)
- Account and risk limits: $5,000 account; P0 $1,000 ceiling (internal); $12.50 per trade; $25 aggregate stop-risk;
  $50 daily and $150 overall internal stops; 0.01-lot minimum (provisional).
- Data and trading: 2023-24 development data only; holdout unopened; no live trading, no spending, no downloads
  without approval.
