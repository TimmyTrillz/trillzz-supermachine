# Search B batch 9: stock gap-continuation, refined near-miss (pre-registered 2026-12-12, before any new data is loaded)

Origin: HR batch 8 J3 "follow" (US13 gap-day opening-range breakout in the gap direction). All 12 follow variants had
mean R > 0 in D 2015-21 (+0.08..+0.20 R); V 2022-24 positive for g 1.0 (+0.10..+0.17 R, t up to 2.7, 3/3 years), negative
for g >= 1.5 (few trades). No variant passed the batch-8 rules (D t >= 2 AND V). Economic logic: earnings/news gaps keep
drifting (post-earnings-announcement drift; the $25 thread found +0.14..0.18 R multi-day PEAD on US13 in D and V).
Diagnosis of the near-miss: (1) too few trades per variant at g >= 1.5; (2) no check that the gap was a real news day;
(3) same-day exit ignores the multi-day drift; (4) stock cost assumption 0.02% spread was lighter than the $25 thread's 0.05%.

Because US13 2015-2024 has now been seen, it becomes the SELECTION set only. Honest validation uses data not yet loaded.

Rule core (fixed): daily ATR14 known at prior close; gap = cash open - prior cash close; |gap| >= g x ATR. Opening range =
first R minutes. Enter on the first break of the range in the gap direction within the next 3 h (stop order at the range
edge, long at ask). Stop = opposite side of range. Risk basis $37.50; notional cap $5,000 (FundedNext stocks 1:2 leverage).
Grid (16): g {0.75, 1.0} x R {15, 30} x volume filter {none, v2 = first-R-minute volume >= 2 x its 20-day median}
x hold {close = same-day cash close, d2 = cash close two trading days later; swaps charged, gaps through stop fill at open}.
Costs: spread 0.05% RT (stress 0.10%), commission 0.004%/side, slippage 0.03%/side (+ stop slip as before).

Validation sets:
- V1 (out-of-universe): every other US stock CFD on the MetaQuotes-Demo server with genuine M15 data 2015-2024
  (exclude US13, GOOGL, ETFs; a symbol needs >= 2 full years). Pass: mean R > 0 under base AND stress, t >= 2 after
  BH q 0.10 across the 16 variants, >= 6 of 10 years positive, one-bar-later entry still positive.
- V2 (sealed holdout, used ONCE): 2025-01-01 to latest available, US13 + V1 stocks, only for V1 passers (max 2 most
  significant). Pass: mean R > 0 under base costs.
- Deployability: challenge sim with the V1 trade stream restricted to FundedNext-listed stocks.
Selection-set (US13 2015-24) numbers are reported but cannot qualify a variant.

## Amendment 1 (2026-12-12 12:25 UTC, before any V1 data exists in the cloud; owner-requested extra tests)
No rule or grid changes. Extra checks a V1 passer must also survive (all on V1, 2015-2024):
1. Open-cost run: entries within the first 60 min of the cash open pay spread 0.15% RT and slippage 0.05%/side
   (vs 0.05% / 0.03% base). Mean R must stay > 0.
2. Top-winner removal: drop the best 1% and best 5% of trades by R; mean R must stay > 0 after dropping 1%.
3. Name concentration: drop the symbol with the largest total R, then the top 3 symbols; mean R must stay > 0 after
   dropping the top symbol. Also report per-symbol totals and the share of stocks with total R > 0.
4. Correlated losses: shared challenge sim with max 2 open positions, keep-alive trade monthly, block-bootstrap of whole
   months; report pass, breach, unfinished at 12 and 36 months and median time to funded, at $25 and $37.50.
5. FundedNext tradability: report the same stats for the FundedNext-listed stocks only (US13 is seen data, so this is
   descriptive) and for EU6 once exported.
Then forward test in MT5 (no live orders) for any survivor before any real-money decision.

## Amendment 2 (12:35 UTC, before any V1 price is seen): V1 universe
The server has ~1,200 US stocks with identical start dates, so "earliest history" picks A-C names alphabetically,
including micro-caps whose real spreads are far above the cost model. V1 universe is changed to the S&P 100 members
(2024 list) available on the server, excluding US13/GOOGL: ABBV ABT ACN ADBE AIG AMGN AMT AVGO AXP BA BAC BK BKNG BLK BMY
BRK.B C CAT CHTR CL CMCSA COF COP COST CRM CSCO CVS CVX DE DHR DIS DOW DUK EMR F FDX GD GE GILD GM GS HD HON IBM INTU JNJ
JPM KHC LIN LLY LMT LOW MA MCD MDLZ MDT MET MMM MO MRK MS NEE ORCL PEP PFE PG PM PYPL QCOM RTX SBUX SCHW SO SPG T TGT
TMO TMUS TXN UNH UNP UPS USB V VZ WFC WMT XOM. Today's index list carries survivorship bias, as US13 does; reported.
EU6 are not on the MetaQuotes-Demo server, so EU tests are dropped.

## Amendment 3 (12:50 UTC, before any V1 price is seen): bug fix found by Thread C's independent re-implementation
The FX "no entries in the first 4 h of the week" guard was applied to stocks. Stocks have no Sunday session, so every
Monday cash open (and every open after a holiday break > 24 h) was silently dropped: ~22% of gap days. Thread C's
trades on those days average -0.115 R, so the batch-8/9 US13 near-miss was inflated. Fix: the week-open guard does not
apply to stocks. V1 and all reported US13 numbers use the fixed code. Batch 6/8/10-15 stock results had the same
exclusion; none of them passed, so no verdict changes, but they are flagged.
