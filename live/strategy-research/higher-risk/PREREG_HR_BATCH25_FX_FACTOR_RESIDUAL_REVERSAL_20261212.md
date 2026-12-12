# Search B batch 25: FX factor-residual reversal, 2-10 day holds (pre-registered 2026-12-12, before running)
Why: single-pair z/RSI reversion (F3), consecutive-move reversal (F4), cross-asset ranking (X1), 2-leg rolling-beta pairs
(HR batch 5) and intraday strength ranking (C16) all failed. Untested here: fading only the part of a pair's multi-day move
that is NOT explained by common FX factors (USD, risk-on/off). Residual (idiosyncratic) reversal is documented in equities
(Blitz, Huij, Lansdorp & Verbeek 2013) and the common factors carry the trends that killed raw reversion.
Model: daily 21:00 UTC bars. Factors = first K principal components (K 1 or 3) of the 7 USD majors' daily log returns
(USD as quote: USDJPY/USDCAD/USDCHF inverted), fitted on the trailing 250 days ending the day before (no look-ahead).
Each FX18 pair's daily return is regressed on those PCs over the same 250 days; residual e_t = actual - fitted (betas from
the window, applied to day t). Signal S = sum of the last L residuals (L 3, 5, 10) / (residual sd x sqrt L).
Rule: if |S| >= z0 (1.5, 2.0), fade: side = -sign(S). Entry 01:00 UTC next day, time exit 01:00 UTC after H days
(H 2, 5, 10), stop 2.0 x ATR14. One open position per pair (signals while open are skipped).
Grid: K 2 x L 3 x z0 2 x H 3 = 36 counted variants. Diagnostic (not counted, no selection): K=0 (raw z of L-day returns).
Periods: D to 2017 (majors 2010+, crosses 2015+; first 250 days are warm-up), V 2018-24. 2025-26 sealed.
Costs/sizing: batch 23-24 engine, $37.50, base and stress, plus one-day-late entry check. Pass: batch-8 selection rules
(D n >= 40, mean > 0, t >= 2; V mean > 0 base and stress, BH q 0.10, years rule, >= 60% grid neighbours positive).
Any survivor is repriced with shared/costs/fx_costs.py and scored with challenge_sim v4 before it counts.
