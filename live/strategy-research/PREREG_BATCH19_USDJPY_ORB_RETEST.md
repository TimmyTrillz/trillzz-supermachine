# PREREG Batch 19 (lane A, FX): retest of the F8 USDJPY long opening-range lead on unused 2010-2014 data (2026-12-12)

Origin: FX cost review (shared/costs/FX_COST_REVIEW_20261212.md). Lead = F8 USDJPY S0 N2 long, far stop: at the low cost tier V 2018-24
+0.06..+0.10 R (t 1.9-2.6), D 2015-17 t < 2. USDJPY rose strongly 2021-24, so drift is the main alternative explanation.
Fresh data: USDJPY M15 2010-01-01..2014-12-31 (MetaQuotes-Demo, true M15 checked). F8 never used it (its window began 2015).
2025-26 stays sealed.

Frozen rule (B's code, families.f8, unchanged): range = 00:00-02:00 UTC high/low (S0, N2); long when price trades above the range high
within M hours (M3 or M6); stop = range low ('far'); target T x stop distance (T0 = none, T1, T2); time exit at 10:00 UTC (N+8).
Variants: M in {3,6} x T in {0,1,2} = 6. PRIMARY = M3 T0 (the best low-tier lead); the other 5 are reported, Holm-corrected.
Costs: shared fx_costs tiers patched into B's cost model (as search/reprice_hr_fx.py): base and stress. $50 basis sizing as in F8.
Drift control (same days, same costs): enter long at 02:00 UTC every weekday the range is valid (no breakout condition),
stop = range low, same target and time exit. Also reported: the short-side mirror (should be negative if the rule has edge
beyond drift... reported only).
GO gate (all required, primary variant): (1) base mean R > 0 with t >= 2.0 on 2010-14; (2) stress mean R > 0;
(3) rule minus control mean R > 0 with Welch t >= 2.0; (4) >= 3 of 5 years positive at base.
If GO: score on challenge_sim V4 (strict/exempt/maintenance) and add to the forward tracker. If NO-GO: lead closed.
