# S011 corrected results (engine v4, clock exits): status stays RESEARCH ONLY

Date: 2026-11-20. Model: claude-opus-5-5. Frozen S011 code, parameters and signals are unchanged (signal SHA256
`205fcdf3...` asserted). Data: `outputs/v4/s011_audit_v4_numbers.json`; ledger:
`outputs/v4/S011_CORRECTED_EVENT_LEDGER_V4.csv`; robustness: `outputs/v4/S011_ROBUSTNESS_RESULTS_V4.csv`.
2025-2026 data was not opened.

## Headline (independent FOMC days, n = 16)
| | Frozen record (v2 bar count) | **Clock-corrected (v4)** | Referee reconstruction |
|---|---|---|---|
| Net BASE | $127.11 | **$122.60** | $122.60 |
| 2023 / 2024 | $49.50 / $77.61 | **$49.50 / $73.10** | |
| Winning days | 11/16 | **10/16** | 10/16 |
| Day mean (sd) | $7.94 ($14.34) | **$7.66 ($14.50)** | |
| Day-level t (df 15) | 2.216 | **2.114** | 2.114 |
| p two-sided | 0.043 | **0.0516** | 0.05165 |
| p one-sided | 0.021 | 0.026 | |
| Exact sign test, one-sided | 0.105 | **0.227** | |
| Wilcoxon signed-rank, one-sided | 0.037 | **0.058** | |
| Bootstrap 95% CI, day mean | [$1.45, $14.99] | [$1.16, $14.76] | |
| 2023 / 2024 day-t | 1.41 / 1.64 | 1.41 / 1.51 | |
| Minimum detectable day mean (80% power) | $10.74 | $10.86 | |
| Bonferroni threshold (36 configs) | t >= 3.20, p < 0.0014 | **not met** | |

The referee's reconstruction is reproduced exactly. After the clock correction, S011 is **not significant even
before any multiple-testing adjustment** (p = 0.052 two-sided). The only changed day is 2024-03-20: +$2.46 under v2
became -$2.05 under v4. The 14:00-14:15 post-statement quarter-hour had been adding $4.51.

## Corrected cost bridge (v4)
Gross $136.25 - spread $8.50 - slippage $0.67 - commission $4.48 - swap $0.00 = **net $122.60**. All 60 time exits now
fill at the close of the bar ending exactly at 14:00:00 ET. The other 4 trades exited earlier at stop or target. No
late or unobservable fills occurred. The only missing candle inside any S011 window is 2024-03-20 05:00, and the clock
rule now handles it.

## Robustness (frozen parameters; diagnostics, not selection)
| Scenario | Net $ | 2024 $ | Day t | Positive days |
|---|---|---|---|---|
| v4 BASE | 122.60 | 73.10 | 2.11 | 10/16 |
| Doubled spreads and slippage | 114.33 | 69.23 | 1.96 | 10/16 |
| Pre-registered STRESS | 114.79 | 69.37 | 1.97 | 10/16 |
| Zero-cost diagnostic | 135.71 | 79.41 | 2.35 | 11/16 |
| Conservative gap | n/a | | | no S011 trade spans a >60-min hole |
| Leave-one-out (16 runs) | 86.37 to 131.22 | | 1.74 to 2.37 | |
| Leave-two-out, worst pair (2024-06-12 + 2024-11-07) | 51.10 | **1.60** | 1.34 | 8/14 |
| Exclude 2024-06-12 | 86.37 | 36.87 | 1.75 | 9/15 |
| Exclude 2024-11-07 | 87.33 | 37.83 | 1.74 | 9/15 |
| Exclude both | 51.10 | **1.60** | 1.34 | 8/14 |
| Doubled costs AND exclude both | 43.45 | **-1.65** | 1.14 | 8/14 |
| One $5,000 account, all positions | 122.60 | | | max DD $11.16; worst intraday combined floating -$15.00; 4 simultaneous; max open stop-risk $37.50 |

Without its two largest days, 2024 is now about zero ($1.60) and negative once costs are doubled.

## Funded-stage news calculation: corrected
My earlier audit applied FundedNext's 40% news-window factor to **every** profitable S011 trade ($25.94). That was
wrong. The rule (help.fundednext.com article 10701447, funded stage only) affects trades **opened or closed within
5 minutes before or after** listed high-impact news on a correlated symbol. Per-trade check against the 14:00 ET
statement:

| | v4 clock-corrected | Original frozen record (v2) |
|---|---|---|
| Net (no news rule) | $122.60 | $127.11 |
| Trades closed inside the +-5-min window | 60 of 64 (all time exits at 14:00:00) | 56 of 64 (the four 2024-03-20 exits at 14:15 are outside) |
| Profitable trades inside the window | 41 of 44 | 40 of 46 |
| Profitable trades outside the window | 3 (target exits earlier in the day) | 6 (target exits + 2024-03-20 trades) |
| **Funded-stage net if FOMC is on FundedNext's list** | **$41.24** | **$45.77** |
| Earlier (incorrect) blanket figure | | $25.94 |

Whether FOMC is on FundedNext's list remains **unverified** (the list is published as an image).

## Constraints (unchanged; not relaxed)
- **$1,000 aggregate gross-notional ceiling:** breached on 16/16 days at 0.01 lot ($3,488-$3,722). EURUSD and
  GBPUSD each breach it alone.
- **$12.50 per-trade risk budget:** met at 0.01 lot (max $12.30), breached on 64/64 trades at 0.04 lot.
- **FundedNext:** entry inside the 00:00-02:00 settlement window, four same-direction positions, and exits inside
  the news window are all unchanged.

## Status: **RESEARCH ONLY** (maintained)
The clock correction weakens the evidence further: unadjusted p moves from 0.043 to 0.052, and the sign test from
0.105 to 0.227. Every earlier disqualifying reason still holds. No holdout access, no relaxation of risk limits, no
live trading.

## Corrections to my earlier S011 audit documents (preserved unchanged, superseded here)
1. "No S011 trade touched missing data / every exit at 14:00 ET" (S011_EXECUTION_CORRECTION.md,
   S011_FINAL_INDEPENDENT_READINESS.md): **false**. The 2024-03-20 trades held through the missing 05:00 candle and
   exited at 14:15 ET.
2. "Funded-stage net $25.94": **wrong method**. Correct: $45.77 for the original record, $41.24 clock-corrected.
3. Statistical figures in S011_STATISTICAL_AUDIT.md describe the defective record. The v4 figures above replace them.
