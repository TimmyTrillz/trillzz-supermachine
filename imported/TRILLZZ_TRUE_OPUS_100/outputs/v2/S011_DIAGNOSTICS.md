# S011 post-hoc diagnostics (EXPLORATORY: run after the pre-registered decision; cannot change it)

Generated 2026-11-20T09:44:52Z by `src/s011_diagnostics.py`, engine v2.0.

## 1. Per-event results (BASE, 0.01 lot each pair)

| FOMC day | AUD $ | EUR $ | GBP $ | NZD $ | Day total $ | Day mean gross pips | Exits |
|---|---|---|---|---|---|---|---|
| 2023-02-01 | 1.54 | 5.38 | -1.82 | 0.57 | 5.67 | 16.4 | TIME |
| 2023-03-22 | 0.27 | 2.19 | 2.01 | 1.15 | 5.62 | 16.2 | TIME |
| 2023-05-03 | 1.52 | 4.62 | 8.48 | 3.25 | 17.87 | 46.8 | TIME |
| 2023-06-14 | 5.08 | 6.40 | 6.91 | 6.90 | 25.29 | 65.3 | TIME |
| 2023-07-26 | -5.31 | -0.03 | -0.73 | -2.55 | -8.62 | -19.4 | TIME |
| 2023-09-20 | 4.76 | 4.68 | 1.24 | 4.15 | 14.83 | 39.2 | TIME |
| 2023-11-01 | 1.96 | -4.76 | -3.79 | 2.27 | -4.32 | -8.7 | TIME |
| 2023-12-13 | 1.35 | -1.04 | -5.59 | -1.56 | -6.84 | -15.0 | TIME |
| 2024-01-31 | -0.67 | 0.07 | 1.88 | 0.26 | 1.54 | 6.0 | TIME |
| 2024-03-20 | 1.18 | 0.88 | 0.90 | -0.50 | 2.46 | 8.2 | TIME |
| 2024-05-01 | 1.18 | 0.59 | -0.69 | 0.55 | 1.63 | 6.2 | TIME |
| 2024-06-12 | 9.00 | 10.53 | 9.59 | 7.11 | 36.23 | 92.6 | TARGET,TIME |
| 2024-07-31 | -4.30 | 0.00 | 0.07 | 4.12 | -0.11 | 1.6 | STOP,TIME |
| 2024-09-18 | 0.85 | 0.91 | 4.78 | 2.22 | 8.76 | 24.0 | TIME |
| 2024-11-07 | 10.33 | 6.74 | 8.97 | 9.23 | 35.27 | 89.5 | TARGET,TIME |
| 2024-12-18 | -3.54 | -0.73 | -0.22 | -3.68 | -8.17 | -18.3 | TIME |

- Events: 16; positive days: 11/16; day-level mean $7.94; **day-level t-stat 2.22** (n = 16 independent days, vs the trade-level t that treats 64 correlated trades as independent)
- 2023: 49.50 $ ; 2024: 77.61 $

## 2. Leave-one-event-out (BASE net $, all 2023-24)

Minimum after dropping any single event: $90.88 (dropping 2024-06-12); after dropping the best TWO events: $55.61; best THREE: $30.32

## 3. Placebo tests (same rule, non-FOMC days)

| Sample | Days | Trades | BASE net $ | BASE $/day | Day-level t | Positive days % | ZERO mean gross pips |
|---|---|---|---|---|---|---|---|
| FOMC days (actual) | 16 | 64 | 127.11 | 7.944 | 2.22 | 69 | 21.91 |
| All non-FOMC Tue/Wed/Thu | 294 | 1176 | -531.27 | -1.807 | -2.10 | 43 | -2.48 |
| Same weekday 1 week before FOMC | 16 | 64 | -62.30 | -3.894 | -1.30 | 50 | -7.69 |

- Permutation: the actual 16-event total ($127.11) ranks at the **99.8th percentile** of 5,000 random 16-day draws from non-FOMC Tue-Thu days (p99 $105.02, max $161.22). One-sided p ~ 0.0018.

## Caveats

- 16 events. A handful of dovish or USD-negative days can dominate; see the leave-out rows.
- The 2023-24 FOMC dates are a known, fixed set; the test is only as good as the assumption that nothing else systematically happened on those days (e.g. pre-FOMC positioning is part of the mechanism).
- These diagnostics were designed after seeing the pre-registered result. They are robustness checks, not new evidence of profitability, and nothing here is a holdout test.
