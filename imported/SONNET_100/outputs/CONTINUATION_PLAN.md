# CONTINUATION PLAN (proposal only - nothing below is implemented; do not start until the quality-gate files are accepted)

## Lessons from S001-S020 that change the method
1. **Costs dominate.** Round-trip modelled cost is ~1.0-1.8 pips; the average M15 range is 4-15 pips. Every strategy whose per-trade edge is a fraction of a pip (S008, S017, S004) loses mainly to costs. Prefer ideas whose mechanism predicts a move **well above 3-4 pips** or that trade far less often.
2. **Diagnose before you strategise.** For each next hypothesis first run an *unconditional diagnostic* (mean forward return after the conditioning event, by 2023 vs 2024, with a bootstrap CI and cost line) and only write a strategy if the diagnostic exceeds modelled cost in 2023 **and** the sign repeats in 2024. This replaces trying 4-6 parameter variants of an unproven idea.
3. **Count trials by cluster.** Variants of one cluster are one hypothesis. Plan: <=3 pre-declared variants per idea; report Bonferroni with both raw (89 so far) and effective (11 clusters) denominators.
4. **Mechanism fixes the time window.** Where a paper names a time (fix, local trading hours), the window comes from the paper, not from tuning.
5. **Timezone calibration first.** Establish the broker-time position of the 16:00-London fix empirically (volatility spike location) before any fix strategy; otherwise results are uninterpretable.
6. Rolling re-selection in 2024 (not just frozen-from-2023) once any candidate looks positive; keep 2023-only selection for the first screen.

## Next 10 hypotheses (priority = scientific credibility x data availability x execution feasibility)
| Rank | Registry ID | Hypothesis | Evidence | Class | Data here? | Feasibility notes | What would falsify it |
|---|---|---|---|---|---|---|---|
| 1 | S003-refine (new ID) | **Fix-window event study**: measure the average return profile 16:00-20:00 broker around the 16:00-London fix per pair; locate the fix empirically; trade the reversal only if the mean exceeds modelled cost | R03, R15 (volatility + negative serial correlation around the fix) | B | M15 bars (timing partly resolvable); tick data would be better | Needs event study first; S003 already failed as a rule, so this tests *whether the premise holds at M15 at all* | No significant mean reversal after the fix in either year; spike not located at the assumed bar |
| 2 | S048 | **Pre-fix drift**: USD flow into the fix (same events, earlier window) | R03 | B | M15 | Same calibration as #1; low trade count (one per day) | Pre-fix mean return not different from zero / below cost |
| 3 | S039 | **Local-hours depreciation**: EUR/GBP weaken in London hours, AUD/NZD weaken in Asia-Pacific hours | R10 (order-flow and returns by local hours; single market maker, ~2005-07) | B/C | M15 + broker-hour mapping | Expect small drift vs 1+ pip cost; diagnostic first | Slot-mean drift ≈ 0 or reversed in 2024 |
| 4 | S052 | **Cost-aware timing filter**: trade only in hours where expected range/cost ratio is highest (liquid overlap) | R01 (volatility higher when spreads tighter), R09 | C/D | M15 range, tick_volume | An *overlay* that lowers cost per unit of movement; tests whether any earlier candidate improves when restricted to the overlap hours | Restricting to the overlap hours does not improve expectancy per trade vs all hours |
| 5 | S021 | **Variance-ratio regime gate**: only trade mean reversion when 1-day VR<1, trend when VR>1 | R07 (equities, weekly) | C | Yes | Pure regime test on 4 pairs; tests R07 transfer | VR does not predict next-day return sign or the sign of S002/S009-type trades |
| 6 | S081 | **Volume-spike exhaustion fade** using tick_volume spikes (activity proxy, NOT order flow) | R11 (liquidity-driven reversal), R15 (reversal around high-activity fix) | C | Yes | Explicitly an *unvalidated proxy* of flow; distinct from S007 because it conditions on volume | Reversal after top-1% volume bars is not larger than after similar-range low-volume bars |
| 7 | S028 | **False-break reversal** of prior-day high/low (stop-run) | none (hypothesis) | F | Yes | Label as hypothesis; complements failed S019 breakout direction (tests the opposite) | No reversal edge after cost |
| 8 | S025 | **Day-open reversal**: previous-day move partially reverses after the NY-close day start | none (hypothesis) | F | Yes | Low trade count; note S001 (continuation) lost money, so a reversal is the logical counter-test | No reversal after cost; S001-style continuation not shown either |
| 9 | S035 | **EUR/GBP relative value**: spread of normalised returns mean-reverts (cross-pair, two legs) | none (stat-arb hypothesis) | F | Yes | Two-leg cost; test cointegration/half-life first | No stationary spread or half-life longer than hold limit |
| 10 | S046/S047 (UNVALIDATED proxy) | **Month-end / turn-of-month USD seasonality** | R14 (needs equity-return data which is MISSING); calendar-only version is unvalidated | C | Calendar only | ~24 events per year per pair: sample too small to confirm; mark as low priority | Sample far below minimum credible size |

## Deliberately excluded (data missing, see DATA_REQUIREMENTS.md)
Carry (S090, S097), macro-release reaction (S091-S093), COT (S096), order flow (S094), options (S095), tick microstructure (S099), news NLP (S100).

## Process gates before any further implementation
- [ ] Quality-gate files accepted (QUALITY_AUDIT.md et al.).
- [ ] Event-study harness (`code/diagnostics.py`) written and unit-tested on synthetic data with a planted effect.
- [ ] Broker timezone calibration documented.
- [ ] Trial plan (<=3 variants/idea) written before running.
- [ ] Update TRIAL_LEDGER with cluster id column; report raw and effective Bonferroni.
