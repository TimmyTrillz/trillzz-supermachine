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
