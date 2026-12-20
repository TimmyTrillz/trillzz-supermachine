# SUPERMACHINE timely capacity map

Treasury auction demand and Tokyo settlement are closed. Their $266.80 and $29.39 figures were optimistic capacity bounds. The five auction windows that first supplied an exit quote about an hour late must be reported separately from the five timely windows. The router retains pending exits. No unknown path between quotes is certified as a fill or observed equity path.

## Fixed development design

Use two development-only blocks, October–November 2021 and March–April 2022. Use identical settings and separate denominators. Exclude the November 25 holiday and November 26 shortened U.S. session in 2021, and April 15 in 2022. Use AUD/USD, NZD/USD, USD/JPY, USD/CHF, USD/CAD and USD/MXN, the lower-cost eligible cohort from the existing cost map. January–February and July–August 2022 remain sealed.

The fixed UTC slot starts are 07:10, 10:20 and 13:30. Test 45- and 120-minute same-day horizons as separate cells. The three starts do not overlap at either horizon. Each cell gets one shared account across pairs and at most one simultaneous position. Report portfolios across the three disjoint starts separately for each horizon. The horizons are alternatives, never additive. Use the first positive-spread quote at 100 ms to 30 seconds after the decision and a positive-spread mark within the preceding minute. A path is timely only if its first timed-exit quote is at least 100 ms and at most 30 seconds after the scheduled exit, and no gap between recorded executable observations during the holding window exceeds 60 seconds. Incomplete paths remain excluded from the timely estimate even if a later exit is available.

Require the modeled executable minimum lot, one position, $1,000 notional and $12.50 all-in planned stop risk. For non-USD bases use the larger of the entry ask and the stressed fill to compute USD notional. Use a protective stop 40 basis points of the decision midpoint from the decision ask or bid, rounded away in ticks. Stress includes the existing gap allowance and adverse price and USD conversion, two adverse ticks per side, and $8 per lot per side. These same-day windows finish before the modeled financing cutoff. The $50 daily pause and $4,850 equity floor stay in the router. Positive-only hindsight selection makes them nonbinding in the capacity arithmetic.

At each allowed start, a hindsight selector can choose one eligible pair and side, then its most favorable later liquidation before the stop or scheduled exit. Include the scheduled close observation, and never credit a quote beyond the first stop trigger. Allow skipping a loss. These are deliberately favorable opportunity bounds, not strategy fills or profits. Do not add overlapping pair opportunities. Count a usable slot even if its best observed movement produced zero net. For interval estimates and prediction admission, a cell needs room beyond $400 in **both** development blocks under the joint stress below.

## Metrics and sensitivities

Report admissible slots/week, required net per slot for $400 over 252 weekdays, favorable net normalized to 252 weekdays, and the fraction of favorable net a real signal would have to capture. Separately apply the following sensitivities.

- Miss the best 20% of admissible slots, rounded up.
- Deduct another $0.25 per retained opportunity, with optional skips.
- Remove the three best UTC sessions, grouping across the three starts for portfolio rows.
- Apply all three in that order of selection constraints, removing the top sessions, then missed slots, then deducting costs.

Report contribution by winning pair and calendar month, and the ceiling without the leading pair or month. Flag concentration when a single pair or month contributes more than half of the base capacity. These reports describe the observed sample. If a **single cell** has headroom in both blocks under joint stress, freeze one distinct causal signal and matched same-time controls before scoring. Otherwise stop at the capacity finding. The modeled grid, quote delivery and costs do not verify a FundedNext account.
