# Gate M30-COT result: FAIL (power, narrow), 2026-11-26

- The preregistration was sealed (66637ea9) before any count was made.
- Script: `src/m30_cot_gate.py`. Loader: `src/fxlab/cot.py`. Numbers: `m30_cot_gate.json`.
- No signal was combined with a future return. No replay was run.

| Check | Needed | Got | Result |
|---|---|---|---|
| P1 power: required per-trade Sharpe | <= 0.150 | **0.157** (0.118 detection + 0.039 cost) | **FAIL** |
| P2 sample: independent trades | >= 300 | 1,031 | pass |
| P3 Sleeve C: chance of a noise stop in a week | <= 25% | about 0% (median) | pass |

## Reading
- This is the closest any TRILLZZ idea has come to the bar: it missed by 0.007.
  - The weekly horizon worked as hoped: costs are only 3.9% of a week's move, and 1,711 pair-trades (about 1,031
    independent) give real statistical power.
  - The rule fails as written and is **not** rescued. Dropping the high-swap AUD and NZD after seeing their costs, or
    changing the z threshold, would be post-hoc tuning.
- **Even a pass would have demanded a lot.** A per-trade Sharpe of 0.15 on a weekly trade is about 1.0 a year on a
  near-continuous book. That is far above what positioning studies typically report. Hence a FAIL here is the
  expected outcome for a realistic effect, not bad luck.

## Consequence
M30 is closed at the weekly horizon on this data. Including the cross-project count (70 tests) does not change it
(S_req 0.164).
