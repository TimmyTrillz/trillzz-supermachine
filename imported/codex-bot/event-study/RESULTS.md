# EUR/USD large-breakout exhaustion event study

**Verdict: reject for EA design.** Fading a large M15 breakout failed the prespecified 30-minute profitability and robustness gates. Eligible opportunities were frequent enough. November 2026 onward remains sealed.

The rule was frozen and hashed before the tick run. An event is a 10–18 pip directional M15 candle closing at least one pip beyond the previous hour's price range, with a body at least 70% of the bar's range. The forecast fades the breakout. The control uses a 5–under-10-pip candle with the same direction and other screening rules, matched on quarter, session, clock time, prior range and breakout overshoot. See [PROTOCOL.md](PROTOCOL.md) for all thresholds and tie-breaks.

## Fixed-horizon outcomes

Means are signed pips in the forecast direction, so positive is favorable. MFE and MAE are median maximum favorable and adverse executable excursions, measured through the specified exit. Price return includes the observed bid/ask spread and precedes modeled commission and the execution-stress surcharge.

| Cost case | Minutes | Event midpoint | Event price | Event net | Control net | Paired net difference | Event MFE / MAE | Control MFE / MAE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Baseline | 15 | +0.46 | +0.18 | -1.22 | -1.19 | -0.03 | 4.55 / 3.70 | 3.50 / 3.25 |
| Baseline | **30** | **-0.23** | **-0.49** | **-1.89** | **+0.04** | **-1.93** | 5.00 / 5.60 | 5.35 / 4.15 |
| Baseline | 60 | +0.66 | +0.37 | -1.03 | +0.48 | -1.50 | 7.15 / 8.20 | 6.90 / 5.55 |
| Stress | 15 | +0.10 | -0.08 | -2.57 | -2.07 | -0.50 | 4.55 / 3.75 | 3.70 / 2.95 |
| Stress | **30** | **-0.47** | **-0.63** | **-3.12** | **-1.09** | **-2.03** | 5.00 / 5.65 | 5.85 / 3.90 |
| Stress | 60 | +0.38 | +0.19 | -2.29 | -0.83 | -1.46 | 6.85 / 8.55 | 6.90 / 5.40 |

At 30 minutes, stressed event net had a 95% quarter-bootstrap interval of **-5.13 to -1.25 pips** across 15 quarter clusters. The paired difference interval was **-4.91 to +0.89 pips**, so its negative point estimate leaves the difference from controls uncertain. Across all first events, including unmatched dates, 30-minute net averaged **-1.11 pips baseline** and **-2.04 pips stressed**.

## Year and session at 30 minutes

| Slice | Baseline event net | Baseline paired difference | Stressed pairs | Stressed event net | Stressed paired difference |
|---|---:|---:|---:|---:|---:|
| 2023 | -2.59 | +0.03 | 23 | -3.63 | +0.03 |
| 2024 | -4.82 | -6.32 | 24 | -5.93 | -6.32 |
| 2025 | -0.43 | -1.89 | 16 | -1.29 | -2.32 |
| 2026 through October | +1.33 | +1.99 | 15 | +0.23 | +1.97 |
| London morning | -2.62 | -2.88 | 35 | -4.14 | -3.07 |
| London–New York overlap | -1.26 | -1.11 | 43 | -2.29 | -1.19 |

Stressed net was positive in one of four calendar years. The positive 2026 slice contained 15 matched pairs and remains development evidence.

## Frequency, matches and dependence

| Year | Baseline eligible | Baseline first/day | Baseline matched | Stress eligible | Stress first/day | Stress matched |
|---|---:|---:|---:|---:|---:|---:|
| 2023 | 158 | 121 | 23 | 158 | 121 | 23 |
| 2024 | 95 | 77 | 24 | 95 | 77 | 24 |
| 2025 | 113 | 89 | 26 | 69 | 63 | 16 |
| 2026 through October | 83 | 65 | 15 | 83 | 65 | 15 |
| Total | 449 | 352 | 88 | 405 | 326 | 78 |

The stressed first-event pace was **85.11 per year**, equivalent to **about 1.17 years for 100 opportunities** at the observed rate. The estimate refers to eligible event observations, before any future EA or stricter risk limits. Only 78 of 326 stressed first events matched, so collecting 100 comparable matched pairs at that separate rate would take approximately 4.9 years.

The raw event stream contained 32 baseline and 26 stressed adjacent same-day pairs whose 60-minute windows overlapped. The main analysis uses one first event per date and one unique control per non-event date in each scenario. Excluding dates with any eligible event is a retrospective matching choice that can select quieter control days. The same entry contributes three related horizons. The analysis resamples same-quarter groups together. Matching left 264 baseline and 248 stressed first events unmatched. The stressed pairs differed by an average of 2.54 pips in prior range width, 1.28 pips in breakout overshoot and 10.77 minutes in clock time. The matched estimate describes a restricted subset, and nearby dates can still share market conditions.

## Source and decision

The study read **61,501,148 MetaQuotes-Demo ticks** across 994 nonempty sessions. The existing retrospective high-impact news proxy was applied to the common observation window. Actual FundedNext execution and calendar treatment remain unverified. The 1.4-pip baseline commission represents $14 per standard lot round trip. Stress used the stricter 0.8-pip entry spread cap, another 0.5 pip per side and half the entry spread. The two cost cases can contain different eligible dates and fills. [MT5 historical tick interface](https://www.mql5.com/en/docs/python_metatrader5/mt5copyticksrange_py) · [FundedNext instrument conditions](https://fundednext.com/general-rules/cfds/symbols-and-conditions)

The frequency and minimum-quarter gates cleared. The net, paired improvement, confidence-bound and year-repeatability gates failed. No EA or challenge simulation was warranted. The original $12.50 planned risk and Stellar Lite gates remain the reference for later builds.

[Reproduce](README.md) · [Next copy-paste prompt](NEXT-PROMPT.md)
