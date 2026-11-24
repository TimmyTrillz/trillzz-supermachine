# Issue 22 — immediate three-strategy real-tick development batch

**Purpose: deliver actual one-day AUDUSD strategy outcomes without waiting for the November 25 three-pair prospective window.** No funded account access. This is a DEVELOPMENT smoke test, not independent alpha. The source Nov23 tape was already used in execution/cost engineering. Never call its profits out-of-sample.

## Pinned source and immediate command

Local Windows Codex already has the original 261385 native MetaQuotes-Demo AUDUSD callback CSV. Pin original source SHA256:

`170539b7a5028daa3e37f8db6fd8541cb42c7ca8e03073a97daead01b73d0900`

The original V3 EX5 remains untouched. Use the existing authorized local Windows Codex session, checkout branch `research/issue22-rapid-strategy-batch-20261124`. Read `research/rapid_strategy_batch_registration_20261124.json` and do not modify signal rule thresholds based on results.

Run the actual synthetic regression tests:

```powershell
python -B -m unittest tests.test_rapid_strategy_batch -v
```

Locate the PRIVATE original callback tape by its SHA256; use its actual pathname, not an invented example. Then run:

```powershell
python -B -m research.rapid_strategy_batch --callbacks "C:\ACTUAL\PRIVATE\issue15-full-day-callbacks.csv" --expected-source-sha256 170539b7a5028daa3e37f8db6fd8541cb42c7ca8e03073a97daead01b73d0900 > "C:\ACTUAL\PRIVATE\issue22-development-batch.json"
```

Replace both placeholders with genuine paths (no copying fake CSV samples). The source loader fails closed on wrong digest, wrong 261385 rows, time disorder, invalid quotes, wrong 2026-11-23 numeric server-day or incomplete native CSV schema. Read the output JSON and return all **18** run summaries, NOT just the best.

## Three independently stated hypotheses

1. `barrier_failed_acceptance`: after a completed 1-minute candle exceeds a predetermined 10-pip round-price grid by >=1 pip and closes >=1 pip back to the previous side, fade the apparent failed acceptance; maximum 0.6-pip closing spread, 15m stop/timeout. This is NOT 20-day trend breakout.
2. `anti_persistence_regime`: given 12 contiguous completed 1-minute returns with normalized adjacent product sum / return energy <= -0.35 and last move >=1pip, trade opposite most recent minute return. Hypothesis is negative return autocorrelation, NOT old bid/ask change pressure. 5m timeout.
3. `quote_arrival_acceleration`: current completed-minute actual quote callback count at least 3x median prior 10 minutes, absolute one-minute mid drift >=2pip and <=0.6 pip final spread; follow drift for max 15m. Tick count is activity proxy, NOT executed market volume. The overlap with old intraday-flow research must be disclosed.

**All three rules were frozen BEFORE running them on this one-day original tape.** Do not tune ANY parameter based on this source day.

## Shared fixed test conditions

- 0.01 lot = 1000 AUD, USD notional <=1000, one position per independent candidate account. **Do not add 18 P/L rows together** as if one shared account.
- Actual bid/ask, not midpoint fills; start AFTER minute completion, entry only on first observed tick >=t+1000ms and <=t+10000ms. Stop uses actual adverse quote/gap, not a risk-free limit-stop fill.
- Exit first quote at/beyond 5m/15m expiry or 40pip adverse stop, whichever occurs first. No fabricated exit if valid quote unavailable.
- Provisional $0.14 round-trip commission, 0/1/2 pip adverse slippage **each side**. Risk reserve 40pip stop + 20pip gap +2*slip +1.4pip fee, which is $6.14/$6.34/$6.54 at 0.01 lot.
- Internal $12.50/0.25% max risk, $50 daily pause, $4850 floor. Conservative no-reset within one-day development run; any float breach/stop overrun permanently blocks subsequent virtual entries. This is NOT an independent live broker stop or complete prop-firm day reset implementation.
- Each entry family has a same-timestamp **opposite-direction control**. Produce 3 families x 3 friction scenarios x 2 controls = **18** deterministic runs.

## What to return and decide today

Give per candidate and scenario: candidate count, actual settled trades, rejects, win rate, net USD, mean expectancy USD, profit factor, largest realized drawdown, stop vs time exits, risk halts, and identical-entry reversed-side controls. Include source hash and signal counts.

Decision: candidates with zero/small count are insufficient opportunity; candidates losing after $0.14+1pip-per-side costs are DEVELOPMENT REJECTS unless concrete independent economic justification suggests otherwise. Any apparently profitable one-day run is **only a lead for FUTURE separately registered unseen days**, not positive expectancy or funded readiness. Do not retune on the same data or sneak in sealed years.

Near-term separate pipeline: preserve prospective AUDUSD/AUDJPY/USDJPY source-window data collection for original cross-rate hypothesis. It does NOT block this immediate one-day strategy screening. No real/funded orders and no changes to V3.

Source vs model verification status: GitHub Actions unit tests cover synthetic causal signals and arithmetic, but actual user tape / P&L run remains pending until the local Windows Codex executes the command above. Stage report locally, commit only hashes and permitted redacted summary, not raw private data.