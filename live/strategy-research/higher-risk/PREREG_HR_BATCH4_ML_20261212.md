# Pre-registration: higher-risk branch, batch 4 — walk-forward machine learning, intraday — 2026-12-12
Written before any batch-4 result. Inherits costs, B = $50 sizing, fill bans (no week-open/rollover fills) and the
selection rules from earlier HR preregs. Rationale: ~30,000 single-rule variants across both threads found nothing;
this tests whether many weak intraday features COMBINED predict 4-hour direction after costs.

Units: FX8 basket; METALS2 (XAUUSD, XAGUSD); IDX3 (US500, US30, DE40).
Decision points: every full UTC hour 02:00-16:00 Mon-Fri (>= 4 h after the weekly open). Entry next M15 bar open;
exit at min(entry + 4 h, 19:45 UTC); stop 0.5 x daily ATR(14).
Features (known at the decision time, per symbol): moves over 1, 2, 4, 8, 24 h and 5 days in daily-ATR units; position
of price vs prior-day high, low, close (ATR units); position in today's range so far; 4 h realized vol / 20-day
hourly vol; hour of day; day of week; US event day flag (NFP/CPI/FOMC calendar); USD-basket move over 1 h and 4 h
(mean of the 7 USD pairs signed as USD strength, metals and indices use it too); daily ATR / 100-day mean ATR.
Label: sign of the mid-price move from entry to the 4 h exit.
Models (2): LightGBM (200 trees, 15 leaves, learning rate 0.03, min 200 samples per leaf, 0.8 row/column
subsample, seed 1) and L2 logistic regression (C = 0.1, standardized features). One pooled model per unit.
Walk-forward: retrain each 1 January on all earlier data of the unit (expanding). FX8/METALS2: first training year
2015, D = out-of-sample predictions 2016-2017, V = 2018-2024. IDX3: first training year 2018, D = 2019-2020,
V = 2021-2024 (>= 3 of 4 V years positive).
Trading rule: long if p(up) >= th, short if p(up) <= 1 - th, th in {0.55, 0.60}; one open trade per symbol at a time.
Variants: 3 units x 2 models x 2 thresholds = 12. Selection: D >= 40 trades, mean R > 0, t >= 2; then V base and
stress > 0, BH q 0.10 over batch-4 D-passers, >= 30 V trades, positive years rule; neighbours = the other threshold.
Branch running total: 4,252 variants.
