# Pre-registration: higher-risk branch, batch 2 — 2026-12-12 (written before any batch-2 result was seen)

Inherits PREREG_HIGHER_RISK_20261212.md (periods, costs, sizing at B = $50, selection rules, challenge simulation)
except where stated. Split with the $25 thread is unchanged: this branch = intraday rules and gold; $25 thread = daily
rules, stocks and crypto.

## A. Weekend-gap basket retest (owner asked for it, 2026-12-12 02:29 UTC) — done on old data, holdout NOT opened
Before opening 2025-26 data, a fill-realism check was run on 2015-2024: the same fade rule (gap >= 0.25 ATR, 4 h exit,
FX8 pooled) entered at the weekly first bar's open made +0.17 R/trade in 2018-24 (t 7.6), but entering 15, 60 or 120
minutes later lost -0.05 to -0.14 R in both periods. MT5 bar spread_points is the bar's MINIMUM spread; real Sunday-open
spreads are several times wider and the first quote is often not fillable. Verdict: ARTIFACT, NO-GO. The 2025-26 R01
files stay sealed (staged access granted read-only, files not copied). New rule for all later work: no entry or exit
in the first 4 hours of the trading week or between 20:00 and 01:00 UTC (rollover).

## B. New families (5), traded as pooled units to gain power
Units U: FX8 basket (EURUSD GBPUSD AUDUSD NZDUSD USDJPY USDCAD USDCHF EURGBP, every pair's signals taken, one result
series), XAUUSD, XAGUSD. Entries Mon-Fri 01:00-19:45 UTC only, never within 4 h of the weekly open; all positions
closed by 19:45 UTC the same day. D = 2015-01-01..2017-12-31, V = 2018-01-01..2024-12-31. Stop 0.5 x daily ATR(14)
unless stated. Daily ATR known at the prior 21:00 UTC close. One trade per symbol per day per variant (first signal).
- H1 overreaction: move over the last W in {1, 4} h (M15 opens), compared with the sd of W-hour moves over the prior
  20 trading days; signal when |move| >= z x sd, z in {2, 3, 4}, checked at each full hour 02:00-18:00 UTC; fade or
  follow; hold {2, 6} h (capped at 19:45). 3 x 2 x 3 x 2 x 2 = 72.
- H2 US scheduled events (calendar /mnt/project-files/strategy-research/data/US_EVENT_CALENDAR_2010_2024.csv): NFP and
  CPI at 08:30 New York time, FOMC statements at 14:00 New York time (US DST rules). Reaction window {15, 60} min from
  the release; trade at the window's end in the reaction's direction (follow) or against it (fade); filter {any move,
  |move| >= 0.2 ATR}; hold {1 h, until 19:45}. Event-bar costs: the entry bar's spread = max(data, 3 x table)
  (stress 5 x). 3 events x 3 U x 2 x 2 x 2 x 2 = 144.
- H3 ATR channel breakout: levels = prior close +/- k x ATR, k in {0.5, 0.75, 1.0}; first touch 07:00-16:00 UTC by stop
  order; stop {0.5 ATR, prior close}; exit {19:45, 2R target else 19:45}; trend filter {none, only in the direction
  of close vs SMA50 of daily closes}. 3 x 3 x 2 x 2 x 2 = 72.
- H5 prior-day high/low false break: between 07:00 and 16:00 UTC price exceeds the prior day's high (low) by >= x x ATR,
  x in {0.05, 0.15}, then an M15 bar closes back inside; enter the fade at the next bar open; stop {0.25, 0.5} ATR;
  target {prior-day midpoint, 1R}; else exit 19:45. 3 x 2 x 2 x 2 = 24.
- H7 intraday momentum: sign of the move from the prior 21:00 UTC close to S in {14:00, 16:00} UTC; trade the window
  {18:00-19:45, 19:00-19:45} following or fading it. 3 x 2 x 2 x 2 = 24.
Total batch 2 = 336 variants (+ the gap-basket retest above, already NO-GO).

## Selection
Parent rules 1-6 at B = $50: D >= 40 trades, mean R > 0, t >= 2; V mean R > 0 base and stress, Benjamini-Hochberg
q = 0.10 over batch-2 D-passers, >= 30 V trades, >= 4/7 positive years; >= 60% of grid neighbours positive in V;
de-dup at 0.6 daily correlation. Holdout (2025-26) only for FX8 finalists, on the 4 pairs that have it, opened once.
Running total for this branch after batch 2: 3,282 + 336 = 3,618 variants.
