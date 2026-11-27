# Batch 2 final verdict

Model: claude-opus-5-5. Engine v2.0. Preregistration sealed 2026-11-20T09:43:47Z; run started 09:43:55Z.
Gates and specifications: BATCH2_PREREGISTRATION.md. Full numbers: BATCH2_COMPLETE_RESULTS.csv. Charts:
BATCH2_EQUITY_CURVES.html.

**Bottom line:** of 3 testable hypotheses, **one (S011) passed every preregistered gate**, and two were rejected. Three
more are blocked by missing data. S011's pass rests on 16 FOMC days, two of which carry most of the profit. Its
day-level significance (t 2.22) does not clear the multiple-testing threshold (3.20). **No profitability claim is
made.** S011 is frozen for referee holdout only.

## Results (0.01 lot, $5,000 paper balance; 2023 = development, 2024 = validation)
| ID | Trades | 2023 BASE $ | 2024 BASE $ | Win % | PF | Gross exp. (pips) | Net exp. incl. comm (pips) | STRESS 23-24 $ | Max DD $ (daily MTM) | Decision |
|---|---|---|---|---|---|---|---|---|---|---|
| S011 FOMC-day short USD | 64 | **+49.50** | **+77.61** | 71.9 | 4.06 | +21.99 | +19.86 | **+119.30** | 11.16 | **CANDIDATE** |
| S012 US 08:30 shock continuation | 135 | +46.23 | -44.01 | 45.9 | 1.01 | +2.33 | +0.16 | -14.32 | 63.03 | REJECT_VAL |
| S013 Month-end fix reversal | 92 | -2.16 | -17.46 | 42.4 | 0.55 | -0.03 | -2.13 | -31.58 | 19.84 | REJECT_DEV |
| S014 Carry | - | - | - | - | - | - | - | - | - | BLOCKED_DATA |
| S015 Commodity ToT | - | - | - | - | - | - | - | - | - | BLOCKED_DATA |
| S016 Safe-haven USD | - | - | - | - | - | - | - | - | - | BLOCKED_DATA |

Benchmarks: doing nothing earns $0. Passive 0.01-lot buy-and-hold of XXXUSD lost $21-73 per pair in 2024 as the USD
strengthened (DEVELOPMENT_REPORT.md), so a long-XXXUSD strategy was fighting the 2024 trend.

## Exact reasons
- **S011, CANDIDATE.** Passes all gates: 2023 net > 0 (n = 32); 2024 net > 0, PF > 1.05 (n = 32); STRESS > 0; both
  variants positive (hold to 4pm NY +$169.27; paper-faithful 4pm-NY prior-day entry +$106.81); no hypothetical risk
  breach; random-entry percentile 100; trade-level t 4.00.
- **S012, REJECT_VAL.** 2024 BASE net -$44.01, PF 0.58 (gate: net > 0, PF > 1.05). The 2023 gain did not persist.
  The gross edge of +2.33 pips is about the size of costs. This is consistent with the contrary ABDV (2003) evidence
  that prices absorb news fast.
- **S013, REJECT_DEV.** 2023 BASE net -$2.16 (gate: > 0). Gross expectancy is -0.03 pips, so there is no reversal at
  M15/1-hour resolution in 2023-24. The month-end rule is no better than all days (all-days variant: gross -0.37 pips,
  -$505.65 at BASE). The Evans (2018) pattern, if it persists, is too fast or too small for this resolution.

## Gross vs net, base vs stress
| ID | Gross (pips/trade) | BASE net (pips incl. comm) | STRESS net | Cost drag BASE (pips) |
|---|---|---|---|---|
| S011 | +21.99 | +19.86 | +18.64 | 2.13 |
| S012 | +2.33 | +0.16 | -1.06 | 2.17 |
| S013 | -0.03 | -2.13 | -3.43 | 2.10 |

S011 is the only hypothesis whose gross edge (about 10x the cost drag) is not close to transaction costs.

## Funded-account position-size feasibility (hypothetical; reported, not gated)
Lot size that risks 0.5% of $5,000 ($25) at the median stop, with the 0.01-lot drawdown scaled up to it:

| ID | Median stop (pips) | Lot for 0.5% risk | Scaled max DD | Scaled worst day | Within 10% DD / 5% daily? |
|---|---|---|---|---|---|
| S011 | 64 | 0.04 | 0.89% ($44.64) | -$34.48 | Yes / Yes |
| S012 | 32 | 0.08 | 10.08% ($504.24) | -$120.80 | **No (breaches 10%)** / Yes |
| S013 | 33 | 0.08 | 3.17% | -$43.04 | Yes / Yes |

The research results remain at 0.01 lot; no risk constraint was relaxed. S011 holds 4 correlated positions at once
(all short USD). At 0.04 lot each, its combined exposure is 4 x 0.5% = 2% stop-risk on one event. That is the real
risk unit.

## S011: why it is still not a demonstrated edge
Post-hoc diagnostics (S011_DIAGNOSTICS.md, logged as EXPLORATORY_POST_HOC in the ledger):
- **Effective sample = 16 days.** 11/16 positive; **day-level t = 2.22**, below the Bonferroni threshold of 3.20 for
  the 36 configurations run so far. The trade-level t of 4.00 overstates significance, because four same-day trades
  are one bet on the dollar.
- **Concentration.** 2024-06-12 (+$36.23) coincided with a soft US CPI release at 08:30 ET, inside the holding window.
  2024-11-07 (+$35.27) was the day after the US election. Without the best 1, 2 and 3 events the total is $90.88,
  $55.61 and $30.32: still positive, but thin.
- **For the hypothesis:** the identical rule on 294 non-FOMC Tue-Thu days lost $531 (day t = -2.10), and on the same
  weekday one week before each FOMC it lost $62. The actual total ranks at the 99.8th percentile of 5,000 random
  16-day draws from non-FOMC days (one-sided p of about 0.002, before any multiple-testing adjustment).
- **Consistency with the literature:** direction, all four pairs and pre-announcement timing match Mueller et al.
  (2017). The magnitude (about 22 pips per pair) is larger than the paper's 10-22 bp, which is consistent with a
  small, event-driven sample.
- **Unmodelled:** swap is irrelevant for the primary (same-day exit), but variant 2 crosses one rollover.

## What the referee should do with S011 (see TOP_FIVE_FROZEN.json)
Re-run the frozen rule on unseen FOMC days with common execution assumptions. The holdout FOMC dates come from the
official Fed calendar; this workspace contains no 2025+ dates or prices. A credible forward test needs at least 16 more
events, about 2 years.
