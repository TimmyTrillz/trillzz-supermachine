# Search B batch 8: conditional intraday rules at $37.50 (pre-registered 2026-12-12, before any result)

Scope (owner split 2026-12-12): Search B = intraday/hourly, mean reversion, events/stocks, pairs, ML. No daily/weekly
trend-following or carry (Search A). Risk basis B = $37.50 per trade (owner-approved research size). Units = floor(B/risk per unit).

Units and periods (unchanged from earlier batches, all M15, BID + spread, costs as in batches 2/3/6):
- FX8 basket, XAUUSD: D 2015-2017, V 2018-2024, >= 4 of 7 V years positive. Session 07:00-16:00 UTC, exit by 19:45 UTC.
- IDX3 basket (US500, US30, DE40): D 2018-2020, V 2021-2024, >= 3 of 4. Cash session, exit at cash close (cap 19:45 UTC).
- US13 stocks basket: D 2015-2021, V 2022-2024, >= 2 of 3. NY cash session.
No entries/exits in the first 4 h of the week or 20:00-01:00 UTC. Same-bar stop/target: stop first.

Families:
- J1 narrow-range-day breakout (Crabel): prior day range is the smallest of the last N days (N 4, 7), optional inside-day
  condition (no/yes). Next session: first break of prior-day high (long) or low (short); skip if both in one bar.
  Stop: far (opposite prior-day extreme) or mid (prior-day midpoint). Exit: session end, or 2R target. 16 per unit.
- J2 intraday pullback in daily trend (mean-reversion entry): trend = prior close vs SMA(T), T 50 or 200 (daily, known at
  prior close). During the first part of the session (FX/XAU 07:00-14:00; cash first 4 h), first time price moves
  k x ATR(14) against the trend from the session open (k 0.25, 0.5, 0.75): enter in trend direction. Stop 0.5 ATR beyond
  entry, exit session end or 1R target. 12 per unit, all four units.
- J3 stock gap-day opening-range trades (event proxy, US13 only): |cash-open gap vs prior cash close| >= g x ATR
  (g 1.0, 1.5, 2.0). Opening range R minutes (15, 30). mode follow = trade break of range in gap direction; mode fail =
  trade break of range against gap. Stop = opposite side of range; exit close or 2R. 24 variants.
- J4 hourly volatility squeeze breakout: H1 bars built from M15. Bollinger(20,2) width percentile over prior 120 H1 bars
  <= p (0.10, 0.20). Next H1 close outside the 20-bar high/low channel (prior bars) -> enter at the next bar open in
  break direction. Stop: channel opposite side, or 1x H1 ATR(20). Exit: 4 h or 8 h, capped at 19:45 UTC (cash close for
  indices). 8 per unit on FX8, XAUUSD, IDX3 (24). One trade per symbol per day max.

Total = 64 + 48 + 24 + 24 = 160 variants.

Selection (unchanged): D: n >= 40, mean R > 0, t >= 2. V: mean R > 0 under base and stress costs, BH q 0.10 over all
D-passers of this batch, n >= 30, year rule above, >= 60% grid neighbours positive, de-dup at 0.6 corr.
Robustness for any survivor: one-bar-later entry must stay positive (else ARTIFACT); challenge sim at $25 and $37.50.
2025-26 holdout stays sealed.
