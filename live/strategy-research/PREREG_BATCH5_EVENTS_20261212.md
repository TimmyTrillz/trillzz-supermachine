# Batch 5 pre-registration — scheduled US event effects over 1-5 days (2026-12-12)
Written after building the calendar and before computing any batch-5 result. Same protocol, costs, sizing, periods,
basket risk (max 2 open) and selection (D min 100 trades, V min 60, BH q=0.10 over batch-5 D-passers) as batch 2.

Calendar: data/US_EVENT_CALENDAR_2010_2024.csv (sha256 83065b03...): 119 scheduled FOMC statements
(federalreserve.gov), 180 NFP and 180 CPI release dates (bls.gov archives). All releases fall before the 21:00 UTC
daily close, so the event's daily bar is the bar labelled with the release date.

Direction is defined in USD terms (USD long = short EURUSD/GBPUSD/AUDUSD/NZDUSD, long USDJPY/USDCAD/USDCHF); for
indices, long = long the index.
- E1 pre-event: enter at the open of the event-day bar (signal on the prior bar), fixed direction (USD long or USD
  short; index long or short), exit after T days (T 1, 3).
- E2 post-event follow/fade: after the event-day close, trade in (follow) or against (fade) the event-day USD move
  (index: its own move), only if |move| >= t x 60-day stdev of daily returns (t 0, 1, 1.5); hold T days (1, 3, 5).
- E3 post-event fixed: after the event-day close, fixed direction (USD long/short; index long/short), T 1, 3, 5.
Events: FOMC, NFP, CPI separately, plus ALL (any of the three). Stop k x ATR20 (k 2, 3), no target. Baskets: FX7 and
IDX3 (index periods 2017-2020 / 2021-2024).
