# Referee handoff: TRILLZZ TRUE OPUS workspace (engine v4)

Prepared 2026-11-20 by claude-opus-5-5. This package contains the actual engines, strategy code, tests and every
output, so results can be re-run rather than only checked against exported ledgers.

## Requirements
Python 3.11, standard library only (no pandas or numpy). `pytest` is needed only to run the test suite. No network
access is needed to reproduce results.

## Layout
| Path | Contents |
|---|---|
| `DATA/` | The four development-only M15 BID CSVs (2022-10 to 2024-12). Hashes in `SHA256_MANIFEST.txt`. No 2025+ rows (the loader raises if any appear) |
| `src/fxlab/engine.py` | Engine v1 (batch 1), frozen; byte-identical copy in `engine_v1_frozen.py` |
| `src/fxlab/engine_v2.py` | Engine v2 (batch 2). Superseded: pre-gap exits and stale-fill rejection were retrospective |
| `src/fxlab/engine_v3.py` | Engine v3: causal data-hole handling. Superseded for time exits (bar counting) |
| `src/fxlab/engine_v4.py` | **Engine v4 (current): clock-based time exits, causal fills.** Use this |
| `src/fxlab/strategies/` | One module per strategy ID (S001-S013 implemented; S004, S014-S016 blocked). Frozen; never edited after registration |
| `src/run_batch.py`, `src/run_batch2_v2.py` | Original batch runners (v1, v2) |
| `src/regression_v4.py` | Re-runs every frozen primary signal file under v1, v2, v3 and v4 and lists every changed trade |
| `src/s011_audit_v4.py`, `src/make_s011_dashboard_v4.py` | Clock-corrected S011 audit and dashboard |
| `tests/` | 35 deterministic tests (`test_engine_v4.py` covers missing candles at every window position) |
| `outputs/signals/S###.csv` | Frozen signals in the mandated interface |
| `outputs/v4/signals/S###.csv` | The same signals plus `exit_deadline_broker`, the unambiguous clock deadline |
| `outputs/v4/` | Regression report, changed-trade list, corrected S011 ledger, robustness results, statistics, dashboard, next-hypothesis proposal |
| `outputs/TRIAL_LEDGER.csv` | Every configuration, variant, diagnostic and re-evaluation (append-only) |
| `outputs/CHECKPOINT_*_SHA256.txt` | Hash checkpoints after batch 1, batch 2, the S011 audit and the v4 correction |

## Reproduce
```
python -m pytest -q tests -p no:cacheprovider        # expect 35 passed
python src/data_quality.py                           # coverage, gaps, timezone diagnostics
python src/regression_v4.py                          # v1-v4 regression for all 12 frozen primaries
python src/s011_audit_v4.py                          # S011 clock-corrected audit (expects S011.csv SHA 205fcdf3...)
python src/make_s011_dashboard_v4.py
python src/batch3_event_study.py                     # batch 3 (S017) diagnostic; expect decision REJECT, 10 events
python src/make_batch3_dashboard.py
```
Batch 3 uses `src/fxlab/engine_v5.py` (v4 clock exits plus an explicit overnight-swap assumption) and
`src/fxlab/batch3_liquidity.py` (stress proxies). The frozen register with source hashes is
`outputs/BATCH3_FROZEN_REGISTER.md`. The test suite now has 38 tests.
Expected S011 v4 BASE: net $122.60, day-level t 2.114, two-sided p 0.0516, 10/16 positive days.

## Engine v6 (accounting repair, responding to the referee's v4 review)
`src/fxlab/engine_v6.py` separates realised from unrealised P&L. It never fabricates an exit at the data end, and it
fails closed on delayed entries and missing event-deadline quotes. It also adds an `AccountGuard` ($12.50 cash risk,
$1,000 aggregate notional) that is independent of strategy code. ("v5" is the batch-3 swap engine, sealed in the
batch-3 register, so the repair is v6.)
```
python -m pytest -q tests -p no:cacheprovider        # expect 46 passed
python src/regression_v6.py                          # all 12 frozen primaries: v4 vs five v6 views -> outputs/v6/
python src/s011_exit_sensitivity_v6.py               # EXPLORATORY 14:00/13:45/13:30/13:00 ET exits (no selection)
python src/make_v6_dashboard.py
```
Expected: S001 realised -$282.14 (4 open at data end, +$16.32 unrealised); S008 +$53.08 (1 open, +$6.99); exactly 5
changed trades. Report: `outputs/v6/V6_ACCOUNTING_REPORT.md`.

## Engine v7 (portfolio integrity) and feasibility
`src/fxlab/engine_v7.py` is a portfolio layer over unchanged v6 trade paths. It provides:
- all-or-none baskets and independent intents;
- REJECT_ALL_ON_CONFLICT allocation;
- broker lot rules;
- cash risk including costs and a 5-pip gap allowance;
- bar-by-bar equity with unrealised P&L, daily loss and max drawdown;
- currency exposure reporting.

The policy was pre-registered in `outputs/v7/V7_PORTFOLIO_POLICY.md`. Basket classification is in
`src/fxlab/portfolio_policy_v7.py`.
```
python -m pytest -q tests -p no:cacheprovider -rxX   # expect 59 passed, 2 xfailed (strict: preserved v6 defects)
python src/regression_v7.py                          # -> outputs/V6_GUARDED_RESULTS.csv, outputs/v7/V7_OUTCOMES_*.csv
python src/regression_v7a.py                         # amendment A1: incomplete baskets (S008 has 42)
python src/feasibility_v7.py                         # economic feasibility at the permitted size (no strategy returns)
python src/make_v7_dashboard.py
```

## Engine v8 (risk-policy scenarios P0/P1/P2) and S008 integrity
`src/fxlab/engine_v8.py` is a risk-policy layer over unchanged v6 trade paths. v7 is untouched. It provides:
- causal admission;
- lot-scaled P&L;
- the $25 aggregate stop-risk cap;
- $50 daily and $150 overall stops enforced on floating equity marked at bar extremes;
- margin reporting;
- the alone-first then reject-all allocation rule.

The design and hashes were preregistered in `outputs/v8/V8_RISK_POLICY_PREREGISTRATION.md`.
```
python -m pytest -q tests -p no:cacheprovider -rxX   # expect 80 passed, 5 xfailed (strict)
python src/s008_pair_integrity.py                    # reproduces frozen S008.csv from raw + v1 filter; writes S008R files
python src/risk_policy_scenarios.py                  # -> outputs/RISK_POLICY_SCENARIOS.csv (prices only)
python src/replay_v8.py                              # -> outputs/RISK_COMPLIANT_REPLAY.csv (about 3-5 min)
python src/parity_v7_v8.py                           # v7 vs v8 with new protections off
python src/s008_unconstrained_diag.py                # like-for-like S008 diagnostic (post-seal)
python src/position_sizing_feasibility.py            # -> outputs/v8/SIZING_TABLE.csv (no strategy returns)
python src/make_v8_dashboard.py                      # -> outputs/RISK_POLICY_VISUAL_DASHBOARD.html
```

## Batch 4: rate-differential study (S018 / H-RD, rejected)
Raw official files are in `external_data/raw/`, downloaded with server-side end dates (`outputs/OFFICIAL_SOURCE_REGISTRY.md`).
```
python -I src/build_rate_dataset.py      # point-in-time rates, events, H.10 FX; raises on any post-embargo row
python -I src/event_study_v9.py power    # power (unconditional volatility only)
python -I src/event_study_v9.py run      # sealed event study -> outputs/v9/event_study_results.json (decision REJECT)
python -I src/p1_stress_v9.py            # P1 worst-case vs $50/$150 stops
python -I src/make_v9_dashboard.py       # -> outputs/RATE_RESEARCH_DASHBOARD.html
python -m pytest -q tests -p no:cacheprovider -rxX   # expect 85 passed, 5 xfailed
```

## Batch 5: carry (S019, RESEARCH ONLY)
```
python -I src/carry_pit_audit.py          # point-in-time audit vs official decision histories
python -I src/carry_study_v10.py power    # power (spot volatility only)
python -I src/carry_study_v10.py run      # frozen study -> CARRY_DIAGNOSTIC_RESULTS.csv, CARRY_BENCHMARK_COMPARISON.csv
python -I src/make_carry_dashboard.py     # -> outputs/CARRY_VISUAL_DASHBOARD.html
python -m pytest -q tests -p no:cacheprovider -rxX   # expect 89 passed, 5 xfailed
```

## v11: carry accounting, fixed-lot errata, bid/ask data
```
python -I src/carry_accounting_audit.py     # independent rebuild of the S019 decomposition + 2008 daily path
python -I src/carry_fixed_lot_v11.py        # fixed 0.01-lot positions (referee correction) -> outputs/v11/S019_FIXED_LOT_MONTHLY.csv
python -I src/histdata_download.py PAIR YYYYMM   # optional re-download (guard refuses >= 2024-12); raw files are NOT in the handoff
python -I src/tick_quality.py NY_LOCAL      # needs the raw files listed in external_data/raw_ticks/HISTDATA_MANIFEST.jsonl
python -I src/execution_regression_v11.py   # frozen-strategy cost sensitivity (needs OBSERVED_SPREAD_BY_HOUR.json)
python -I src/next_hypotheses_power.py
python -I src/make_v11_dashboard.py         # -> outputs/EXECUTION_DATA_DASHBOARD.html
python -m pytest -q tests -p no:cacheprovider -rxX   # expect 102 passed, 5 xfailed
```
Raw HistData ticks (622 MB) are excluded: no redistribution licence is stated. Their SHA-256 hashes are in the manifest,
and the derived bars, QC and spread statistics are included.

## Interface note
`max_hold_bars` in the frozen signal files is interpreted by engine v4 as **15-minute market-clock slots**
(Mon 00:00-Fri 23:45 broker; weekend slots not counted; holiday and outage slots counted), not as printed candles.
`outputs/v4/signals/*.csv` states the resulting deadline for every signal.

## Assumptions to re-check with your common execution model
- Broker clock UTC+2/+3 on EU DST rules (supported by FOMC and payroll timing, not documented).
- Assumed spreads, slippage and commission (ENGINE_AUDIT.md); no swap.
- Stop-first rule on ambiguous bars.

## Status
No strategy is eligible for holdout. S011: **RESEARCH ONLY** (`outputs/v4/S011_CORRECTED_RESULTS.md`).

## v12: carry closure, HistData time-zone audit, weekend power gate
```
python -I src/supersede_v12.py              # SUPERSEDED banners on old carry pages; originals in outputs/archive_superseded_v12/
python -I src/tz_audit_v12.py               # per-day test of EST_FIXED / NY_LOCAL / EU_DST (needs the raw HistData files)
python -I src/tick_quality.py HISTDATA_V12 outputs/v12/ticks_v12 V11_SET   # re-derivation (needs raw files)
python -I src/execution_regression_v11.py outputs/v12/ticks_v12
python -I src/compare_v11_v12_ticks.py
python -I src/weekend_power_gate_v12.py     # refuses to run unless the preregistration hash matches the seal
python -I src/make_v12_dashboard.py         # -> outputs/WEEKEND_GATE_DASHBOARD.html
python -m pytest -q tests -p no:cacheprovider -rxX   # expect 118 passed, 5 xfailed
```
- **Time zone:** HistData stamps follow EU DST dates for 2019-24 files; the 2018 files follow NY local time.
- **Weekend power gate:** FAIL (G2 power vs cost; G3b provider gaps). No strategy, no return inspection, no extension download.

## Batch 6: S004 month-end equity hedging (power gate; stopped before returns)
```
python -I src/tools/pdf_text_stdlib.py external_data/literature/Melvin_Prins_2013_ECB_FX_workshop_draft.pdf out.txt   # paper kept locally, not redistributed
python -I src/s004_equity_sources.py        # guarded small samples (end date <= 2024-12-31 server-side); raw kept locally
python -I src/s004_power_gate.py            # refuses to run unless the preregistration hash matches the seal
python -I src/make_s004_dashboard.py        # -> outputs/S004_BEGINNER_DASHBOARD.html
python -m pytest -q tests -p no:cacheprovider -rxX   # expect 126 passed, 5 xfailed
```
- **Result:** gate FAIL (Q1 24 month-ends < 60; Q3 daily equity data for USD only).
- **Not done:** no event study, no frozen hypothesis, no strategy.
- **Not in the handoff:**
  - FRED raw samples (third-party index copyright);
  - the paper PDF and its extracted text.
- **In the handoff:** manifests with their hashes.

## Batch 7: historical extension feasibility (S004 stays BLOCKED_DATA)
```
python -I src/b7_inventory.py               # cached 2018-22 HistData vs S004 needs (no download)
python -I src/b7_fomc_clock_test.py         # independent FOMC clock test of HistData stamps (needs raw March files)
python -I src/b7_s004_power.py              # 84-month power with actual equity dispersion (OECD monthly; no directional returns)
python -I src/b7_horizon_power.py           # horizon vs cost power arithmetic for next priorities
python -I src/make_b7_dashboard.py          # -> outputs/HISTORICAL_EXTENSION_DASHBOARD.html
python -m pytest -q tests -p no:cacheprovider -rxX   # expect 132 passed, 5 xfailed
```

## Batch 8: currency-value feasibility gate (verdict B: insufficient power; also C)
```
python -I src/b8_value_data.py              # bounded probes (BIS REER, CPI, OECD PPP, ALFRED); raw kept local
python -I src/b8_value_power.py             # refuses to run unless the preregistration hash matches the seal
python -I src/b8_value_account.py           # funded-account volatility arithmetic (no signal, no returns)
python -I src/make_b8_dashboard.py          # -> outputs/VALUE_BEGINNER_DASHBOARD.html
python -m pytest -q tests -p no:cacheprovider -rxX   # expect 138 passed, 5 xfailed
```

## Execution-readiness layer (broker specification; no strategy)
```
python -I src/build_broker_spec_files.py          # writes config/broker_specs/{A_official,C_third_party,D_conservative}*.csv + B template
python -I src/import_broker_spec.py validate config/broker_specs/*.csv
python -I src/execution_readiness_report.py       # -> VERIFIED_VS_ASSUMED_COSTS.csv, EXECUTION_READINESS_TESTS.md, outputs/er/*.json
python -I src/make_er_dashboard.py                # -> outputs/EXECUTION_READINESS_DASHBOARD.html
python -m pytest -q tests -p no:cacheprovider -rxX   # expect 154 passed, 5 xfailed
```
To add real server facts: `python -I src/import_broker_spec.py mt-text <spec.txt> --symbol EURUSD --category B_SERVER --source "..." --captured <UTC> --out config/broker_specs/B_actual_server_EURUSD.csv`, then re-run the report with that file.
