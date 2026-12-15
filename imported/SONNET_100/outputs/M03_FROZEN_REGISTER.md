# M03 FROZEN REGISTER - round-number event study (DIAGNOSTIC ONLY)
Frozen 2026-11-20 BEFORE any M03 return/outcome was computed. SHA-256 of this file is in `M03_FROZEN_REGISTER.sha256`; `code/m03_diagnostic.py` refuses to run if the file changed. The only data looked at before freezing were EVENT COUNTS (`code/m03_counts_only.py`: no returns computed or printed). This is not a strategy; no trade rules, stops or sizing are defined here.

## 1. What the research documents (full texts read: Osler, NY Fed Staff Reports 125 (Mar 2001) and 150 (Jun 2002); saved in `research_downloads/`)
- **Order data (SR125):** 9,667 stop-loss and take-profit orders at one large dealing bank, 1 Sep 1999 - 11 Apr 2000; 43% USD/JPY, 33% EUR/USD, 24% USD/GBP; mean size $5.8m. Requested execution rates cluster at round numbers: strongest at endings 00, then 50, then other 0, then 5; no special clustering at 25/75. **Take-profit orders cluster AT round numbers; stop-loss buy orders cluster just ABOVE and stop-loss sell orders just BELOW them.**
- **Implied predictions:** (1) price tends to reverse ("bounce") at round numbers (take-profit orders act as a partially reflecting barrier); (2) price trends faster after crossing (stop-loss cascades).
- **Price tests (SR150, also Osler 2000/2001):** Reuters minute quotes, Jan 1996 - Apr 1998, USD/DEM, USD/JPY, USD/GBP, New York hours 09:00-16:00 only. A level is "reached" when the rate comes within **0.01%** of it. "Crossed" = above (below) the level 15 minutes after rising (falling) to it; "reversed" = not beyond it after 15 minutes. Controls = arbitrary numbers (same digit precision, within the interval's range, 10,000 random sets). Test: 58 ten-day intervals, sign/binomial test of round vs arbitrary. Reported: DEM reversal frequency 59.3% at round vs 54.8% at arbitrary numbers (round higher in 46 of 58 intervals); average 15-minute move after crossing 0.061% (round) vs 0.054% (arbitrary); excess move after crossing minus after reversing 0.0130% for USD/JPY; effects significant for hours, not for days; reversal result not significant for USD/GBP.
- **Documented limitations/gaps:** quotes not transactions; no transaction costs in the tests; 1996-98 and 1999-2000 market structure; one bank's order book; the paper states statistical analysis cannot prove causality.

## 2. Assumptions needed to reproduce this with M15 bid OHLC (NOT documented by the source)
1. M15 bid bars replace minute quotes; a "reach" uses the bar's high/low, not a quote path. 2. Tolerance is a fixed 1.0 pip (about 0.01% of price 1.0-1.3 for these pairs; 0.01% x price is 0.6-1.3 pips here). 3. The paper classifies crossing vs reversal using the price 15 minutes AFTER the hit (look-ahead for trading); a tradable rule needs a causal analogue, which I define from the touch bar itself (section 3). 4. Broker clock inferred as New York close (ET+7); NY 09:00-16:00 = broker 16:00-23:00. 5. 1999-2000 order clustering is assumed to persist in 2023-24 retail-broker prices (untestable: no order data). 6. Paper effect sizes are in % of price for 15-minute moves relative to arbitrary levels, not directional trading edges in pips: **a comparable expected net pip edge is UNKNOWN and none is assumed.**

## 3. PRIMARY hypothesis (single, frozen)
- **Instruments/data:** AUDUSD, NZDUSD, EURUSD, GBPUSD, M15 bid, events with signal-bar open in 2023-01-01..2024-12-31 (2022 warm-up only).
- **Levels:** price = (50 k) pips x 0.0001, i.e. endings 00 and 50 in the 4th decimal.
- **Event class TOUCH:** completed bar i whose extreme reaches the level within +-1.0 pip and does not trade through by more than 1.0 pip, approached from the side given by the PRIOR bar's close (more than 1.0 pip away from the level). From below: bar high in [L-1, L+1]. From above: bar low in [L-1, L+1]. Prior close within 1 pip of the level -> no event.
- **Session:** signal-bar open between broker 16:00 and 22:45 inclusive (NY 09:00-15:45, the paper's window).
- **Direction (fixed, not tuned):** FADE: SELL after a touch from below (resistance), BUY after a touch from above (support).
- **Timing:** signal at the completed touch bar; entry = open of the next bar; holding window = 8 bars: exit at the close of the 8th bar after entry (2 hours; within the horizons where the source reports significance).
- **Overlap:** one event stream per pair; an event is skipped if its entry bar is not after the exit bar of the previous event in the same stream (non-overlapping holds).
- **Gaps/missing data:** events whose entry bar is not exactly 15 minutes after the signal bar, or whose 8-bar window contains a gap, are excluded (counted and reported).
- **Costs (engine v2 mechanics):** BUY pays the spread at the entry-bar time of day, SELL at the exit-bar time (x2 in broker hours 23 and 0); spreads EUR 0.8, GBP 1.1, AUD 1.1, NZD 1.6 pips; slippage 0.1 pip per side. **Stressed:** spread x1.5, slippage 0.3 per side, $0.07 commission (0.7 pip).
- **Unit of inference:** calendar-week clusters (events inside a week stay together), 4,000 block-bootstrap resamples, seed 20261120. Cluster-robust (CR1) SE reported as cross-check. 4 pairs are treated as one correlated sample via the weekly clusters; the effective independent event count is reported separately.
- **Control events:** the identical procedure on three non-round grids with offsets 14, 26 and 39 pips (spacing 50; last pip digits 4, 6, 9 - the least round endings), same pairs, hours, tolerance, overlap rule. Control mean = pooled mean over the three grids. **Excess = mean gross (round) - mean gross (control)** in the same fade direction.
- **Expected event counts (from the pre-freeze count-only check):** round TOUCH about 633 (2023) and 613 (2024) pooled over 4 pairs; each control grid 630-690 / 641-658; round BREAK about 455/345; round FAILED_BREAK about 284/168.
- **Multiplicity:** decisions use alpha_adj = 0.005 (two-sided, 99.5% intervals), inherited from the phase-4 screen (K = 10 distinct testable mechanisms). 95% intervals are also shown. Only the primary test and its excess-vs-control comparison are decision-bearing.

## 4. Success criteria and verdict logic (frozen)
- **P1 (economic):** pooled 2023-24 NET (base cost) mean per event > 0, its 99.5% block-bootstrap interval lower bound > 0, AND net mean > 0 separately in 2023 and in 2024, AND >= 100 events per year.
- **P2 (scientific specificity):** gross excess over control > 0 with 99.5% interval lower bound > 0.
- **Verdict:** P1 and P2 -> "SUPPORTED (diagnostic): eligible for a separate pre-registered strategy design and referee review; not evidence of profitability". P2 only -> "ROUND NUMBERS DIFFER FROM CONTROLS BUT NOT NET-EXPLOITABLE AT MODELLED COSTS". P1 only -> "NET POSITIVE BUT NOT ROUND-NUMBER-SPECIFIC: generic drift, no support for the mechanism". Neither -> "NOT SUPPORTED" if the corrected MDE80 (section 6) is <= base cost (cost-sized effects were detectable), else "INCONCLUSIVE (underpowered)".
- A fade result that is significantly NEGATIVE is reported as a continuation tendency; it is NOT a second hypothesis and cannot be promoted after the fact.

## 5. Secondary DESCRIPTIVE classes (pre-assigned directions, not winners; same costs, windows, controls, alpha)
- **BREAK:** bar traded through the level by more than 1 pip and CLOSED beyond it by more than 1 pip -> direction CONTINUATION (the stop-loss cascade prediction). **FAILED_BREAK:** traded through by more than 1 pip and CLOSED back on the approach side by more than 1 pip -> direction FADE of the break (toward the approach side). Also counted and excluded: GAP_THROUGH (whole bar beyond the level) and AMBIGUOUS (traded through, closed within +-1 pip).
- These are reported with controls for completeness. They cannot satisfy or replace the primary verdict; any positive result there is labelled exploratory and requires its own future pre-registration.

## 6. Power (corrected method)
The phase-4 MDE (normal critical value x cluster SE) gave about 77% detection when the MDE80 was planted in simulation. For this study the MDE is **simulation-calibrated**: planted effects are added to the real demeaned event series, the same cluster-robust test with t(G-1) critical values and alpha_adj = 0.005 is applied to week-block resamples, and the effect achieving 80% (and 90%) detection is found by bisection (R = 2,000 per step). Reported next to the formula MDE; the calibrated value governs the "adequately powered" statement. Reference effect for "can the sample detect the expected effect?": the expected effect is UNKNOWN, so the reference is the base cost (a gross effect below cost is economically worthless).

## 7. EXPLORATORY analyses (listed now in full; all will be reported; none may be selected as a winner)
Each uses the same TOUCH/fade definition unless stated and is labelled EXPLORATORY with 95% intervals and no decision weight:
1. Sessions by broker-hour bucket of the signal bar: 00-07 (Asia), 08-14 (Europe), 15-18 (overlap), 19-23 (late); and all hours pooled.
2. Volatility: events split into terciles of the 96-bar mean M15 range at signal time (terciles computed over the primary events pooled).
3. Price precision: tolerance 0.5 pip and 2.0 pips; Osler-style relative tolerance 0.01% of price; level class 00-only vs 50-only (spacing 100 pips at offsets 0 and 50).
4. Gap treatment: windows containing gaps included (raw bar prices) versus excluded (primary); GAP_THROUGH events reported as their own class (continuation direction).
5. Overlap: no suppression of overlapping holds (all touches), reported with the clustered, not independent, count.
6. Splits by pair and by year; by approach side (resistance vs support).
7. Phase-4 screening template (all touches irrespective of class, all hours, 8-bar hold, no direction) for continuity with POWER_SCREEN.csv.
No other variations will be run. Holding window, direction, tolerance and hours of the primary are NOT to be changed.

## 8. Things this study cannot show
Whether the order-clustering mechanism exists in 2023-24 (no order data); anything about broker-specific bid/ask or slippage (modelled); anything after 2024; strategy profitability.
