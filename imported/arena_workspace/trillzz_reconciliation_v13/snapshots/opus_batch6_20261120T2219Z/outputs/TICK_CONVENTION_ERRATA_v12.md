# Tick time-zone convention errata (v12)

Date: 2026-11-20. Model: claude-opus-5-5.

## Correction
| Item | Detail |
|---|---|
| What v11 used | NY_LOCAL, chosen from monthly-median alignment |
| What is correct | For 2019-2024 files, HistData stamps follow **EU daylight-saving dates** (HISTDATA_TIMEZONE_AUDIT.md: 935 pair-days, 54 mismatch days, EU_DST fits every one). The 2018 files follow NY local time |
| Where v11 was wrong | Only in the US-summer / EU-winter mismatch weeks (2-3 weeks in March; about 1 week late Oct / early Nov), by one hour |
| New convention | `HISTDATA_V12` in `src/fxlab/ticks.py` |
| What is preserved | All v11 outputs (`outputs/v11/`, `outputs/EXECUTION_COST_DISTRIBUTIONS.csv`) are unchanged. The v11 code path still reproduces them, because the default convention was left as NY_LOCAL |

**Re-derivation:** the same 52 files were re-run under the v12 convention:

```
python -I src/tick_quality.py HISTDATA_V12 outputs/v12/ticks_v12 V11_SET
python -I src/execution_regression_v11.py outputs/v12/ticks_v12
python -I src/compare_v11_v12_ticks.py
```

Outputs are in `outputs/v12/ticks_v12/` and `outputs/v12/V11_V12_TICK_COMPARISON.json`.

## Impact (v11 → v12, same files)
| Output | Change |
|---|---|
| Ticks inside the nominal weekend window | **30,830 → 0.** The v11 "unexplained Sunday quotes" were the normal Sunday open, misplaced by one hour |
| Intraweek gaps > 10 min | 709 → 709 (the gaps are real provider outages, not clock artefacts) |
| Embargo ticks (≥ 2025-01-01 UTC) | 0 → 0 |
| M15 reconciliation, 2023-24 | Only Nov 2023 GBPUSD and NZDUSD change: median close difference 0.3 → 0.2 and 0.4 → 0.3 pips. All months still align at shift 0 |
| Hourly spreads 2023-24 (used by the cost regression) | Largest change 0.05 pip (median) and 0.10 pip (p90) |
| Execution cost regression totals | Unchanged to within $2.10 (OBS_P90 −2,446.90 → −2,444.80). BASE, commission, STRESS and ZERO are identical. **No classification changes** |
| Session spreads, **2018-22 March samples** | **Material.** v11 reported wide New York-session tails (p99 5-15 pips) and attributed them to March 2020. Under v12 those quotes belong to the **rollover hour**: New York p99 is now 1.8-6.1 pips, rollover p99 9.4-28.8 pips (rollover median 0.9-2.8). The v11 sentence in BID_ASK_DATA_QUALITY.md §3 is withdrawn |

## Unchanged
- HistData is a third-party provider: these are **not FundedNext quotes or fills**.
- Raw files are kept locally and not redistributed.
- The December 2024 embargo refusal still holds.
- No 2025-26 data was touched.
