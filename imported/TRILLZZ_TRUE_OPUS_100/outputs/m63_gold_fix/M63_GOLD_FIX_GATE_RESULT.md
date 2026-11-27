# M63 gold PM-fix reversal gate: FAIL (2026-11-27)

- Sealed 39422525 before computing. Script: `src/m63_gold_fix_gate.py`. **No returns were computed** and the
  run-up direction was never paired with a move.

| Check | Needed | Got | Result |
|---|---|---|---|
| P1: required per-trade Sharpe | <= 0.150 | **0.168** (0.078 detection + 0.090 cost) | FAIL |
| P2: trades | >= 300 | 2,434 days (2015-2024) | pass |
| P3: 0.01 lot fits the $187.50 risk | yes | about $20 at the median stop (typical size 0.09 lot) | pass |

- **Stress costs** ($0.60 spread): S_req 0.200.
- **Why it failed:**
  - The afternoon window (15:15 to 20:45 London) moves about **$7.66/oz** on a typical day.
  - Costs of $0.69/oz are **9% of that**, too much for a one-trade-a-day edge to be provable with 10 years.
  - About **16 years** of post-2015 data would be needed. Data before 2015 is from the old telephone fix and a
    different server clock, so it is not the same market.
- **M63 is closed on this data.** No variants (different times, filters or holds) are created from this result.
