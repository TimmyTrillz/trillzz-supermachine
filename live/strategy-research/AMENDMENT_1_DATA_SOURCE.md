# Amendment 1 to PREREG_FX_GOLD_20261212.md (sha256 8c68f50b...) — written 2026-12-12 before any price file was opened

Reason: Dukascopy's free feed refused downloads (HTTP 503 then 429). No Dukascopy data was obtained.

Changes (data plumbing only; signal, exit, cost and pass rules unchanged):
1. Source = the owner's existing MetaQuotes-Demo M15 export (MQL5\Files\TRILLZZ_OPUS\hist, 2010-2024): BID OHLC +
   spread_points. Hourly bars are built from M15 (first open, max high, min low, last close).
2. Ask = bid + spread_points x point. The "actual spread" in cost rules = that value; the max(actual, table) floor
   still applies (zero-spread bars therefore cost the table spread). Indicators use bid closes instead of mid (spread
   is small vs the indicator scales; stated now).
3. Clock: server time = UTC+2 (winter) / UTC+3 (summer, EU DST dates) per trillzz-costs; converted to UTC for all
   years. That offset is verified only for 2015-2024, so H3 (time-of-day rule) uses Period A = 2015-01-01..2017-12-31
   only; H1 and H2 (daily closes) keep 2010-2017.
4. Period C (2025-2026 holdout): no gold data exists for it on hand. If a candidate passes A and B, the holdout is
   deferred until a 2025-2026 source is obtained; it is NOT replaced by anything already seen.
