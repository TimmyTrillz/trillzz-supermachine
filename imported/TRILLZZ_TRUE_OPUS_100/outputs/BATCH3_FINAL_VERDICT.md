# Batch 3 final verdict: S017 liquidity-stress reversal

Model: claude-opus-5-5. Register frozen and sealed 2026-11-20T11:23:04Z; event study run 11:23:08Z. Engine v5
(v4 clock exits + swaps). 2023-2024 development data only; 2025-2026 untouched.

# VERDICT: **REJECTED**

All five pre-registered diagnostic gates fail. No strategy was implemented and no parameter was changed after seeing
results.

| Gate | Requirement | Result | Pass |
|---|---|---|---|
| D1 sample | >= 20 independent events, >= 8 each year | **10** (2023: 4, 2024: 6) | NO |
| D2 direction | Mean gross 3-day reversal > 0 in both years | 2023 **-27.1** pips, 2024 **-4.6** pips | NO |
| D3 incremental | Event minus 5 matched controls, month-block 95% CI lower > 0 | mean **-8.5** pips, CI [-37.3, +25.7], P(<=0) = 0.70 | NO |
| D4 alternatives | Beat RV benchmark AND large-move benchmark AND positive regression coefficient | shock -13.6 vs RV +3.8 vs large-move +27.2; regression shock coef +0.5 pips, CI [-33.3, +27.6] | NO |
| D5 economics | Mean gross >= 2 x mean all-in cost | gross -13.6 vs cost 4.3 pips | NO |

## What happened, in plain terms
- After the 10 cross-pair "stress" days, AUDUSD did **not** reverse its stress-day move on average. It tended to keep
  going: mean -13.6 pips gross in reversal terms, -17.9 pips after BASE costs and swaps, **-$17.94 in total** at
  0.01 lot.
- Against matched ordinary days (similar move size, prior trend, volatility, weekday), the stress days were no
  better: -8.5 pips on average, with an interval spanning -37 to +26 pips. Nothing is distinguishable from noise.
- **Alternative explanations:**
  - **Volatility clustering:** high-realised-volatility days (benchmark) reversed slightly (+3.8 pips gross,
    -0.7 net). They are not the same days as CS-proxy stress (correlation 0.52), and neither shows a usable effect.
  - **Mechanical reversal after large moves:** large AUD-move days reversed +27.2 pips on average. This comes entirely
    from 2024 (+54.6, n = 6) with 2023 negative (-5.6, n = 5). In the pooled regression, reversal scales with the size
    of the day's move (+6.3 pips per ATR), not with the stress proxy. That benchmark finding is **not** a
    pre-registered hypothesis, rests on 11 events and must not be turned into a strategy from this data.
  - **Trend/momentum:** controlled by matching and regression; the aligned prior-5-day return coefficient is about 0.
  - **Common USD exposure:** the USD-neutral residual reversal is also negative (-12.2 bps), so the result is not an
    artefact of dollar moves.
  - **Lag placebo** (5 days later): -8.6 pips, also negative; no special post-stress window.
- **Sensitivity** (descriptive only): thresholds 1.5 (18 events, -20.2 pips) and 2.5 (6 events, -28.5 pips) and
  broker-spread stress (10 events, -8.1 pips) all point the same way.

## Why this does not prove the literature wrong
- Our stress measure is a **proxy**. On bid-only bars, Corwin-Schultz cannot measure a bid-ask spread, and nothing
  here observes depth or dealer withdrawal. The test asked whether this proxy predicts reversals, not whether real
  liquidity withdrawal does.
- Nagel's evidence is from equities. Mancini et al. established FX liquidity commonality and priced liquidity risk in
  2007-09, not a tradable reversal rule.
- 2023-24 contained few genuine liquidity crises. Around the August 2024 carry unwind, the 2024-07-31 event reversed
  (+49.4 pips), but 2024-08-05 itself was skipped by the pre-registered no-overlap rule (a position was already
  open), and the 2024-08-06 event continued rather than reversed (-52.9 pips).

## Economic realism
- **Within constraints:** one AUDUSD 0.01-lot position ($641-$669 notional < $1,000), stop risk $6.40-$11.80 (<
  $12.50), floating drawdown at most -$12.26.
- **Not viable:** about 5 trades a year cannot serve a $5,000 funded account even with a real edge, and there is no
  edge.
- **Costs:** 3.0-5.7 pips per event including 2-5 nights of conservative swap. Costs are not the reason for failure;
  the gross effect is negative.

## Statistical reliability
The sample is too small for reliable inference (10 events, 9 calendar months). Every interval is wide and includes
zero, and the point estimates are on the wrong side. The project now has 37 registered configurations at BASE
(36 + S017), with a Bonferroni |t| threshold of about 3.2. Nothing in batch 3 approaches it.

## Preserved
Register, pre-freeze count check, event-level CSVs, control comparisons, complete results, code and tests. S011 and
engines v1-v4 are unchanged.
