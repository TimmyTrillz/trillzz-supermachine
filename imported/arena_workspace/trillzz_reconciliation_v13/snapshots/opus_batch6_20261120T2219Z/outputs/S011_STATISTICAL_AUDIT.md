# S011 statistical audit: inference on independent FOMC event days

Date: 2026-11-20. Model: claude-opus-5-5. Numbers: `outputs/s011_audit/audit_numbers.json` (from `src/s011_audit.py`).
The parameters are the frozen S011 primary, unchanged.

## 1. Why event days, not trades
On each FOMC day S011 opens four positions at the same minute, all short USD, and exits at the same minute. They are
one bet on the dollar, not four. The batch-2 trade-level t-stat of 4.00 (64 "observations") overstates the evidence
by about a factor of 2. The unit of inference is the **FOMC day: n = 16** (8 in 2023, 8 in 2024).

## 2. Event-day results (BASE costs, 0.01 lot x 4 pairs, engine v3 = v2 for S011)
| Statistic | Value |
|---|---|
| Event days / positive days | 16 / 11 |
| Mean net per day | **$7.94** (sd $14.34) |
| t (df 15) | **2.22** |
| p, two-sided (Student t) | **0.043** |
| p, one-sided (H1: mean > 0, the direction the literature predicts) | 0.021 |
| Exact sign test, one-sided (11 of 16 positive) | **0.105** |
| Exact Wilcoxon signed-rank, one-sided (W+ = 103) | 0.037 |
| Bootstrap 95% CI of the day mean (10,000 resamples, seed 20261120) | **[$1.45, $14.99]** |
| 2023 alone (8 days) | mean $6.19, t 1.41 |
| 2024 alone (8 days) | mean $9.70, t 1.64 |
| Minimum detectable day mean (two-sided 5%, 80% power, n=16, observed sd) | about $10.74, **larger than the observed $7.94** |

## 3. Multiple testing
- Configurations evaluated at BASE across the project: **36**. Bonferroni two-sided 5% then needs p < 0.00139
  (|t| >= 3.20). The day-level p = 0.043 is **about 30x too large to pass**.
- Mitigating: S011 was not mined from the data. It was specified from a single peer-reviewed paper before the test,
  with the sign, pairs and timing all predicted. A hierarchical view (test literature-motivated hypotheses at
  alpha 0.05) would call p = 0.043 nominally significant. That view is reported but **not adopted**: the project's
  pre-stated discipline is to account for every trial.
- The non-parametric sign test (p = 0.105) does not reject even at 5%. The evidence depends on the magnitude of a
  few large up-days, not on consistency.

## 4. Robustness of the inference (S011_ROBUSTNESS_RESULTS.csv)
| Scenario | Net $ | 2024 $ | Day t |
|---|---|---|---|
| Standard (v3 BASE) | 127.11 | 77.61 | 2.22 |
| Doubled spreads and slippage | 118.84 | 73.74 | 2.06 |
| Pre-registered STRESS | 119.30 | 73.88 | 2.07 |
| Conservative gap treatment | 127.11 | 77.61 | 2.22 |
| Leave-one-out: worst single day removed (2024-06-12) | 90.88 | 41.38 | 1.86 |
| Leave-two-out: worst pair (2024-06-12 + 2024-11-07) | **55.61** | **6.11** | **1.48** |
| Leave-two-out: all 120 pairs | 120/120 net positive | | min t 1.48 |
| Doubled costs and both key days excluded | 47.96 | 2.86 | 1.27 |

Total P&L stays positive under every diagnostic. Statistical significance does not. Without the two largest days,
2024 contributes **$6.11 over 6 days**, so the 2024 "validation" rests almost entirely on 2024-06-12 (US CPI released
at 08:30 ET inside the holding window) and 2024-11-07 (the day after the US election). The CPI release, the election
date and the 2024 cut dates are general knowledge, not verified from a source in this session; the price data shows a
large 08:30 ET move on 2024-06-12. Those days are plausibly driven by events other than FOMC uncertainty, though both are consistent with the
mechanism: the uncertainty premium is earned before the statement, and CPI-day and post-election uncertainty compound
it.

## 5. Placebo evidence (post-hoc, from batch-2 S011_DIAGNOSTICS.md, unchanged)
The same rule on 294 non-FOMC Tue-Thu days lost $531 (day t -2.10). The actual 16-day total ranks at the 99.8th
percentile of 5,000 random 16-day draws from those days. This is the strongest evidence for the hypothesis. It is
post-hoc, it is not multiple-testing adjusted, and part of the contrast reflects the strong 2024 dollar on ordinary
days rather than FOMC-day weakness.

## 6. Reconciliation with Mueller, Tahbaz-Salehi & Vedolin methodology
Read in SRC Discussion Paper 54 (Jan 2016), decoded from the PDF.

| Dimension | Mueller et al. | S011 (frozen) | Consequence |
|---|---|---|---|
| Sample | 1994-2010, 135 scheduled FOMC days | 2023-2024, 16 days | Out-of-sample in time, but far smaller |
| Data | Olsen & Associates interbank indicative bid/ask, 5-minute | Retail broker M15 BID OHLC + assumed spread | Our prices include retail spread; theirs are interbank |
| Return definition | Daily currency **excess** return including the interest differential (forward discount, accrued linearly), sampled at 4pm London / 2:15pm NY / 4pm NY | Spot P&L only, no carry/swap (no rollover crossed) | We omit about one day of interest differential, small over 20 hours |
| Window start | 4pm NY on the day before | Broker 01:00 = **18:00 NY the day before** (2 hours later; skips the 17:00-19:00 NY rollover spread) | Misses the first 2 hours of the paper's window. Tested as variant 2 (+$106.81 vs primary +$127.11) |
| Window end (pre-announcement) | 2:15pm ET or the exact announcement time | Close of the bar ending **14:00:00 ET** (statement time since 2013) | Equivalent: both end at the statement |
| Post-announcement | Measured separately; ~25% of the day's return, not significant | Excluded (primary). Variant 1 holds to 4pm NY: +$169.27 | Consistent with "most earned pre-announcement" |
| Instruments | G10 vs USD: AUD, CAD, CHF, EUR, GBP, JPY, NOK, NZD, SEK; equal-weight portfolios sorted by forward discount, plus DOL | Four pairs: AUD, NZD, EUR, GBP vs USD | Subset. Our four are the paper's strongest (AUD, NZD, GBP; EUR weakest) |
| Weighting | Equal return weights (percentage) | Equal **lots** (1,000 base units), so EUR/GBP carry about 1.7-2x the USD notional of AUD/NZD | Our P&L overweights EUR and GBP relative to the paper |
| Costs | Gross; plus a separate bid-ask-adjusted table (Sharpe up to 0.5) | BASE spreads, slippage, commission; STRESS; doubled | Ours is more conservative |
| Regime | Effect strongest under easing | 2023: hikes then hold; 2024: hold then cuts (Sep, Nov, Dec) | 2024-09-18 (+$8.76), 11-07 (+$35.27) and 12-18 (-$8.17) were cut days: mixed |
| Inference | Many events; t-stats per currency 1.66-2.94 at 4pm NY | 16 events; day-level t 2.22 | Same sign and magnitude order; much weaker power |

**Explicit differences:** (1) entry 2 hours later than the paper; (2) spot only, no interest differential; (3) equal
lots, not equal weights; (4) 4 of 9 currencies; (5) retail bid + assumed spread instead of interbank quotes; (6) no
post-announcement leg in the primary. None of these was chosen after seeing 2023-24 returns: all are in the
batch-2 preregistration.

## 7. Conclusion
The sign, timing and cross-currency pattern match the published mechanism, the cost sensitivity is low (gross edge
about 10x cost), and total P&L survives every exclusion. **The statistical evidence is insufficient**:
- day-level p = 0.043 fails the project's multiple-testing threshold by a wide margin;
- the sign test is not significant;
- the study is under-powered (MDE about $10.7 per day versus $7.9 observed);
- the 2024 half depends on two event days with confounding news.
This is **not validated profitability**.
