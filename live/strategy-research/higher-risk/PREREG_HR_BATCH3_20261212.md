# Pre-registration: higher-risk branch, batch 3 — index intraday — 2026-12-12 (before any batch-3 result)
Inherits PREREG_HIGHER_RISK_20261212.md and PREREG_HR_BATCH2_20261212.md (B = $50 sizing, selection rules, no fills in
the first 4 h of the week or 20:00-01:00 UTC). Indices intraday were not tested by either thread before.

Data: US500, US30, DE40 MT5 exports, true M15 only from 2018 (earlier years are daily/hourly) -> D = 2018-01-01..
2020-12-31, V = 2021-01-01..2024-12-31 (>= 3 of 4 V years positive replaces 4 of 7). No holdout data exists for
indices: best label possible is VALIDATED-HOLDOUT-PENDING.
Costs (INDEX-COSTS-UNVERIFIED, contract 0.01 lot = 0.1 index unit, confirmed by the $25 thread): spread US500 0.6,
US30 2.5, DE40 1.5 points (stress x1.5), slippage 0.25 x spread per side (+1 x spread on stops; stress x2), no
commission, swap -(price x 5%/360) per night both sides with Friday counted 3x (stress x1.5). DE40 $ = points x 0.1 x EURUSD.
Sessions: US cash open 09:30 New York, cash close 16:00 New York; DE40 cash open 09:00 Frankfurt, close 17:30 Frankfurt
(converted to UTC with tz rules). Stops 0.5 x daily ATR(14) unless stated. Units: each index alone and IDX3 pooled.

Families:
- I1 time of day: entry at each full UTC hour 01:00-19:00, hold {1, 2, 4} h (exit <= 19:45), long or short;
  per index (no pool). 3 x 19 x 3 x 2 = 342.
- I2 cash-open gap: gap = price at cash open - price at the prior cash close; |gap| >= g x ATR, g in {0.1, 0.25, 0.5};
  fade or follow; exit {60 min, gap fill (fade only, else 60 min), cash close (capped 19:45 UTC)}. 4 units x 3 x 2 x 3 = 72.
- I3 cash-open opening range: range = first R in {15, 30, 60} min after cash open; stop-order entry on break within the
  next 3 h; stop {far side, mid}; target {1R, 2R, cash close}; long and short separate. 4 x 3 x 2 x 3 x 2 = 144.
- I4 intraday momentum (Gao et al. style): sign of move from prior cash close to {open+30 min, open+60 min}; trade the
  last {30, 60} min before cash close (capped 19:45 UTC), follow or fade. 4 x 2 x 2 x 2 = 32.
- I5 overnight hold: long at {19:00, 19:45} UTC, exit next day at {07:00, cash open} UTC; filter {none, close > SMA50};
  stop 1.0 x ATR. 4 x 2 x 2 x 2 = 32.
Total batch 3 = 622. Branch running total 4,240. Selection as parent (BH q 0.10 over batch-3 D-passers).
