# M03 INDEPENDENT VERDICT

**Verdict (under the frozen rule): NOT SUPPORTED (adequately powered).**
This is a verdict about a diagnostic, not about a strategy. No M03 strategy was created, none is proposed, and nothing here is a profit claim.

## Why this verdict, in numbers (all from `M03_EVENT_RESULTS.csv`)
| Test | Result | Frozen criterion | Met? |
|---|---|---|---|
| Primary: fade first touches of 50-pip round prices, NY hours, 8 bars | 1,811 events (2023: 951, 2024: 860); gross -0.42 pips; cost 1.45; **net -1.87** (99.5% CI -2.78 to -0.99); net 2023 -2.12, 2024 -1.60; stressed net -3.60 | P1: net > 0 with CI lower bound > 0, both years, >= 100 events/yr | **No** (negative in both years; interval excludes zero on the negative side) |
| Specificity: round minus control (non-round grids) | excess -0.66 pips (95% CI -1.39 to +0.07; 99.5% CI -1.68 to +0.40) | P2: excess > 0 with CI99.5 lower bound > 0 | **No** (point estimate has the wrong sign) |
| Power (corrected, alpha 0.005) | MDE80 1.23 pips (mean test), 1.38 pips (excess test) vs base cost 1.45 | Cost-sized effect detectable? | **Yes**: the null is informative |

## Independent checks
1. **Independent re-implementation** (`code/m03_verify.py`, integer price points, own CSV parser, no shared code): 1,811 round and 5,789 control events, identical event sets, gross and net means equal to 1e-9. This check **caught a real defect** in my first implementation (float rounding at the exact +-1 pip boundary gave 1,806 events). Fixed; both runs are preserved (`phase5_data/*run1*`); the verdict is the same under either (run-1 net -1.86, excess -0.63).
2. **Freeze integrity:** the register's SHA-256 (`M03_FROZEN_REGISTER.sha256`) was verified by the code at run time, and the pre-freeze look at the data was limited to event counts.
3. **Dependence:** calendar-week block bootstrap (105 weeks, 4,000 resamples); design effect 0.88 (no positive dependence detected); 4 pairs pooled. Overlapping holds were removed per pair.
4. **Controls:** three non-round grids (offsets 14/26/39 pips) with the same hours, tolerance, overlap rule and costs; counts comparable (5,789 control events vs 1,811 x 3 grids = about 5,400).
5. **Power calculation corrected and re-verified:** calibrated MDEs reach 78-81% detection on fresh resamples (`phase5_data/power_corrected.csv`).

## What the evidence does and does not say
- **Does say:** in 2023-24 M15 bid data, fading first touches of round prices did not beat ordinary prices and lost about 1.9 pips per event after modelled cost. A gross effect as large as the cost would have been detected.
- **Does not say:** that Osler's order clustering does not exist. There are no order data here; her tests used minute quotes, a different era and a causal-look-ahead classification (15 minutes after the touch) that cannot be replicated with M15 bars. Her effects are excess movements relative to arbitrary levels (e.g. +0.007% in 15 minutes), not tradable directional pips, and her tests did not include costs.
- **Does not say anything about** breaks or failed breaks as strategies: those rows are descriptive. The failed-break class moved in the direction of the break by 1.8 pips on average (95% CI -3.4 to -0.3 in the fade direction; 99.5% interval includes 0). That is an exploratory observation, not a discovery: ~28 rows were examined, none of the 25 exploratory rows shows a significantly positive excess, while five show significantly negative ones (about 0.6 would be expected per tail by chance). That pattern, round-number fades doing somewhat worse than at ordinary prices, is itself exploratory and overlapping (the rows share events), so it carries no decision weight and cannot be turned into a strategy.
- **Statistical significance versus usefulness:** even the most favourable exploratory cells (GBPUSD gross +0.57; level class 50 gross +0.05) are below the 1.4 pip cost, so none would be useful even if real.

## Reclassification (research priority only)
M03 moves from Class B to **Class D (effect not above modelled cost; adequately powered null)**. No Class A hypothesis exists. Remaining Class B: M01 (fix windows) and M20 (monthly momentum, untestable here).

## Next most valuable distinct hypothesis and what it needs
- **Next: M01, the intraday W-pattern around the ECB and 4pm London fixes** (Krohn, Mueller & Whelan; Breedon & Ranaldo). It is the only remaining mechanism that is distinct, sourced with full text, testable with M15 bars, and quoted in pips (EUR about 2.95 pips after the London fix and 3.81 pips before the ECB fix, converted from annual %). It is not a new test; it is the same hypothesis the data could not resolve.
- **More HISTORICAL data is necessary before further implementation.** The corrected MDE80 for the fix legs is 2.90 pips (long leg) and 4.48 pips (short leg) with two years of events, i.e. about the size of the published effect, so a 2-year result cannot confirm or refute it. Scaling the standard error by sqrt(years) (assuming stationarity): about 7 years would bring MDE80 to roughly 1.55 (long leg) and 2.40 (short leg) pips, and about 12 years to roughly 1.18 and 1.83 pips. M15 bars for 2016-2022 would be enough for the 6-hour windows.
- **Broker bid/ask (spread) records are necessary before any implementation of anything with a gross edge below about 3 pips.** The published effect minus modelled cost is about 1.6 pips net; a cost error of +-0.5 pip changes that by a third, and costs here are assumptions (EUR 0.8, GBP 1.1 pips). Real spread history by time of day (and slippage) from the intended broker/funded-account provider is needed; ticks are not required for the 6-hour fix windows but would be for the minute-scale effects in Evans (2018) and for a faithful M03 replication.
- Without more history and real spreads, further implementation would only add trials without adding evidence.
