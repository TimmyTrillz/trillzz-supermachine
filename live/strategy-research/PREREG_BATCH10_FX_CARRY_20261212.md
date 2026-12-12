# Batch 10 pre-registration — FX carry with realistic retail swaps (2026-12-12)
Written before the rate data was downloaded or any statistic computed.
Hypothesis: the FX carry premium (long high-yield vs low-yield currency) survives FundedNext-style costs and swaps
when trades are held ~1 month and sized at $25 risk.
Data: free FRED/OECD monthly short rates (3-month interbank; call money where 3M is missing), 2009-2024 only;
MT5 daily bars for 18 pairs: EURUSD GBPUSD AUDUSD NZDUSD USDJPY USDCAD USDCHF EURGBP + the 10 batch-8 crosses.
Rate for month m is used only from the first trading day of month m+2 (publication lag).
Signal: at the first trading day of each month, carry_i = rate(base) - rate(quote). Variants:
- C1 long the top-K pairs by carry (K 1, 2), direction long if carry > 0 else skip (or short the pair if carry < 0 and it is
  in the top-K by |carry|: variant "abs").
- C2 = C1 but only when the pair's close is above (long) / below (short) its SMA(n), n 50/100/200 (carry + trend).
- C3 = C1 but skip months where the pair's 20-day ATR / 250-day median ATR > 1.5 (crash filter).
Hold to the next monthly rebalance (max 23 trading days) unless stopped; stop k x ATR20 (k 3, 4, 6). No target.
Swaps (replacing the fixed swap table for this batch): per night, (rate_base - rate_quote - 1.0%) / 360 x price for longs,
(rate_quote - rate_base - 1.0%) / 360 x price for shorts (1.0% = broker markup, stress 2.0%), triple Wednesday.
Other costs: trillzz-costs spreads/commission/slippage; entry spread floored at 3x table spread (rollover-time fill).
Portfolio: max 2 open positions, one per pair; $25 risk; size_infeasible skipped.
Periods: D 2010-01-01..2017-12-31, V 2018-01-01..2024-12-31.
Selection: D >= 60 trades (monthly strategy; reduced from 100 because 2 positions x 12 months x 8 years = 192 max), D mean > 0,
t >= 2; V >= 50; BH q=0.10 across batch-10 D-passers; V mean > 0 base and stress; >= 4 of 7 V years positive; neighbours.
