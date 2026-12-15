# Adversarial audit of Search B's 3 forward candidates: date clustering (2026-12-15 04:15 UTC; no new variants)
Trades: reprice_v2/TRADES_*_base.csv.gz (fx_costs v2 base, $37.50), grouped by entry date (one date = one news/CB event).
| candidate | period | trades | dates | sum R | trade t | date-level t | drop top 1 / 3 / 5 dates (sum R) |
|---|---|---|---|---|---|---|---|
| FWD-B23 news follow | 2010-17 | 83 | 44 | +6.96 | 1.39 | 1.06 | +3.43 / -0.53 / -3.16 |
| FWD-B23 | 2018-24 | 98 | 55 | +18.12 | 2.81 | 1.90 | +13.08 / +5.99 / +1.79 |
| FWD-B24 CB hike/cut follow | 2010-17 | 69 | 34 | +2.53 | 0.59 | 0.47 | +0.94 / -1.96 / -4.00 |
| FWD-B24 | 2018-24 | 337 | 75 | +29.54 | 2.22 | 1.47 | +18.21 / +6.91 / -0.15 |
| FWD-B22 CPI straddle | 2010-17 | 287 | 79 | +3.77 | 0.36 | 0.18 | -5.36 / -22.21 / -30.82 |
| FWD-B22 | 2018-24 | 475 | 81 | +42.74 | 1.98 | 0.89 | +24.80 / -6.32 / -30.55 |
Independent check: B23 2018-24 reproduces the outside review exactly (+18.117 R; minus the 5 best dates +1.793 R).
Finding: all three are carried by 3-5 event dates; date-level t < 2 everywhere; dropping the top 3-5 dates removes
the profit in every case. The trade-level t-stats overstate significance because several pairs trade the same event.
Recommendation: keep all three as forward WATCH only (no capital, no challenge use); rank last for challenge completion
and 14-day payout; long-term profitability unproven. No 2025-26 data used.
