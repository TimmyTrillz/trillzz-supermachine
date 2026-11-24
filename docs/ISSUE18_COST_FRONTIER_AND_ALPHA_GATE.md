# Issue #18: after-cost opportunity preflight — NO trade signals, NO strategy edge

## Verified current baseline, not a strategy result

The local Windows team reported V3 native MetaEditor build 6327 **0 compiler errors/0 warnings**, disabled OnInit refusal, full-day real-tick native tester 2026-11-23 MetaQuotes-Demo AUDUSD H1, **261,385/261,385** callback equality to frozen V2, **2/2** Python-native V3 ledger parity and **13,422** unchanged-but-valid Bid/Ask quote observations. One deliberately synthetic signal produced **-$0.01** virtual P/L at **$0.10** modeled fee. This is the virtual execution research **engineering** baseline, not a winning bot. Source/account tick tape is private to `LAPTOP-LRE6PSA8`.

**A correction to the next alpha experiments:** Stellar Lite's currently published CFDs rules charge **$7 per standard lot per SIDE** for Forex. A 0.01-lot round trip is `2 × $7 × 0.01 = $0.14`, not the V3 research EA's `$0.10`. Keep V3 frozen for parity. Any strategy P/L claiming FundedNext comparability must use at least the provisional $0.14 commission and realistic Bid/Ask, slippage, variable spreads, swap and financing when relevant, plus real broker contract details. Source: https://fundednext.com/general-rules/cfds/symbols-and-conditions .

Under the *internal* $1,000 gross USD notional cap, 0.01 AUDUSD lot represents 1,000 AUD and ~$0.10/pip. Stellar Lite publicly lists 8% Phase 1 target (~$400 for $5K), and 4% Phase 2 (~$200), with 4% daily and 8% overall firm losses. These are NOT permission to relax stricter internal $50/day, $4,850 floor, $12.50/0.25% stop risk, one-position controls; the exact owned account, add-on permissions, platform contract and daily reset remain unverified. At $0.10/pip, $400 needs **4,000 net pips** of cumulative profits. This is a feasibility hurdle, not a target-return promise. Source https://fundednext.com/api_docs/cfds/stellar-lite .

## What was built and actually tested

`research/clock_cost_frontier.py` is a strict **source-hash pinned** after-cost AUDUSD opportunity preflight using the existing 261,385-observation *2026-11-23 demo* native tick tape. `tests/test_clock_cost_frontier.py` contains **13 actually executed tests, all passing**. It does not transmit or download private data.

Scope is deliberately narrow, pre-committed BEFORE seeing this run's cost results:
- One scheduled entry **on each server-clock hour**, use first actual valid tick at/after scheduled second, no more than 60 seconds late.
- Fixed exit horizons of **5, 15 and 60 minutes**; one 0.01 AUD lot; $1,000 USD gross notional cap.
- Exact observed entry/exit Bid/Ask (no midpoint fill), $0.14 provisional round-trip commission, and **0 / 1 / 2 pips additional slippage PER SIDE**.
- Evaluate fixed always-long, fixed always-short controls, and `hindsight_opt_out_oracle`: **at each entry it uses future price to choose long, short, or no trade**. The oracle is NOT a signal, cannot be traded, and does NOT upper-bound arbitrary flexible entry/exit strategies; it only describes this frozen fixed-clock opportunity set. The nine reported scenario rows are **cost/horizon sensitivity**, NOT nine independently discovered profitable models.
- No stop loss, day-level guard, news filters, swap, market-impact/execution-latency or broker-correct slippage model is included. Consequently no result is a valid backtest or independent after-cost profitability estimate.

## Execute now in LOCAL Windows Codex (NOT cloud)

1. Keep V3 native source, EX5 and original full-day callback tape frozen. Verify original tape SHA-256 exactly: `170539b7a5028daa3e37f8db6fd8541cb42c7ca8e03073a97daead01b73d0900`.
2. Checkout `research/issue18-cost-frontier-20261124`, pin its commit. Run the 13 deterministic tests:
   ```powershell
   python -B -m unittest tests.test_clock_cost_frontier -v
   ```
3. Execute against **actual existing locally stored** 2026-11-23 native V3 or identical V2 callback tape (do not guess the private path; find by reported SHA-256):
   ```powershell
   python -B -m research.clock_cost_frontier --callbacks "C:\\ACTUAL\\PRIVATE\\issue15-callbacks.csv" --server-day-start-ms 1795392000000 --expected-source-sha256 170539b7a5028daa3e37f8db6fd8541cb42c7ca8e03073a97daead01b73d0900 > "C:\\ACTUAL\\PRIVATE\\issue18-cost-frontier.json"
   ```
4. Return: exact source hash, 2026-11-23 native clock, per-horizon/per-cost eligible entries, omitted entries, exact fixed-long/short aggregate and hindsight-only opt-out totals, availability/spread distributions from observed entries, and any failed integrity gate. **No claim of strategy returns, profits or account trades.** Keep 261k raw source ticks PRIVATE.
5. Interpret: if plausible move sizes cannot cover spreads + 1.4-pip commission + slippage even with hindsight direction, abandon that fixed-clock **horizon** (not all possible models). If they can, that merely permits a *new preregistered non-hindsight predictive rule* with economic mechanism and a **future independent-day holdout**; it is NOT evidence of alpha.
6. Move to proper alpha once capacity measured. Avoid previously rejected trend continuity, shock fading, H1 local-hours, H4 relative-strength, D1 breakout and ETF lagged-risk copies (see `research/strategy_registry.json`). Prospective public economic-surprise mechanism remains separately registered in `research/alpha_registration_20261120.json` but **cannot be claimed tested** without timestamped point-in-time forecasts, actual first releases and a valid feed clock.
7. Do not open previously sealed 2014–16 or 2021+ historical STRATEGY returns as a workaround, do not retune parameters on Nov23's known demo day, do not modify V3, raise risk or connect FundedNext. **Only future truly independent days can validate an alpha claim.**

## Acceptance status

- V3 `NATIVE_COMPILE/REAL_TICK_PARITY`: PASS, **as reported by owner**, original local files not independently accessed by this chat.
- Cost frontier exact code/regression tests: PASS 13/13, tested source and GitHub published Git blobs reconciled.
- Cost frontier on original private 261,385-tick tape: **NOT YET EXECUTED**.
- Validated new after-cost positive-expectancy strategy: **NONE**.
- Funded deployment: **NO_GO**.
