# FX strategy factory F1 result (2026-11-27): NO CANDIDATE

- Sealed 8f6427d3; settings file c288fe2c (177 settings). Engine `src/fx_factory.py`. Synthetic tests
  `tests/test_fx_factory.py` pass 3/3: no look-ahead, costs and swaps exact, random-twin z matches 3,000 simulations.
- **Training 1985-2009 (all 177):**

| Type | Settings | Profitable after costs | Passed z >= 3.448 |
|---|---|---|---|
| MA crossover | 66 | 66 | 0 (best 3.44) |
| Channel breakout | 15 | 15 | 6 |
| Trend momentum | 24 | 24 | 2 |
| Mean reversion | 72 | 2 | 0 |

- **8 settings passed all training rules; the top 5 by z were kept** (all 100-day channel breakouts: F076-F080).
- **Validation 2010-2024, run once:**

| ID | 1985-2009 | 2010-2024 | Positive years | 2018-2024 |
|---|---|---|---|---|
| F076 | +$2,804 | -$1,247 | 3/15 | -$702 |
| F077 | +$2,703 | -$1,155 | 4/15 | -$687 |
| F078 | +$2,851 | -$1,148 | 3/15 | -$640 |
| F079 | +$3,199 | -$1,782 | 2/15 | -$1,075 |
| F080 | +$3,059 | -$1,464 | 2/15 | -$922 |

- **All fail V1-V4. No candidate.** The factory is closed as sealed: nothing is re-run with other settings.
- **Reading:** classic FX trend-following worked strongly from 1985 to 2009, then broke down after 2009. That matches
  the widely reported decay of currency trend returns, and the earlier S-MT tests on 2011-2024. Mean reversion on
  daily closes lost money in training as well.
