# Thread C batch C3: month-end pension-rebalancing pressure on US index CFDs
Written 2026-12-12 ~12:20 UTC, BEFORE downloading any bond yield data and before computing any month-end index return.

## Source and lane
Harvey, Mazzoleni & Melone (2025), "The Unintended Consequences of Rebalancing" (NBER w33554). A simulated 60/40
stock/10y-bond portfolio's equity overweight at the prior close predicts NEGATIVE S&P 500 returns in the last ~4 trading
days of the month (t ~ -3.8, 1997-2023), with partial reversal in the first days of the next month. This is a flow/calendar
effect on an index. It is not price trend or carry (lane A), and not stock, earnings, intraday or ML (lane B).
FundedNext has no bond CFDs, so only the equity leg is implementable.

## Data
- US500 and US30 daily closes from MetaQuotes-Demo M15 (thread-c/data/mt5_idx), 2016-01..2024-12.
- US 10-year Treasury constant-maturity yield, daily (US Treasury par yield curve, free), 2015-12..2024-12.
  Bond daily return = -8.0 x (change in yield) + yield/252 (duration-8 proxy).
- 2025-26 stays sealed (one holdout run, only if the gates pass).

## Signal
A 60/40 portfolio (US500 price + bond proxy) resets to 60/40 at each month's last trading day close and drifts daily.
dev = equity weight - 0.60 at the entry close.
- Month-end leg: enter at the close of trading day T-5 (T = month's last trading day) and exit at the close of T-1
  (this holds the returns of T-4..T-1). Direction = -sign(dev).
- Reversal leg (variants with it): enter at the close of T and exit at the close of the 2nd trading day of the next month.
  Direction = +sign(dev measured at T-5).

## Variants (4, all counted): threshold |dev| >= theta, theta in {0, 1.0%} x reversal leg {off, on}.

## Trading model
Risk $37.50 per trade. Stop = 2.5 x ATR20 (daily, known at entry), checked on daily closes (exit at that close if beyond).
Size = floor to 0.1 index units (= 0.01 lot assumption, INDEX-COSTS-UNVERIFIED), skip if the minimum size risks > $37.50.
Costs: US500 spread 0.6 pt, US30 2.5 pt, + 0.25 x spread slippage per side; financing (US 3m + 2.5%)/365 per night on
longs; shorts pay 2.5%/365 net of rate (conservative: shorts receive nothing). Stress: spread x2, markup 3.5%.
R = net / 37.50.

## Gates (per variant, US500; Holm across the 4 variants on the G1 p-value)
G1 mean net R > 0 at base AND stress, one-sided t-test p (Holm-adjusted) <= 0.05, n >= 90 trades.
G2 >= 6 of 9 years positive.
G3 placebo: the same rule with the window shifted to trading days T-15..T-11 (mid-month) must have a lower mean R.
   Actual minus placebo > 0.
G4 US30 with the same variant: mean R > 0 (robustness, not Holm).
Also report: 2024 alone (after the paper's sample), and challenge_sim.py results (alone it trades only 12-24 times a year).
Labels: NO-GO / VALIDATED-HOLDOUT-PENDING (G1-G4) -> candidate component for the C2-style portfolio and a 2025-26 holdout.
Note: 2016-2023 lies inside the paper's own sample, so this is an implementability replication on CFD prices, not new
evidence. Only 2024 and the 2025-26 holdout are truly out-of-sample.
