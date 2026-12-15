# M85 (QS08-C1 USDJPY H4 inside-bar breakout, original frozen rules): FAIL, closed

2026-12-15, claude-opus-5-5, sealed f3fa76da, run once. `src/m85_run.py`, `result.json`, tests `tests/test_m85.py`.

| 0.01 lot | Trades | Net | PF | Mean R (lower 95%) | Years + |
|---|---|---|---|---|---|
| 2010-2020 FN costs (decides) | 424 | **-$129** | 0.88 | -0.114 (-0.208) | 4/11 |
| 2010-2020 stress | 455 | -$243 | 0.79 | -0.182 | 2/11 |
| 2021-2024 FN (information) | 166 | -$21 | 0.95 | +0.019 | 1/4 |

- 3 of 4 original gates fail. Only the sample-size gate passes.
- The earlier QS08 profit was 2024 only (+$51 here). The engine shows the same loss in 2021-22 and gain in 2024.
- The spec's news veto could not be applied.
