# V6 portfolio guard audit and engine v7

Date: 2026-11-20. Model: claude-opus-5-5. Engines v1-v6, frozen strategies, signals, results and snapshots are
unchanged. The v6 checkpoint (`CHECKPOINT_V6_SHA256.txt`) verified before this work began.

## 1. Findings on the v6 guard
| # | Finding | Evidence |
|---|---|---|
| F1 | **Hidden strategy mutation.** v6's AccountGuard admits same-timestamp signals one at a time in (time, symbol) order. The mandatory four-leg S011 basket ($3,490-3,720 notional) became an **AUDUSD-only** position on all 16 dates (+$24.05). | Reproduced; `test_v6_four_leg_basket_rejected_whole_under_1000_cap` is a strict xfail (fails on v6, as expected) |
| F2 | **Order invariance holds, but only because the alphabetical sort is itself the allocation rule.** Shuffling the input gives identical v6 output. **Relabelling** the symbols (swapping which price series is called AUDUSD and which NZDUSD) changes the admitted economic position from the 0.65-priced pair to the 0.60-priced pair. | `test_v6_allocation_invariant_to_symbol_labels` is a strict xfail (fails on v6) |
| F3 | **Cash risk under-measured.** v6 measured stop distance only. Spread, slippage, commission and gap risk were ignored, so a 118-pip stop counted as $11.80 although its realistic cash risk is $12.51. | `test_cash_risk_includes_costs_and_gap_allowance` |
| F4 | **Frozen S008 file contains incomplete baskets** (new historical finding, not a v6 bug). 42 of 82 weekly long/short pairs have one leg, because v1's per-symbol overlap filter (batch 1) dropped the leg whose symbol was still occupied by last week's position. Every published S008 result since batch 1 mixes two-leg spreads with single-leg directional bets. | `outputs/v7/V7A_INCOMPLETE_BASKET_AMENDMENT.csv` |
| F5 | **The gap allowance is an assumption that real gaps can exceed.** Six stop-gap fills occurred across all frozen strategies; the largest overshoot was **22.7 pips** (S001 EURUSD). The pre-registered 5-pip allowance would not have covered it. | `outputs/v7/v7_numbers.json` |

## 2. Engine v7 (`src/fxlab/engine_v7.py`)
A portfolio layer over unchanged v6 trade paths (P1-P7 in the module docstring):
- **All-or-none baskets** and **independent** intents, classified from strategy spec text.
- **Allocation:** REJECT_ALL_ON_CONFLICT, so no arbitrary winner is ever chosen.
- **Broker lot rules:** 0.01 minimum, 0.01 step, 100 maximum.
- **Cash risk:** includes costs and the gap allowance.
- **Equity:** bar-by-bar, including unrealised P&L, with start-of-day daily loss and peak-to-trough max drawdown.
- **Currency exposure:** reported.
- **Order outcomes:** unfilled, rejected, open and unresolved orders are each handled as described in the module.

The policy was pre-registered and hashed **before** the rerun (`outputs/v7/V7_PORTFOLIO_POLICY.md`, 12:12:48Z). No
limit changed: $12.50 and $1,000 are as before. Only risk *measurement* became more complete (F3).

**Amendment A1 (disclosed after the run).** ALL_OR_NONE baskets with fewer legs than the spec requires are rejected
(F4). Both the pre-amendment v7 results and the A1 results are published.

## 3. Rerun of all 12 frozen strategies (`outputs/V6_GUARDED_RESULTS.csv`; per-intent outcomes in `outputs/v7/V7_OUTCOMES_*.csv`)

| ID | Policy | **Original** (v6 realised, unconstrained) | v6-guard artifact | **v7 risk-compliant realised** | Closed (open) | **Blocked** orders | Allocation conflicts | Max DD / max daily loss $ | Trades/yr | Order-invariant |
|---|---|---|---|---|---|---|---|---|---|---|
| S001 | IND | -282.14 (359; 4 open +16.32) | -91.29 | **-30.94** | 42 (1 open +5.04) | 320 | 13 | 84.58 / 10.90 | 21 | yes |
| S002 | IND | -177.06 | -55.18 | **-13.94** | 34 | 564 | 490 | 13.94 / 2.70 | 17 | yes |
| S003 | BASKET | -263.37 | -77.27 | **0.00** | 0 | 2,072 (whole baskets > $1,000) | 0 | - | 0 | yes |
| S005 | IND | -124.46 | -53.76 | **-21.22** | 152 | 761 | 279 | 41.26 / 4.36 | 76 | yes |
| S006 | IND | -532.02 | -225.50 | **-158.89** | 654 | 1,850 | 1,010 | 165.36 / 6.58 | 327 | yes |
| S007 | BASKET | -62.10 | -46.02 | **0.00** | 0 | 192 (AUD+NZD $1,250 > $1,000) | 0 | - | 0 | yes |
| S008 | BASKET | +53.08 (121; 1 open +6.99) | +27.10 | **+9.36, single-leg remnant ARTIFACT; A1: 0.00** | 3, A1: 0 | 119; A1: 122 | 0 | 12.34 / 5.63 | 1.5 | yes |
| S009 | IND | -601.10 | -245.27 | **-5.54** | 2 | 2,072 | 2,072 | 6.01 / 3.44 | 1 | yes |
| S010 | IND | -93.50 | -39.76 | **-32.24** | 139 | 284 | 58 | 33.67 / 2.20 | 70 | yes |
| **S011** | BASKET | **+122.60** | **+24.05 (AUDUSD-only artifact)** | **0.00: basket rejected on all 16 dates** | 0 | 64 (56 notional, 8 cash risk) | 0 | - | 0 | yes |
| S012 | IND | +2.22 | -16.11 | **-9.23** | 6 | 129 | 123 | 9.68 / 3.10 | 3 | yes |
| S013 | IND | -19.62 | -6.37 | **0.00** | 0 | 92 (all four legs simultaneous) | 92 | - | 0 | yes |

- **Realised vs unrealised:** only S001 has a risk-compliant position open at the data end (+$5.04 unrealised,
  not counted). No unresolved event-quote cases.
- **Allocation artifacts:** the "allocation conflicts" column counts orders rejected only because simultaneous
  independent signals together exceeded $1,000. The PRIORITY_LOWEST_RISK diagnostic shows how much a different
  (also order-invariant) rule would change results (`DIAG_priority_rule_realised_usd`): e.g. S002 -$56.92, S009
  -$251.85 vs -$5.54. The default rule rejects instead of choosing, so no result depends on an arbitrary pick.
- **S011:** the original four-leg strategy is **rejected** under the $1,000 rule. Nothing is converted. The v6 +$24.05
  AUDUSD-only figure is kept in the table only as a **risk-filter diagnostic of the defective v6 guard, not a validated
  or deployable S011**.
- **No risk-compliant strategy has positive realised P&L except S008's remnant artifact (+$9.36, 3 trades),**
  which amendment A1 removes.

## 4. Test evidence
See V6_PORTFOLIO_TEST_RESULTS.md and `outputs/V6_ACCOUNT_EQUITY_TESTS.csv`: 59 passed, plus 2 strict xfails that
preserve the v6 failures.
