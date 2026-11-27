# M62 equity-index turn-of-month gate: FAIL (2026-11-27)

- Sealed 4eee8d1e before any number was computed. Script: `src/m62_tom_gate.py`. Numbers: `m62_tom_gate.json`.
- **No window mean or profit was computed.** No replay was run.

| Check | Needed | Got | Result |
|---|---|---|---|
| P1: required per-window Sharpe | <= 0.15 | **0.380** (0.346 detection + 0.034 cost) | FAIL |
| P2: within the literature upper bound | <= 0.25 | 0.380 | FAIL |
| P3: minimum lot fits $187.50 risk | all 3 indices | DE40 minimum lot (1.0) risks about $954 | FAIL |

## Why
- **Indices move together:** the three indices correlate at 0.82, so 3 indices count as about 1.14 independent bets.
- **Few windows:** there are 107 tradable windows (2016-01 to 2024-11), giving about 122 independent trades.
  Clearing the 0.15 bar would need about 79 years of monthly windows.
- **Data limitation found:** before mid-2016 the demo stores only one bar per day (stamped 00:00) for the indices, so
  no 10:00 entry exists.
  - Even counting all of 2012-09 onward (147 windows), S_req would be about 0.33, which still fails.
  - The same limitation means index trades in S-MT1, S-MT2 and S-MT3 could only start in 2016. Those results stand
    as reported.
- **Costs are not the problem:** they are only 3.4% of a window's move, including real overnight fees.

## Consequence
M62 is closed on this data. A replay would only be an owner override, labelled as such.
