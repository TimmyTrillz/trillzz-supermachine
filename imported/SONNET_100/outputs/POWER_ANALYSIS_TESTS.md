# POWER ANALYSIS TESTS

Reproduce: `python -I code/power_screen.py` then `python -I code/power_tests.py` (deterministic seeds). Development bars 2023-2024 only; 2022 only as feature warm-up; no holdout data exists in this workspace.

**Significance and multiplicity.** Two-sided alpha = 0.05 unadjusted and **alpha_adj = 0.05 / 10 = 0.0050** (Bonferroni across the 10 distinct testable mechanisms M01, M02, M03, M04, M05, M06, M17, M18, M19, M20). MDE = (z(1-alpha/2) + z(power)) x SE, normal approximation, power 80% and 90%.
**Dependence.** SE is cluster-robust with calendar-week clusters (months for month-end and monthly-horizon templates) and the CR1 small-cluster factor sqrt(G/(G-1)); outcomes are demeaned first so the SE is not inflated by any effect. Cross-pair correlation and overlapping holds are absorbed by the weekly clusters; the design effect (DEFF) = (SE_cluster/SE_iid)^2 is reported. Independent event count = N / DEFF.
**Limitations.** The MDE formula is slightly optimistic in finite samples: planting exactly MDE80 gave 77% detection (checks T4, T10), i.e. read MDE80 as a lower bound by about 3 points of power. Normal approximation with ~105 clusters (24 or 22 for month-based templates: unreliable, MDE reported as an order of magnitude only); SD is estimated from unconditional price changes of the template (no effect assumed); generic templates are surrogates for event timing, not a trading rule.

## Verification checks

| # | Check | Result | Detail |
|---|---|---|---|
| 1 | T1 iid: cluster-robust SE equals sd/sqrt(n) when every event is its own cluster | PASS | se_cr=0.0997 se_iid=0.0997 |
| 2 | T2 iid: MDE80 at alpha=0.05 equals 2.8*SD/sqrt(N) | PASS | code=0.2792 theory=0.2802 (z-sum 2.8016) |
| 3 | T3 null size at alpha=0.05: cluster-robust test rejects about 5% | PASS | cluster-robust 0.047; naive iid test 0.417 (over-rejects: why dependence-aware SEs are required) |
| 4 | T4 power: planting the computed MDE80 gives about 80% detection | PASS | MDE80=1.781; detection 0.775 (R=600; binomial SE 0.016) |
| 5 | T5 template reproducibility: re-built SE/N equal the screen outputs | PASS | N and se_cr identical for 6 templates |
| 6 | T6 event count cross-check vs phase-3 diagnostics (1,928 leg-L events after excluding DST-mismatch weeks) | PASS | template N=2036 (all days) minus 1,928 = 108 = 27 excluded days x 4 pairs; diagnostic CI99 half-width 2.07 vs 2.576*SE=1.96 |
| 7 | T7 analytic cluster-robust SE agrees with week-block bootstrap SE (leg L) | PASS | bootstrap 0.761 vs analytic 0.760 |
| 8 | T8 null false-positive rate for a ONE-SIDED positive detection at two-sided alpha=0.05 is near 2.5% (accept 1%-4%; first run used a wrongly centred 2%-12% band and flagged FAIL for M03/M06 at 1.5-1.6%; band corrected, simulation unchanged) | PASS | {'M01L': 0.028, 'M01E': 0.029, 'M02': 0.023, 'M03': 0.016, 'M06': 0.015, 'G100x8': 0.02} (one-sided detection of positive mean, expected about 2.5%) |
| 9 | T9 null false-positive rate at the adjusted alpha is far below 5% | PASS | {'M01L': 0.005, 'M01E': 0.006, 'M02': 0.002, 'M03': 0.001, 'M06': 0.002, 'G100x8': 0.001} |
| 10 | T10 planting MDE80 on the REAL leg-L cluster structure gives about 80% (two-sided adjusted alpha) | PASS | MDE80=2.773; detection 0.773 |
| 11 | T11 effects below cost are detectable as GROSS effects when MDE allows but are NOT detected as net-profitable | PASS | M03 (high N): [(0.5, 0.18, 0.0), (1.0, 0.88, 0.0)] |

Checks passed: 11/11.

## Planted-effect diagnostic (R=1,000 week-block resamples per template; effects added to the real demeaned series)

Columns: probability the cluster-robust test flags (a) a positive GROSS effect and (b) NET profitability (mean minus base cost > 0, one-sided), at the unadjusted and the Bonferroni-adjusted alpha. Rows with effect below cost show that a real but sub-cost effect may be detectable yet is still economically worthless.

### M01L: 18:00-23:45 long, 4 pairs (N=2036, clusters=105, cost 1.35 pips, MDE80 adj 2.77 pips)

| planted gross effect (pips) | minus cost | gross detect a=0.05 | gross detect a_adj | NET-profit detect a=0.05 | NET-profit detect a_adj |
|---|---|---|---|---|---|
| 0.0 | -1.35 | 0.028 | 0.005 | 0.001 | 0.000 |
| 0.25 | -1.1 | 0.062 | 0.009 | 0.001 | 0.000 |
| 0.5 | -0.85 | 0.098 | 0.017 | 0.002 | 0.000 |
| 1.0 | -0.35 | 0.252 | 0.086 | 0.017 | 0.002 |
| 1.5 | 0.15 | 0.487 | 0.213 | 0.079 | 0.010 |
| 2.0 | 0.65 | 0.741 | 0.416 | 0.215 | 0.057 |
| 3.0 | 1.65 | 0.979 | 0.857 | 0.704 | 0.344 |
| 4.0 | 2.65 | 1.000 | 0.992 | 0.969 | 0.805 |
| 6.0 | 4.65 | 1.000 | 1.000 | 1.000 | 1.000 |
| 10.0 | 8.65 | 1.000 | 1.000 | 1.000 | 1.000 |

### M01E: 09:00-15:15 short, EUR+GBP (N=1036, clusters=105, cost 1.15 pips, MDE80 adj 4.35 pips)

| planted gross effect (pips) | minus cost | gross detect a=0.05 | gross detect a_adj | NET-profit detect a=0.05 | NET-profit detect a_adj |
|---|---|---|---|---|---|
| 0.0 | -1.15 | 0.029 | 0.006 | 0.009 | 0.000 |
| 0.25 | -0.9 | 0.045 | 0.009 | 0.011 | 0.001 |
| 0.5 | -0.65 | 0.074 | 0.014 | 0.019 | 0.001 |
| 1.0 | -0.15 | 0.146 | 0.029 | 0.043 | 0.007 |
| 1.5 | 0.35 | 0.265 | 0.080 | 0.104 | 0.017 |
| 2.0 | 0.85 | 0.412 | 0.157 | 0.196 | 0.035 |
| 3.0 | 1.85 | 0.715 | 0.406 | 0.472 | 0.175 |
| 4.0 | 2.85 | 0.924 | 0.714 | 0.787 | 0.439 |
| 6.0 | 4.85 | 1.000 | 0.989 | 0.997 | 0.939 |
| 10.0 | 8.85 | 1.000 | 1.000 | 1.000 | 1.000 |

### M02: pre-Tokyo 00:00-03:45 short, AUD+NZD (N=1036, clusters=105, cost 1.55 pips, MDE80 adj 2.07 pips)

| planted gross effect (pips) | minus cost | gross detect a=0.05 | gross detect a_adj | NET-profit detect a=0.05 | NET-profit detect a_adj |
|---|---|---|---|---|---|
| 0.0 | -1.55 | 0.023 | 0.002 | 0.000 | 0.000 |
| 0.25 | -1.3 | 0.053 | 0.009 | 0.000 | 0.000 |
| 0.5 | -1.05 | 0.139 | 0.025 | 0.000 | 0.000 |
| 1.0 | -0.55 | 0.426 | 0.148 | 0.005 | 0.000 |
| 1.5 | -0.05 | 0.765 | 0.447 | 0.036 | 0.003 |
| 2.0 | 0.45 | 0.948 | 0.773 | 0.192 | 0.033 |
| 3.0 | 1.45 | 1.000 | 0.996 | 0.837 | 0.508 |
| 4.0 | 2.45 | 1.000 | 1.000 | 1.000 | 0.960 |
| 6.0 | 4.45 | 1.000 | 1.000 | 1.000 | 1.000 |
| 10.0 | 8.45 | 1.000 | 1.000 | 1.000 | 1.000 |

### M03: round-number touches, 8-bar, 4 pairs (N=7698, clusters=105, cost 1.42 pips, MDE80 adj 0.94 pips)

| planted gross effect (pips) | minus cost | gross detect a=0.05 | gross detect a_adj | NET-profit detect a=0.05 | NET-profit detect a_adj |
|---|---|---|---|---|---|
| 0.0 | -1.42 | 0.016 | 0.001 | 0.000 | 0.000 |
| 0.25 | -1.17 | 0.133 | 0.021 | 0.000 | 0.000 |
| 0.5 | -0.92 | 0.498 | 0.176 | 0.000 | 0.000 |
| 1.0 | -0.42 | 0.978 | 0.884 | 0.000 | 0.000 |
| 1.5 | 0.08 | 1.000 | 1.000 | 0.073 | 0.008 |
| 2.0 | 0.58 | 1.000 | 1.000 | 0.763 | 0.372 |
| 3.0 | 1.58 | 1.000 | 1.000 | 1.000 | 1.000 |
| 4.0 | 2.58 | 1.000 | 1.000 | 1.000 | 1.000 |
| 6.0 | 4.58 | 1.000 | 1.000 | 1.000 | 1.000 |
| 10.0 | 8.58 | 1.000 | 1.000 | 1.000 | 1.000 |

### M06: month-end 18:00-23:45, 4 pairs (month clusters) (N=88, clusters=22, cost 1.35 pips, MDE80 adj 14.93 pips)

| planted gross effect (pips) | minus cost | gross detect a=0.05 | gross detect a_adj | NET-profit detect a=0.05 | NET-profit detect a_adj |
|---|---|---|---|---|---|
| 0.0 | -1.35 | 0.015 | 0.002 | 0.016 | 0.002 |
| 0.25 | -1.1 | 0.020 | 0.002 | 0.018 | 0.002 |
| 0.5 | -0.85 | 0.022 | 0.004 | 0.023 | 0.002 |
| 1.0 | -0.35 | 0.031 | 0.006 | 0.029 | 0.005 |
| 1.5 | 0.15 | 0.042 | 0.006 | 0.039 | 0.006 |
| 2.0 | 0.65 | 0.055 | 0.008 | 0.054 | 0.006 |
| 3.0 | 1.65 | 0.089 | 0.014 | 0.086 | 0.012 |
| 4.0 | 2.65 | 0.138 | 0.024 | 0.132 | 0.019 |
| 6.0 | 4.65 | 0.309 | 0.078 | 0.298 | 0.059 |
| 10.0 | 8.65 | 0.688 | 0.358 | 0.676 | 0.319 |

### G100x8: generic 100 events/yr/pair, 8-bar (N=800, clusters=105, cost 1.44 pips, MDE80 adj 1.87 pips)

| planted gross effect (pips) | minus cost | gross detect a=0.05 | gross detect a_adj | NET-profit detect a=0.05 | NET-profit detect a_adj |
|---|---|---|---|---|---|
| 0.0 | -1.44 | 0.020 | 0.001 | 0.000 | 0.000 |
| 0.25 | -1.19 | 0.065 | 0.009 | 0.000 | 0.000 |
| 0.5 | -0.94 | 0.167 | 0.030 | 0.001 | 0.000 |
| 1.0 | -0.44 | 0.507 | 0.201 | 0.007 | 0.001 |
| 1.5 | 0.06 | 0.857 | 0.567 | 0.059 | 0.005 |
| 2.0 | 0.56 | 0.982 | 0.890 | 0.307 | 0.062 |
| 3.0 | 1.56 | 1.000 | 1.000 | 0.938 | 0.718 |
| 4.0 | 2.56 | 1.000 | 1.000 | 1.000 | 0.996 |
| 6.0 | 4.56 | 1.000 | 1.000 | 1.000 | 1.000 |
| 10.0 | 8.56 | 1.000 | 1.000 | 1.000 | 1.000 |

## Reading this
- **NOT DETECTABLE WITH AVAILABLE DATA** = the effect the paper reports is smaller than the minimum detectable effect, so a null result says nothing. **FAILED ECONOMICALLY** = the sample is powerful enough to see effects at cost size and the net result is negative.
- Month-based templates (M06, M20) have only 22-24 clusters and 88-104 events: no credible assessment is possible from 2 years of data.
