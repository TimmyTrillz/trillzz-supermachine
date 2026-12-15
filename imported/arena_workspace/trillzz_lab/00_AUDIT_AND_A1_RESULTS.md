# TRILLZZ Quant Lab — Independent data audit and A1 development test

**Date:** 20 November 2026  
**Verdict:** A1 rejected as tested; no deployable EA or established profitable edge.  
**Scope:** The uploaded clean-baseline M15 bid CSVs and a newly written A1 diagnostic tester. This is not a rerun of the original Opus engine, which was not included in the uploaded files.

## What was received

Four complete three-part OPUS clean-baseline datasets, plus pieces of a separate R01 dataset, the inventory, archive hashes and instructions. The 2025+ holdout was not accessed; in particular, the separate R01 data was not used in the diagnostic. Original Opus v2/v3/v4 source and original tests were not supplied. The transfer instruction itself states that the newer V4 handoff and original outputs ZIP were absent from its source archives.

### Integrity checks

| Dataset | Rows | First broker timestamp | Last broker timestamp | Duplicate timestamps | Basic invalid OHLC |
|---|---:|---|---|---:|---:|
| AUDUSD | 54,166 | 2022-10-27 06:45 | 2024-12-31 23:45 | 0 | 0 |
| EURUSD | 54,168 | 2022-10-27 06:15 | 2024-12-31 23:45 | 0 | 0 |
| GBPUSD | 54,545 | 2022-10-21 08:30 | 2024-12-31 23:45 | 0 | 0 |
| NZDUSD | 54,166 | 2022-10-27 11:30 | 2024-12-31 23:45 | 0 | 0 |

Each dataset's three split files reconstructed to the SHA-256 of the corresponding source CSV listed in the supplied inventory. This confirms consistency **with that inventory**; it does not authenticate the ultimate broker, its server time, or the missing ZIP bytes. All bars are timestamp-ordered and quarter-hour aligned. Each series contains gaps; many are normal closures but the audit did not establish the cause of all gaps. They should never automatically be treated as tradable prices.

## Independent issue observed in S011

The transferred S011 ledger has four trades on 20 March 2024 exiting at 14:15 New York, contrary to its stated exit at 14:00. The Federal Reserve's statement was released at 14:00 EDT: https://www.federalreserve.gov/newsevents/pressreleases/monetary20240320a.htm

Under the assumed broker clock on that date, inspection of the supplied clean-baseline bars shows the ledger's listed exit bids match the close of the broker 20:00–20:15 bar. This corroborates the timing concern. The exact cause—timestamp convention, execution logic or something else—cannot be established without the original engine and clock mapping. The 14:00 bid open is not necessarily a fill that could have been obtained live. Do not use this observation as an adjusted S011 P&L.

## A1: new previous-day reversal diagnostic

The fixed rules were written and hashed before running the experiment; see `01_RESEARCH_SPEC.md` (SHA-256 `42bb08edf2fcdef879861cfa13ce92519f8c98113e2f5e6de2f6281967bc389a`). Because the larger team previously inspected 2023–24, the result is exploratory development data, not clean confirmation.

In brief: on AUDUSD, if the previous eligible broker day's open-to-close move was at least 0.75 times a 20-session ATR, take the opposite direction at assumed London 08:00. Exit after four hours, or at a one-ATR stop/target. Trade 0.01 lots with a $12.50 nominal-risk cap and $1,000 notional cap. Full definitions and exclusions are in the spec.

Broker-clock mapping, costs and fills are assumptions. Base scenario: 1.5-pip spread, 0.1-pip slippage per entry/market-or-stop exit and $0.07 commission per round trip. Stress scenario: 3-pip spread and 0.2-pip slippage, commission unchanged. These are **not** verified FundedNext quotes.

### Results

| Period | Scenario | Trades | Net simulated P&L | Win rate | Profit factor |
|---|---|---:|---:|---:|---:|
| 2023 | Base | 56 | -$28.76 | 32.14% | 0.39 |
| 2024 | Base | 51 | -$7.97 | 43.14% | 0.74 |
| Both | Base | 107 | -$36.73 | 37.38% | 0.53 |
| 2023 | Stress | 56 | -$38.28 | 28.57% | 0.29 |
| 2024 | Stress | 51 | -$16.48 | 37.25% | 0.53 |
| Both | Stress | 107 | -$54.76 | 32.71% | 0.39 |

Profit factor is total gains divided by total losses; below 1 means the tested losses outweighed the gains. The base run had 106 timed exits and one stop; no same-bar stop/target ambiguity was encountered. There were 107 qualifying events and no qualifying events were skipped for incomplete future paths or the specified risk checks. Other dates were excluded before qualifying because required history or previous-day data was unavailable; this was not a full-calendar eligibility study.

Base combined closed-trade drawdown was $42.07. This **is not** worst intraday equity drawdown and does not establish FundedNext compliance.

### Limitations

- This is one newly written research implementation, not the original engine and not an MT5 EA. It has five synthetic execution checks; these do not prove correctness or profitability.
- All fills are modelled from bid OHLC with assumed spread, costs and exact bar-open execution; actual fills can differ.
- This code skips qualifying trades if the later four-hour price path is incomplete, which uses future data to decide whether to include them. No qualifying events were skipped for this reason in this run, but this procedure must not be used for live trading.
- The 20-session ATR uses eligible, complete broker weekdays, not a guarantee of 20 consecutive calendar trading days. The broker's time-zone convention is inferred, not independently verified.
- The engine does not model tick-by-tick simultaneous equity, all account rules, news restrictions, server-side disruptions or real margin. Do not interpret historical size checks as permission to trade.
- Negative findings reject only this fixed implementation under these assumptions, not all possible reversal strategies. Do not tune it on the same data to make it win.

## Recommended next action

Do not deploy A1. Preserve the result. Supply the original full engine and test suite, or use this independent tester as a limited starting point. Prioritise verified broker cost and clock information, longer independent development data, and fresh forward testing. Register and test other distinct hypotheses without changing this rejected one. No EA add-on purchase is necessary at this research stage.

## Included files

- `01_RESEARCH_SPEC.md` — frozen A1 rules and assumptions.
- `data_audit.py` and `data_audit_results.json` — clean-baseline integrity audit.
- `a1_backtest.py` and `test_a1.py` — independent research script and five synthetic checks.
- `a1_base_events.csv`, `a1_stress_events.csv`, `a1_results.json` — detailed diagnostic results.

The Python scripts refer to `/home/user/uploads/` and require Python, pandas and the uploaded baseline CSVs. They are research software only; they do not connect to MT5 or trade.
