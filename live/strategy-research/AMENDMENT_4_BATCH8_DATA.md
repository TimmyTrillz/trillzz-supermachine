# Amendment 4 (batch 8 data handling) — 2026-12-12, after the export and integrity checks, before any batch-8 statistic
Facts found in the export (structure only, no returns computed):
- Stock files record spread_points = 0 everywhere. Stock cost therefore uses an assumed round-trip spread of 0.05% of
  price (stress 0.10%), plus commission 0.004%/side and slippage 0.03%/side as pre-registered.
- Stocks trade ~6.5 h/day: a stock daily bar needs >= 5 hourly bars (FX/indices keep >= 12).
- Index point sizes from price digits: AUS200 0.1, EUSTX50 0.1, HK50 0.1, JPN225 1, UK100 0.1, USTEC 0.01.
  Index P&L converted to USD for sizing only at fixed rates AUD 0.70, EUR 1.10, HKD 0.128, JPY 1/110, GBP 1.27.
- FX crosses: USD value per price unit uses the daily close of AUDUSD, NZDUSD, USDCAD, USDCHF, USDJPY (or EURUSD/GBPUSD
  where needed) from the batch-1 cache. Unknown swaps = -5 points both sides (trillzz-costs rule), triple Wednesday.
- Indices and stocks: triple swap Friday (FundedNext symbols page).
- Data exclusions fixed before results: META rows before 2022-06-09 (different instrument), GOOG rows before 2014-04-04
  (unadjusted split), GOOGL dropped (prereg). EURCHF kept but missing 1-18 Jan 2015 (SNB crash hidden: any EURCHF
  result is flagged optimistic). GBPNZD multi-week gaps 2011-2014 kept as-is.
- Single-symbol tests need >= 2 full D years: USTEC and UK100 enter only the pooled IDX6 basket.
- Sizing feasibility for stocks also requires notional at $25 risk <= $2,500 (1:2 leverage on $1,250 margin).
- F9 driver US500 exists only from 2017 (2017 partial): F9 on stocks/indices simply has no signals before 2017.
