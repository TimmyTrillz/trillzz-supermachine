EMOM IMPLEMENTABLE REFERENCE — SEALED PREREGISTRATION
Date: 2026-11-27
Strategy: Dahlquist & Hasseltoft (2020), “Economic Momentum and Currency Returns”
Data pack: data/emom, reviewer pack commit 8bc6a62
Manifest SHA-256: a207c31c3595d1ef81be43d80cc164a464d7411827ef71944d0851429d8b56a6
Status: SEALED SPECIFICATION. No returns have been computed. Do not run until independent review and owner authorization.

1. Objective

Test whether an implementable economic-momentum currency portfolio earns positive returns after conservative FundedNext costs. This evaluates one paper-specified mechanism and portfolio construction. It is not a forecast of achieving the account target.

2. Paper baseline

Use the authors’ TREND COMBO. Its economic-activity index uses industrial production, retail sales, and inverse unemployment. Its inflation index uses consumer and producer price indices.

For currency c, fundamental index i, lookback l and month t, trend is log growth:

z(c,i,l,t) = ln(X(c,i,t)) − ln(X(c,i,t−l))

The paper studies lookbacks l = 1 through 60 months. Each month, currencies are ranked cross-sectionally for each index/lookback sub-strategy. Rank-based weights create a dollar-neutral portfolio with one dollar on the long side and one dollar on the short side. The trend combo aggregates sub-strategies across indices and lookbacks using inverse past volatility weights.

The paper’s footnote 6 states: “The results are based on using three-month-lagged information when forming portfolios to guarantee that investors had access to relevant macro information when rebalancing and to address the fact that macro data are often published with a lag.” Apply this three-month lag to non-interest-rate macro inputs.

3. Frozen gap-fills and sensitivities

Component combination — gap-fill (paper silent): within each country index, combine component log-growth measures using an equal-weighted average after cross-sectional standardization.

Missing components — at month t, each index is the average of available components. If a country has no components for an index, exclude it from that index’s ranking that month.

Inflation direction — the paper reports that past inflation predicts currency returns positively. Stronger inflation trend therefore contributes a stronger currency score.

Inverse-volatility weighting — exponentially weighted strategy-return volatility based on daily spot returns, RiskMetrics lambda 0.94. Use a three-year equal-weight burn-in. Do not impose a separate 36-month rolling window.

Quarterly series — do not interpolate. For CH industrial production and unemployment, AU industrial production, retail, CPI and PPI, and NZ all five components, carry the latest quarter forward only once it would have been published, defined conservatively as quarter-end plus three months.

Latest-revised data — the pack contains latest-revised observations, not vintage snapshots. The three-month lag addresses publication timing but not revisions. Disclose this as a look-ahead limitation.

All other indices, individual indices, lookback subsets, individual lookbacks, quintile portfolios, and the dollar-exposed time-series strategy are sensitivity analyses only. They cannot decide pass or fail.

4. Implementable universe and portfolio

Universe: G10 currencies in the paper that are tradable as FundedNext FX symbols: AUD, CAD, CHF, EUR, GBP, JPY, NOK, NZD, and SEK. USD is the base currency. Exclude pegged DKK. Verify actual tradable symbols on the account before any execution.

Define Score_c as the aggregated trend-combo portfolio weight of currency c: the inverse-volatility-weighted sum of its 120 sub-strategy rank weights (2 indices × 60 lookbacks). At each month-end rank eligible currencies by Score_c. Hold the top three long and bottom three short, 0.01 lot each, versus USD. Rebalance monthly. This is a constrained implementation of the paper’s broader rank-weighted portfolio.

5. Stop and position feasibility

For each pair, stop distance is 1.5 × the trailing 12-month standard deviation of that pair’s monthly log returns × entry price. Check the stop on daily closes. If the close is beyond the stop, exit at that close.

Maximum risk per position is $50, including stressed costs to the stop. If risk at 0.01 lot exceeds $50, skip and log size_infeasible. Never tighten a stop to force a fit. After a stop-out, do not re-enter that currency position until the next month-end rebalance.

For the balanced long/short basket, aggregate open risk may reach $300 on the $10,000 basis. If the six-position basket exceeds $300 in a month, reduce it to top two long and bottom two short by trend-combo score. If that basket still exceeds $300, skip positions in ascending absolute score order until it fits. This fallback is fixed before results are opened.

6. Data and evaluation window

Data pack: reviewer-built free FRED/OECD pack at data/emom, repository commit 8bc6a62. MANIFEST.csv SHA-256: a207c31c3595d1ef81be43d80cc164a464d7411827ef71944d0851429d8b56a6. All 59 listed series files were independently hashed and matched the manifest on 2026-11-27. No 2025+ rows are used.

Evaluation window: January 2010 through December 2022. PPI and Japanese CPI end during 2021–2022, so after the three-month non-rate-data lag full-component signals exist only through approximately December 2022. January 2023 through December 2024 is diagnostic only, using the frozen available-components rule. It cannot determine the primary pass/fail result.

Warm-up begins in 2005 for the 60-month lookback. Apply the three-year equal-weight burn-in for inverse-volatility weights. CVM used 2010–2024 FX prices for its different carry/value/momentum signal. Disclose this price-history overlap. EMOM’s signal has never been run; 2010–2022 is unseen for EMOM.

FX prices use monthly observations formed from the last available daily FRED H.10 noon rate of each month: DEXUSAL, DEXCAUS, DEXSZUS, DEXUSEU, DEXUSUK, DEXJPUS, DEXNOUS, DEXUSNZ, and DEXSDUS. These are mid-market noon rates, not executable bid/ask.

7. Costs and risk policy

Use the $10,000 monthly FX basis under OWNER_2026_11_27 and the owner-approved balanced-basket limit. Report net performance as percent of the $10,000 account per month:
- Risk per position: $50 maximum including stressed costs to stop.
- Aggregate open risk: $300 maximum for this balanced long/short basket.
- Daily loss: $200 including floating losses, reset at broker server midnight.
- Floating-equity floor: $9,400.
- Gross notional: $20,000.
- Margin: $2,500.
- Lot minimum/step: 0.01/0.01, assumption pending verification on the actual account.

FundedNext limits also apply. Scaled to the $10,000 basis, its own limits are a $9,200 equity floor and $400 daily loss limit. The stricter internal floor and daily loss limits above govern this test.

Use C14 commission at $7 per 1.00 lot per side ($0.14 round trip per 0.01 lot), conservative spreads from the trillzz-costs skill, base slippage 0.3 pip per side, and stressed stop slippage 1.0 pip. Use spreads of 1.6 pips for USDCAD and USDCHF. Stress SEK and NOK spreads at 3× the EURUSD conservative spread.

Swap source is the read-only MetaQuotes-Demo specification export at OPUS_100/DATA_EXT/mt5_spec_20261126 for every pair. Record each pair’s source value and units. If a pair is missing, assume −1.0 pip per night per side. Calculate both 1× and 2× swap cases, with Wednesday triple swap. Demo swaps are assumptions, not FundedNext historical terms. Add all these costs to FRED mid-price returns. FRED H.10 noon rates are mid prices, not executable bid/ask, so apply the specified stressed costs. Never use any bar spread field.

8. Power

Use the implementable-portfolio paper-implied Sharpe 0.57 for the run/no-run power decision. The reviewer’s estimated power is approximately 66% over the 13-year primary period. Report the autocorrelation-adjusted effective sample size used to calculate power.

Also report the half-decay Sharpe 0.29 and approximate power 29% as a stated risk, not a run/no-run gate. Monthly observations must not be assumed independent without adjustment for serial correlation.

9. Benchmark, random-direction control, and pass/fail

The portfolio is dollar-neutral. Benchmark it against zero return (cash).

Construct at least 10,000 random-direction twins using identical dates, position counts, sizing, costs, and risk limits, with directions randomized. Pass only if all conditions hold:
- stressed net return > 0;
- one-sided random-twin p ≤ 0.05;
- net remains > 0 after removing the five largest positive contributions;
- all internal and FundedNext risk limits are respected.

Report Harvey–Liu haircut Sharpe for information only. It does not determine pass or fail. Report annual results, trade counts, drawdown, stop-hit share, size_infeasible share, spread, commission, swap, and effective sample size. The 2023–2024 diagnostic cannot change the primary verdict.

If any pass condition fails, record FAIL and close this implementation. Do not change thresholds after viewing outcomes.

10. Seal and execution control

This preregistration is frozen and hash-sealed before any directional returns are computed. Do not run until the independent reviewer has reviewed this exact sealed text and the owner authorizes the single test. Do not use paid data or services. No returns have been computed for this preregistration.
