# M30-LONG gate: PASS (2026-11-27). First gate pass in the True Opus project

- **Seals:** preregistration 3709a3ce and amendment RA1 4e7554f3 (EUR from 1999 only, because FRED DEXGEUS
  returns 404). Both were sealed before computing.
- **Script:** `src/m30_long_gate.py`. **Numbers:** `m30_long_gate.json`. **No signal was combined with a future
  return.**

| Check | Needed | Got | Result |
|---|---|---|---|
| P1 power: required per-trade Sharpe | <= 0.150 | **0.117** (0.080 detection + 0.037 cost) | PASS |
| P2 sample: independent trades | >= 300 | 2,303 | PASS |
| P3 Sleeve C: stop hit by noise within a week | median <= 25% | about 0.05% | PASS |

- **Sample:** trades from 1992-07 to 2024-12 (156 reports of history needed first). That is 1,695 weeks and 3,738
  pair-weeks. Weekly moves across pairs correlate at 0.42.
- **Versus M30 (2010-2024):** S_req fell from 0.157 to 0.117, as predicted, because there is more than twice the
  history.

## What a PASS means
- **It does not mean the strategy makes money.** It means 32 years of data is enough to **tell a realistic edge
  apart from luck**, after costs.
- **The real test is the sealed replay.** All four must hold:
  - W1: net > 0;
  - W2: beats 95% of 1,000 random-direction twins;
  - W3: at least two-thirds of years positive;
  - W4: 2010-2024 also positive.
- **The replay runs only after the owner says so in chat.**

## Replay result (2026-11-27, run once): NOT A WIN
| | |
|---|---|
| Net after costs (1992-2024) | **-$2,157** |
| Before costs | **-$544**, i.e. no edge even before fees |
| Costs | $1,613 |
| Beat random-direction twins | 25.5% (95% needed; p = 0.745) |
| Positive years | 14 of 32 (22 needed) |
| 2010-2024 | -$298 |

- W1-W4 all fail. **M30 is closed for good.**
- Its gross result is not significant in either direction, so a "follow the crowd" reversal is **not** a new idea. It
  would be post-hoc and, after costs, it loses as well.
