# Rerun of B's stock batches with Monday / post-holiday opens restored (thread C, 2026-12-12)
Code: B's higher-risk/code copied to the C container, with ok_week returning True for US13 contexts (run_b6, run_b8, run_b10 ICtx subclasses) and the week-open term removed in pairs12b; k3run and e13 already used gc9.SCtx. Each batch's own prereg costs and periods (US13: D 2015-21, V 2022-24). Outputs: results/b_rerun_monday_fix/ (ledgers base + stress, RERUN_SUMMARY.csv).
| Batch | Variants | D-passers | Validated | Median D R | Median V R |
|---|---|---|---|---|---|
| B6 US13 I2-I5 | 70 | 0 | 0 | -0.067 | -0.063 |
| B8 US13 J1-J4 | 60 | 6 (all J3 follow) | 0 | -0.069 | -0.051 |
| B10 K1/K2 | 24 | 0 | 0 | -0.120 | -0.097 |
| B11 K3 | 12 | 0 | 0 | about -0.18 (all) | - |
| B12 stock pairs (dollar-neutral) | 192 | 0 | 0 | -0.304 | -0.143 |
| B13 macro events | 18 | 0 | 0 | -0.133 | -0.075 |
- B8 J3 follow D-passers: g1.0 R30 2R target is the best (D +0.104 R t 2.28; V +0.112 R t 1.95, stress +0.07, n 159). It still fails BH. The g1.5 versions turn negative in V.
- B13 pre-FOMC drift (E1 prev19) unchanged: D +0.05 R (t 1.5), V +0.10 R (t 2.45). Only 8 events a year.
- B15 not rerun: c15.py was not in the shared code folder at the time.
- Verdict: restoring the dropped days changes no conclusion. No stock batch validates.

## B15 (US13 calendar: month-end, first day of month, OPEX), rerun with Mondays restored
16 variants, 1 D-passer (OPEX full-day short: D +0.044 R t 2.65; V +0.010 R t 0.42, stress -0.026), 0 validated.
Medians D -0.054 R, V -0.041 R. Conclusion unchanged: no calendar edge in US13.
Ledgers: results/b_rerun_monday_fix/ledger_B15_US13_{base,stress}.csv
