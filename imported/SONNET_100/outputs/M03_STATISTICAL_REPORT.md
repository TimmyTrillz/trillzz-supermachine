# M03 STATISTICAL REPORT - round-number event study (diagnostic only)

> Not a strategy and not a profit claim. Costs are modelled; data are 2023-2024 M15 bid bars for AUDUSD, NZDUSD, EURUSD, GBPUSD; the frozen register (`M03_FROZEN_REGISTER.md`, SHA-256 verified at run time) fixed the primary definition before any return was computed.

## Verdict: NOT SUPPORTED (adequately powered)
Fading first touches of round prices (endings 00/50) during New York hours lost 1.87 pips per event after cost (gross -0.42, cost 1.45), negative in both years; the excess over ordinary prices was -0.66 pips (95% CI -1.39 to 0.07). A cost-sized effect (MDE80 1.23 < cost 1.45 pips) would have been detected. No support for a tradable round-number bounce.

## 1. Research basis (Task 1)
Full texts read: Osler, *Currency Orders and Exchange-Rate Dynamics* (NY Fed SR 125, Mar 2001) and *Stop-Loss Orders and Price Cascades in Currency Markets* (SR 150, Jun 2002), saved in `research_downloads/`.
- **Documented:** 9,667 stop-loss/take-profit orders at one large dealing bank (Sep 1999 - Apr 2000); take-profit orders cluster AT round numbers (00 strongest, then 50), stop-loss orders just beyond; Reuters minute quotes, NY hours, 1996-98, three pairs; level "reached" within 0.01%; reversal frequency at round numbers 59.3% vs 54.8% at arbitrary numbers (USD/DEM), excess 15-minute move after crossing 0.061% vs 0.054%; significant for hours, not days; USD/GBP reversal not significant.
- **Assumptions needed with OHLC bars (not documented):** M15 bars instead of minute quotes; a fixed 1-pip tolerance; a causal rule for classifying touch/break/failed-break from the touch bar (the paper classifies using the price 15 minutes later); broker clock mapping NY 09:00-16:00 = broker 16:00-23:00; persistence of 1999-2000 order clustering into 2023-24 (untestable: no order data); the paper reports no trading costs and no pip-denominated directional edge, so **the expected comparable pip effect is UNKNOWN**.

## 2. Primary result (frozen definition)
TOUCH of a level (multiples of 50 pips) within +-1 pip, approached from the side of the prior bar close, no trade-through; broker 16:00-22:45; fade; entry next bar open; exit close of 8th bar; one stream per pair, non-overlapping; engine-v2 cost mechanics. Control = same procedure on non-round grids (offsets 14/26/39 pips).

| Item | Round (primary) | Control (3 non-round grids) |
|---|---|---|
| Events | 1811 (2023: 951, 2024: 860) | 5789 |
| Gross mean (pips) | -0.42 (95% CI -1.06 to 0.20; 99.5% -1.33 to 0.47) | 0.24 |
| Gross 2023 / 2024 | -0.68 / -0.14 | |
| Cost, base (pips) | 1.45 | |
| **Net mean, base cost** | **-1.87** (95% -2.51 to -1.25; 99.5% -2.78 to -0.99) | -1.22 |
| Net 2023 / 2024 | -2.12 / -1.60 | |
| Net, stressed cost | -3.60 | |
| Share of events with net > 0 | 44.3% | |
| **Excess gross (round - control)** | **-0.66** (95% -1.39 to 0.07; 99.5% -1.68 to 0.40) | |

Criteria: P1 (net > 0, CI99.5 lower bound > 0, positive in both years, >= 100 events a year) = **False**; P2 (excess > 0 with CI99.5 lower bound > 0) = **False**. Net movement is negative in both years and the net 99.5% interval excludes zero on the negative side.

### Dependence and independent event count
Events are clustered by calendar week (105 weeks) and bootstrapped in week blocks (4,000 resamples, seed 20261120). Design effect (cluster-robust variance / iid variance) = 0.86; because it is below 1 there is no evidence of positive within-week dependence, so the independent event count is capped at N (1811). Non-overlapping 8-bar holds were enforced per pair (skipped for overlap: {'overlap': 1519, 'window_gap': 106, 'ambiguous_prior': 0}). Four pairs share USD exposure, which the weekly blocks absorb; the pair-level splits below show the pairs do not agree (EURUSD negative, GBPUSD positive gross).

## 3. Distinguishing touches, genuine breaks and failed breaks (Task 3)
Pre-assigned directions, same costs/controls; descriptive only and not promoted.

| Class | Direction (pre-assigned) | Events | Gross | Net | Net 2023 / 2024 | Excess vs control (95% CI) |
|---|---|---|---|---|---|---|
| TOUCH | fade (primary) | 1811 | -0.42 | -1.87 | -2.12 / -1.60 | -0.66 (-1.39 to 0.07) |
| BREAK | continuation | 1417 | -0.09 | -1.48 | -0.64 / -2.64 | 0.16 (-0.79 to 1.14) |
| FAILED_BREAK | fade of the break | 888 | -1.84 | -3.22 | -3.57 / -2.68 | -1.86 (-3.45 to -0.37) |

- FAILED_BREAK shows a gross movement of -1.84 pips (95% CI -3.40 to -0.37) in the fade direction, i.e. after a failed break price tended to move in the direction of the break; its 99.5% interval includes zero (-3.99 to 0.20) and its excess over control -1.86 is not decision-bearing. **It must not be turned into a continuation strategy after the fact**; it would need its own pre-registration and would still lose to a cost of 1.38 pips unless the effect were larger.
- GAP_THROUGH (whole bar beyond a level) produced 0 events at both round and control levels in M15 data at this 50-pip spacing and 1-pip tolerance, so gap-over-level treatment cannot be assessed.

## 4. Power and the correction (Tasks 6-7)
**Why the phase-4 MDE detected only ~77%:** the formula assumed a known standard error and a normal critical value. The real test uses a cluster-robust SE estimated from ~105 weekly clusters (noisy) and, properly, a t(G-1) reference. The corrected MDE is found by simulation: the same test, planted effects, week-block resamples, bisection to the effect that reaches 80% (or 90%).

| Template | N | clusters | formula MDE80 | corrected MDE80 | ratio | power at formula MDE (z) | power at corrected (fresh resamples) | corrected MDE90 | cost-sized effect detectable? |
|---|---|---|---|---|---|---|---|---|---|
| M01L | 2036 | 105 | 2.773 | 2.895 | 1.044 | 0.786 | 0.811 | 3.241 | NO |
| M01E | 1036 | 105 | 4.346 | 4.483 | 1.031 | 0.794 | 0.807 | 5.053 | NO |
| M02 | 1036 | 105 | 2.073 | 2.075 | 1.001 | 0.804 | 0.788 | 2.33 | NO |
| M03 | 7698 | 105 | 0.936 | 0.941 | 1.005 | 0.814 | 0.803 | 1.049 | YES |
| M04 | 2068 | 105 | 2.213 | 2.264 | 1.023 | 0.8 | 0.806 | 2.525 | NO |
| M05 | 240 | 101 | 4.03 | 4.099 | 1.017 | 0.808 | 0.807 | 4.621 | NO |
| M06 | 88 | 22 | 14.925 | 15.584 | 1.044 | 0.837 | 0.788 | 17.374 | NO |
| M17 | 49709 | 105 | 0.25 | 0.253 | 1.013 | 0.813 | 0.807 | 0.282 | YES |
| M18 | 1096 | 105 | 1.283 | 1.301 | 1.015 | 0.784 | 0.781 | 1.498 | YES |
| M19 | 1736 | 105 | 1.084 | 1.108 | 1.023 | 0.796 | 0.8 | 1.249 | YES |
| M20 | 104 | 24 | 111.309 | 117.314 | 1.054 | 0.824 | 0.794 | 131.718 | NO |
| G250x16 | 2000 | 105 | 2.104 | 2.057 | 0.978 | 0.848 | 0.806 | 2.273 | NO |
| G250x8 | 2000 | 105 | 1.174 | 1.206 | 1.028 | 0.796 | 0.806 | 1.369 | YES |
| G100x8 | 800 | 105 | 1.866 | 1.868 | 1.001 | 0.82 | 0.803 | 2.091 | NO |
| G300x24 | 2400 | 105 | 2.13 | 2.167 | 1.017 | 0.786 | 0.785 | 2.447 | NO |
| G500x4 | 4000 | 105 | 0.553 | 0.55 | 0.995 | 0.823 | 0.802 | 0.611 | YES |
| G200x8 | 1600 | 105 | 1.287 | 1.312 | 1.02 | 0.805 | 0.808 | 1.468 | YES |
| M03_PRIMARY | 1811 | 105 | 1.209 | 1.233 | 1.019 | 0.79 | 0.791 | 1.388 | YES |

- Corrections are small (calibrated/formula ratios between 0.98 and 1.05; largest for the templates with only 22-24 monthly clusters: M06 and M20; a few ratios are slightly below 1, i.e. the formula was marginally conservative there). Monte-Carlo error of each power figure is about +-1.3 points, so the earlier 77% for the single M01L template was partly noise (fresh resamples give 0.786 at its formula MDE) and partly the systematic effect above. Calibrated MDEs achieve 78-81% on fresh resamples.
- **M03 primary:** corrected MDE80 = 1.233 pips (MDE90 1.388) for the gross-mean test at alpha 0.005; excess-over-control test MDE80 = 1.378 pips. Base cost = 1.453 pips. **The sample could detect a cost-sized effect, so the null result is informative, not a power failure.** The paper's own effect is UNKNOWN in pips, so no stronger statement about 'the expected effect' is possible; the observed gross (-0.42, 95% CI -1.06 to 0.20) is not consistent with any positive effect larger than about 0.20 pips, below cost.
- Distinction: **NOT DETECTABLE WITH AVAILABLE DATA** does not apply to M03 at cost size; it would apply to a hypothetical effect smaller than 1.2 pips (such an effect would be economically worthless at 1.45 pips of cost anyway).

## 5. Exploratory analyses (Task 8; all pre-listed, none selectable)
23 exploratory rows with a control comparison; at the 95% level 0 show a significantly positive excess (none) and 5 a significantly negative excess (E1_all, E3_reltol, E3_lvl00, E6_EURUSD, E6_up). With about 23 rows, roughly 0.6 per tail would be expected by chance alone. Rows with positive NET mean: none. Rows with gross CI95 lower bound > 0: none.

| ID | Subset | Events | Gross | Cost | Net | Excess (95% CI) |
|---|---|---|---|---|---|---|
| E1_all | all hours pooled | 5384 | -0.19 | 1.43 | -1.62 | -0.43 (-0.81 to -0.03) |
| E1_00-07 | session 00-07 Asia | 1581 | 0.10 | 1.45 | -1.35 | 0.00 (-0.55 to 0.57) |
| E1_08-14 | session 08-14 Europe | 1681 | -0.35 | 1.34 | -1.70 | -0.63 (-1.50 to 0.24) |
| E1_15-18 | session 15-18 overlap | 1158 | -0.51 | 1.34 | -1.84 | -0.83 (-2.02 to 0.33) |
| E1_19-23 | session 19-23 late | 964 | -0.00 | 1.64 | -1.65 | -0.30 (-1.01 to 0.39) |
| E2_vol_low | volatility tercile low (96-bar mean range 0.0-5.5 pips) | 603 | -0.65 | 1.53 | -2.18 | -0.75 (-1.66 to 0.11) |
| E2_vol_mid | volatility tercile mid (96-bar mean range 5.5-7.1 pips) | 604 | -0.02 | 1.43 | -1.45 | -0.22 (-1.49 to 1.07) |
| E2_vol_high | volatility tercile high (96-bar mean range 7.1-99.0 pips) | 604 | -0.60 | 1.40 | -2.00 | -1.01 (-2.71 to 0.75) |
| E3_tol0.5 | tolerance 0.5 pip | 1273 | -0.15 | 1.47 | -1.62 | -0.27 (-1.15 to 0.55) |
| E3_tol2.0 | tolerance 2.0 pip | 2395 | -0.13 | 1.46 | -1.59 | -0.30 (-0.99 to 0.36) |
| E3_reltol | Osler-style relative tolerance 0.01% of price (about 0.6-1.3 pips) | 1688 | -0.74 | 1.43 | -2.18 | -0.97 (-1.76 to -0.19) |
| E3_lvl00 | level class "00" only (spacing 100 pips) | 899 | -0.83 | 1.47 | -2.30 | -1.34 (-2.40 to -0.30) |
| E3_lvl50 | level class "50" only (spacing 100 pips, offset 50) | 932 | 0.05 | 1.43 | -1.38 | -0.47 (-1.68 to 0.72) |
| E4_gapwin | windows containing gaps included (raw prices) | 1848 | -0.46 | 1.46 | -1.92 | -0.68 (-1.40 to 0.04) |
| E5_overlap | overlapping holds allowed (not independent; events clustered) | 3330 | -0.23 | 1.50 | -1.73 | -0.45 (-1.06 to 0.15) |
| E6_AUDUSD | pair AUDUSD | 410 | -0.28 | 1.42 | -1.70 | -0.71 (-2.16 to 0.70) |
| E6_NZDUSD | pair NZDUSD | 398 | -0.48 | 1.99 | -2.48 | -0.82 (-2.10 to 0.48) |
| E6_EURUSD | pair EURUSD | 472 | -1.60 | 1.09 | -2.69 | -1.63 (-3.15 to -0.08) |
| E6_GBPUSD | pair GBPUSD | 531 | 0.57 | 1.40 | -0.83 | 0.39 (-1.41 to 2.22) |
| E6_2023 | year 2023 | 951 | -0.68 | 1.44 | -2.12 | -1.11 (-2.32 to 0.10) |
| E6_2024 | year 2024 | 860 | -0.14 | 1.46 | -1.60 | -0.15 (-0.95 to 0.65) |
| E6_up | approach from below (resistance, SELL) | 872 | -0.71 | 1.55 | -2.26 | -1.28 (-2.33 to -0.27) |
| E6_down | approach from above (support, BUY) | 939 | -0.15 | 1.36 | -1.51 | -0.03 (-0.93 to 0.92) |

Reading the exploratory results without picking winners:
- **Session hours:** gross is near zero in Asia hours (+0.10) and late hours (0.00) and negative in Europe (-0.35) and overlap (-0.51); no session beats cost; no session has a significantly positive excess.
- **Volatility:** the low-, mid- and high-volatility terciles all have net below -1.4 pips.
- **Price precision:** tolerances 0.5, 1 (primary) and 2 pips and the Osler-style 0.01% relative tolerance give gross between -0.74 and -0.13; level class 00 is worse (-0.83) than class 50 (+0.05), both below cost.
- **Gap treatment:** including windows that cross gaps changes little (-0.46); no GAP_THROUGH events exist.
- **Event overlap:** allowing overlapping holds gives 3,330 events with gross -0.23: the extra events are the same market episodes, not new independent information.
- **Pairs:** gross by pair AUD -0.28, NZD -0.48, EUR -1.60, GBP +0.57 (net -0.84 for GBP, 95% CI includes 0); the pairs disagree, so a pooled claim would be unsafe either way.
- **Years:** gross -0.68 (2023) and -0.14 (2024); both negative.

## 6. Significance versus usefulness
Even the most favourable exploratory cell (GBPUSD, gross +0.57, +0.05 for level class 50) is below modelled cost; statistical significance of any such cell would not make it economically useful. At 0.01 lot ($0.10 per pip) the primary loses about $0.19 per event.

## 7. Defect found and fixed (disclosed)
The first run used float pip arithmetic at the exact tolerance edge and produced 1806 round events; the independent re-implementation found 1811. The code now uses integer price points and matches the independent implementation exactly (1811 round, 5789 control events, identical event sets). The first-run outputs are preserved as `phase5_data/*run1*`. The primary conclusion did not change.

## 8. Limitations
- 2 years only, bid-only M15 bars, modelled costs; 15-minute classification of the paper cannot be reproduced; order data unavailable; the paper concerns 1996-2000. 2023 and 2024 were both seen in earlier phases, but this diagnostic was frozen before its outcomes were computed. No 2025-2026 data exist in this workspace.
