# Search B batch 27: delayed adjustment of a "sibling" currency after a currency-specific shock (TB-EXEC-004)
Pre-registered 2026-12-12, before running. Fixed grid, no later tuning.
## Overlap check of the four TB-EXEC-004 mechanisms
1. Relative currency reactions after CB decisions: batch 24 (follow decision-day moves, C1; hike/cut direction, C2; 30 variants,
   0 pass) and batch 26 (pre-meeting drift, 24, 0). Fading big decision-day moves is the mirror image of C1, and its sign flips between
   D and V, so it is not retested. The new part, the reaction of OTHER currencies, is tested here.
2. Delayed cross-currency adjustment: at intraday scale, crosses are arithmetic of the majors and adjust within one M15 bar (C11, C16).
   Multi-day catch-up after gold (C21) and equities (C19, C22) failed. Never tested: catch-up of the most correlated currency
   ("sibling", e.g. NZD after an AUD shock, CHF after a EUR shock). Tested here.
3. Multi-day reversal after currency-specific shocks: batch 25 (residual after removing 1 or 3 common PCs, 2-10 days), C12 (range-shock
   fade 1-3 days) and batch 23 (no-news big-day fade): all failed, with gross ~0 or negative. CLOSED, not retested.
4. Residuals after controlling for common factors: batch 25 (36 variants, 0 pass). CLOSED.
## Rule (all inputs known at the 21:00 UTC daily close, trade at 01:00 UTC next day)
Currency returns vs USD from the 7 majors (USD = 0). Strength s_c = r_c - mean of the 8 currencies' r. z_c = s_c / sd(s_c) over the
trailing 250 days ending yesterday. Sibling of c = the other currency with the highest trailing-250-day correlation of s
(point in time). beta = slope of s_sib on s_c over the same window.
Event: |z_c| >= k. (E1) any such day; (E2) only days with a central-bank decision for c (cb_meeting_dates + rate changes;
BoC rate-change days only; US = FOMC days from the US calendar).
Condition: (all) any event; (lag) the sibling under-reacted today: sign(s_sib) != sign(beta*s_c) or |s_sib| < 0.5*|beta*s_c|.
Trade: the sibling in the direction of beta*s_c against USD (sibling/USD major; skip if the sibling is USD). If c is USD,
the sibling is a non-USD currency and the trade is still sibling/USD. Enter 01:00 UTC next day, exit 01:00 UTC after H days.
Stop 2.0 x ATR14. One position per pair.
Grid: event 2 x k (2.0, 3.0) x cond 2 x H (3, 10) = 16. Periods D 2010-17 (first 250 days warm-up), V 2018-24; 2025-26 sealed.
Costs: fx_costs v2 base (selection) and stress (V must stay > 0), via rp.py; $37.50. Pass rules as batch 8 (D n >= 40, t >= 2;
V BH q 0.10, years rule, neighbours). E2 will have few trades; if D n < 40 it fails, with no fallback.
