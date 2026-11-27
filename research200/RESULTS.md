# Two hundred intraday configurations

**26 November 2026 — 192 met the sample threshold. Zero qualified.** The 200 configurations combine 20 predefined entry rules with five London entry times and two holding periods. The run processed **55,487,678 source quote rows across 39 monthly archives** and recorded **199,054 modeled trades** across two pairs and two cost models. Configurations often share dates, quotes and returns. The total trade count includes those overlaps.

## Development checks

| Check | Configurations passing out of 200 |
|---|---:|
| At least 100 AUDUSD trades pooled and at least 35 in each year, both cost models | 192 |
| Positive net in both AUDUSD years, both cost models | 0 |
| Pooled AUDUSD baseline profit factor at least 1.20 | 0 |
| Positive AUDUSD stress net after excluding five largest wins | 0 |
| Pass the 5% multiple-testing-adjusted 2024 test | 0 |
| Positive EURUSD stress net in both available transfer periods | 0 |
| Reach +$400 in any primary 180-weekday replay | 0 |
| Pass both challenge stages in any primary replay | 0 |

AUDUSD year blocks are 2023 and 2024. EURUSD transfer uses July to December 2025 and February to October 2026. These are historical development periods in the trading project. The planned prospective evaluation from 1 November 2026 stayed sealed.

## Closest on full-period results and on the target

| Configuration | AUDUSD trades base / stress | AUDUSD base net | AUDUSD stress net | Highest Phase 1 balance gain under stress |
|---|---:|---:|---:|---:|
| 070, range-location fade, 14:30 London, 180 minutes | 153 / 154 | −$40.56 | −$104.60 | +$75.64 |
| 200, directional flow reversal, 14:30 London, 180 minutes | 280 / 284 | −$249.88 | −$371.08 | +$102.68 |
| 060, typical-price snapback, 14:30 London, 180 minutes | 280 / 284 | −$155.80 | −$238.64 | +$98.28 |

Configuration 070 was the least negative on pooled AUDUSD stress. Its stressed net was +$20.16 in 2023 and −$124.76 in 2024, and the EURUSD transfer lost $173.00 under stress. Configuration 200 reached the highest observed balance at **+$108.92** under baseline and **+$102.68** under stress. Those were peaks selected from 343 overlapping starts per cost model on a strategy that lost money over the full period.

All primary AUDUSD configurations lost money after costs in both pooled execution models. Adding back commission makes four baselines positive across both years combined. This sensitivity retains the quoted spread and modeled slippage. The standard commission model is used for qualification.

Replaying all configurations with 60 days of inactivity instead of 30 produced the same maximum gains and zero passes. All 800 pair/configuration/execution trade streams were reconciled against the saved counts and net P&L, and all 400 primary 30-day replay results were reproduced from the ledger. [60-day inactivity sensitivity](INACTIVITY-60-DAYS.json)

## Reproduction and limitations

Run `python -B research200/run.py` from the workspace. The archived source files are read from the earlier Codex research folders. Every trade is recorded in the compressed CSV. The scorecard gives one row per tested configuration. The JSON includes each year’s economics, raw source hashes, the candidate’s gates and the account replay.

The test reuses the fixed 24-pip stop, 48-pip target and the $12.50 planned-risk budget. First usable executable quotes include the observed bid/ask. Modeled slippage and delay vary by scenario, with fixed commission. Quote continuity is checked retrospectively to define usable historical windows. The news file is an EUR/USD proxy, and actual FundedNext execution and AUD-specific news behavior still require broker verification.

[Frozen protocol](PROTOCOL.md) · [All 200 configurations](SCORECARD.csv) · [Detailed results](RESULTS.json) · [Trade ledger](TRADE-LEDGER.csv.gz) · [HistData tick specification](https://www.histdata.com/f-a-q/data-files-detailed-specification/) · [FundedNext challenge targets](https://fundednext.com/general-rules/cfds/trading-objectives)
