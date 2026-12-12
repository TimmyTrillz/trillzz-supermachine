# Batch 2 pre-registration — pooled basket rules (2026-12-12), written before any batch-2 result
Follows PREREG_SEARCH_PROTOCOL_20261212.md (a9a1486e...) and amendments 1-2. Batch 1 (14,856 single-market daily
variants) found 0 validated winners; ledger LEDGER_BATCH1_DAILY.csv (ace004fc...).

Why: single-market daily rules have too few trades for power (median ~30/period). Pooling one rule across many
markets multiplies trades and reduces the chance that one market's regime drives the result.

Design
- Baskets: FX8 = EURUSD GBPUSD AUDUSD NZDUSD USDJPY USDCAD USDCHF EURGBP; IDX3 = US500 US30 DE40 (index periods per
  amendment 2). Each basket variant = one rule (same family and parameters) run on every member.
- Rules: the batch-1 daily grid for F1-F6 and F9, plus F12 = F1 and F3 variants with a volatility-regime filter
  (only when ATR20/ATR250 > 1, or only when < 1).
- Portfolio risk: at most 2 positions open across the basket at once (the owner's $50 aggregate cap at $25 each);
  when signals compete, earlier entry wins, ties broken alphabetically by symbol. One position per symbol.
- Costs, sizing, periods (D 2010-2017 / V 2018-2024; indices D 2017-2020 / V 2021-2024): unchanged.
- Selection: as in the protocol, except the discovery minimum is 100 trades and the validation minimum 60 trades;
  BH q = 0.10 over all batch-2 D-passers. Robustness uses the same neighbour definition. Holdout rules unchanged.
- Cumulative honesty: the report will state batch-1 + batch-2 variant counts together.
