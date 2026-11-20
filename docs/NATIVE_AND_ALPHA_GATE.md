# Issue #10 — native MT5 and prospective-alpha gate

**Base commit:** `e71a86302dc20fba60962b24207481abf0c106fa`. The three rejected Issue #8 strategies, frozen ledgers, approved risk limits and sealed historical years are unchanged. This branch does NOT contain a profitable EA or a genuine MetaEditor compile.

## DONE
- Added `mt5/TrillzzProspectiveReadOnly.mq5`, a **demo-account-only, order-free prospective tick collector**. Disabled by default: `EnableCapture=false`, `ConfirmDemoOnly=false`. It rejects non-demo accounts and Strategy Tester, refuses pre-20-Nov-2026 observations, preserves fresh CSV filenames and has a maximum callback count. Captures bid, ask, quote flags, observed GMT seconds, source tick milliseconds and server seconds. Separately stores one unverified symbol terms snapshot (min lot, lot step, contract, tick values and swaps). There is NO trade interface and NO real tick sample in the repository. **Source is UNCOMPILED.**
- Added `research/prospective_tick_intake.py`: immutable, read-only staging of prospective CSV to JSONL plus manifest. Checks exact schema, forward observation boundary, clock order, malformed prices, contract terms, source hashes, and output non-overwrite. Ingestion never promotes observed quotes to independently validated data: `stage_ready_for_alpha=false`. Commission, server timezone, actual risk-day reset, tick completeness, callback latency and session calendar remain unknown.
- Added Python unit tests and preregistered a distinct point-in-time macro economic surprise *hypothesis*, `research/alpha_registration_20261120.json`. There are no fixed trading parameters or after-cost tests because the required **as-published** economic vintage data do not exist in this workspace. No rule was tuned on 2017-2020 development history.

## VERIFIED
- Locally executed Python 3.13.5: `python -B -m unittest discover -s tests -p 'test_prospective_tick_intake.py' -v` — **14 tests passed, 0 failures** using synthetic fixtures. Tests cover historical cutoff, negative swap, crossed prices, bid/ask staging, timestamp sequence, future clock, impossible contract terms, immutable output and source-level absence of any trading/order API. These are NOT native MQL5 compilation tests.
- GitHub commit and source blob hashes are checked against local tested source; source SHA256 is recorded in `evidence/issue10-source-sha256.txt`.
- No MetaEditor, MT5 terminal, terminal MCP or MetaEditor MCP tools are available in the current ChatGPT environment. The current run did not execute a MetaTrader Strategy Tester job and did not connect any account.

## BLOCKED
- Existing `mt5/TrillzzPaperReplayV2Parity.mq5`: cannot truthfully claim native compile, native journal, real-tick callbacks or Python/MT5 fill parity. The earlier sample remains synthetic.
- The new demo collector has NOT been compiled on MT5 or observed any real market tick. Its source-clock and venue terms are not independently authenticated.
- `ALPHA_NOT_TESTABLE_YET`: point-in-time release forecast, first-public actual, release timestamp and independently sourced broker market data are absent. Profitability remains **unproven**.

## NEXT — minimum Windows action
1. On a Windows computer with **MetaTrader 5 + MetaEditor**, use only a **DEMO account**. Set AI trading permission to **No Trading** and dangerous shell permission disabled. Do not connect the funded account.
2. In MetaEditor, open **Tools > Options > MCP**. Follow MetaQuotes' official `Codex` config instructions: https://www.metatrader5.com/en/terminal/help/mcp_and_ai/configuration . Copy credentials to your **local** `.codex/config.toml` only. This file is gitignored. Never share tokens or account numbers in chat or GitHub. The local loopback endpoints are not accessible from cloud Codex.
3. Run a real MetaEditor compile on **both** `TrillzzPaperReplayV2Parity.mq5` and `TrillzzProspectiveReadOnly.mq5`. Retain compiler version and complete log. Do not proceed if errors remain. For parity, run one **tester-only** authorized 2017-2020 development pass with its existing safety gates, a separately retained original tick tape and independently matched tester-clock signal timestamps. Compare full callback tape and virtual ledger via `python -B -m research.mt5_full_tick_oracle ... --native-ticks ... --native-ledger ...`.
4. Only after native compilation and safe demo setup, attach the new *read-only collector* to a live **DEMO** AUDUSD, USDCHF or USDJPY chart; explicitly enable it; use new filenames. Never attach it to a live or funded account. Keep exports PRIVATE.
5. Stage files locally, **never in GitHub**, with:
   `python -B -m research.prospective_tick_intake --ticks /private/trillzz_prospective_ticks.csv --spec /private/trillzz_prospective_specs.csv --out /private/staged_run_001 --symbol AUDUSD`
6. Independently reconcile timestamp convention and quote-event completeness to the platform's exported underlying tick source and confirm actual minimum-lot, margin, spread, commission and daily reset rules before any strategy is eligible. Acquire contemporaneously published macro-surprise vintages and freeze a full signal specification before testing fresh future outcomes.

**No-go:** Native compile, tick parity, genuine price data, first-release macro evidence, actual broker terms, positive after-cost expectancy and funded approval are ALL outstanding. Internal limits remain $1,000 gross notional; max $12.50 or 0.25% equity planned stop risk; $50 internal daily cap; $4,850 marked-equity floor; one open position. No order placement, risk increase, opening sealed years, funded deployment or merge to main.
