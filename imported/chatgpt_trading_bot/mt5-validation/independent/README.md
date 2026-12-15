# Independent validation infrastructure · Directive 002

This layer runs offline through Node.js 24 and PowerShell 7. It adds no trading API, broker session or candidate strategy. The original MQL5 sources, EX5 and 21-check native test record remain preserved in the parent validation folder.

## Components

| File | Purpose |
| --- | --- |
| [account.mjs](account.mjs) | Configurable UTC offset schedules and reset minute, 23/25-hour days, complete-watermark checks, duplicate-deal validation, balance checkpoints, and daily P&L including costs and full current floating P&L |
| [reservations.mjs](reservations.mjs) | Checksummed and atomically replaced state, single writer fencing, duplicate intent tombstones, group and total risk caps, and positive restart reconciliation before admitting new risk |
| [replay.mjs](replay.mjs) | Causal bid/ask playback with adverse fills, spread, commission, rollover swap, floating equity, gaps through stops, stale quotes, disconnections, and daily and all-time drawdown |
| [quality.mjs](quality.mjs) | Quote provenance, chronological and spread checks, gaps, and separate native MT5 Model 4 journal classification |
| [parity.mjs](parity.mjs) and [run.mjs](run.mjs) | English MT5 HTML Deals importer and command-line comparisons of fill count, UTC time, side, effect, quantity, price, costs, profit and balance |
| [fundednext.mjs](fundednext.mjs) | Versioned rules for loss limits, cohort-specific phase targets and day counts, Quick Strike, EA entitlement, and reward-cycle checks |
| [Stage-DemoProfile.ps1](Stage-DemoProfile.ps1) and [Invoke-IsolatedTester.ps1](Invoke-IsolatedTester.ps1) | Account-free portable staging and a pinned, demo-only, local-agent native Model 4 launcher |
| [validation.test.mjs](validation.test.mjs) | Executable accounting, reservation, crash-state, clock, replay, rules and parity tests |

## Account and execution contracts

- Account amounts are integer cents. History coverage and its watermark must come from a trusted account-history provider. Deal timestamps are UTC milliseconds, with stable IDs and signed cash components. Open positions contribute their full floating P&L across midnight. Cash movements are tracked separately and send the rules result to manual review.
- Offset schedules state verified UTC cutover instants and must cover the start and end of every evaluated broker day. The FundedNext adapter verifies that the offsets are UTC+2 or UTC+3 and uses a midnight reset. Confirm the actual switch dates using the relevant broker or dashboard before running a rule assessment. The adapter keeps at-limit entry blocking separate from a confirmed breach. Check account-specific entitlements, purchase/reset cohort, add-ons and payout option before relying on the public terms. [Daily P&L calculation](https://help.fundednext.com/en/articles/8019811-how-can-i-calculate-the-daily-loss-limit) · [Server clock](https://help.fundednext.com/en/articles/8394309-when-does-the-daily-loss-limit-reset-with-fundednext-cfd) · [Trading-day cohorts](https://help.fundednext.com/en/articles/8019803-what-are-the-minimum-trading-days-in-fundednext-challenges) · [Reward cycles](https://help.fundednext.com/en/articles/10701585-how-often-will-i-receive-my-performance-reward)
- The reservation store requires stable intent IDs and authoritative, complete snapshots tied to the same account. Persist the reservation and record an uncertain submission before any future submitter can send. A mere absence cannot release a sent or uncertain intent. Treat a stale lock, corrupted file or unknown active exposure as fenced and reconcile against verified external records. Windows file data is synced, but directory sync is unavailable through this implementation. Use a local durable filesystem for runtime state and independently reconcile after restart.
- Replay expects one symbol and integer price points for each run. A buy pays ask and sells at bid; a short sells at bid and buys back at ask. Costs and units are configured explicitly. A stop uses the first executable liquidation-side quote after a gap, plus adverse slippage. After a disconnection, a reconnect requires a fresh quote before simulating another fill. Swap events use a supplied broker rollover schedule and multiplier. The accrual mode includes swap in floating equity and books it at exit; posted mode books it immediately. Margin, partial fills, cross-currency conversion and portfolio-wide market-data clocks require separate validation.
- The native journal can report that Model 4 ran, identify a real-tick start, or disclose fallback into generated ticks. A reported mode or a history-quality percentage alone cannot prove that every tick was observed. The archive importer knows the report's time granularity and refuses an ambiguous wall clock or unsupported deal effect. The comparator uses positional deal pairing and explicit tolerances. Extra cash rows, missing fills and price, cost or balance differences remain visible.

## Reproduce the verified offline run

Run these from this folder and use fresh output files:

```powershell
node --test ./validation.test.mjs
node ./run.mjs replay ./data/xauusd-smoke-plan.json ./data/XAUUSD-2017-12-07-13Z.json ./data/XAUUSD-2017-12-07.bi5 ./replay-new.json
./Invoke-IsolatedTester.ps1 -PlanPath ./mt5-smoke-plan.json
```

The historical sample came from a local archive of Dukascopy XAUUSD quotes. [Dukascopy's format](https://wiki.dukascopy.com/en/development/data-export/) specifies compressed, UTC-stamped bid/ask records. The decoder and replay both check independently pinned hashes. The 13:00–14:00 UTC slice on 7 December 2017 contains **14,502 observed ticks**, with zero generated or unknown ticks and no gap over 10 seconds. Maximum interquote gap was 3.216 seconds. Four fixed fixture fills produced $0.60 commission, a $1.19 net loss and $1.56 maximum peak-to-trough equity drawdown under the configured costs. This hour is too short to exercise rollover. Triple swap, day reset and stale-price behavior are covered by synthetic fixtures. [Replay ledger](evidence/xauusd-observed-2017-12-07-13Z-8712ee3d.json)

The importer parsed 110 trade deals each from two archived native MT5 reports. This validates the report schema path. Matching deal accounting and deliberate fee/price mismatches were exercised with test fixtures. No genuine like-for-like parity claim was made on the archived reports. [Import check](evidence/archived-mt5-import-check-2026-12-12.json)

Once the same plan, symbol, time basis and inputs have run in both engines, use:

```powershell
node ./run.mjs compare ./parity-config.json ./replay-ledger.json ./tester.htm ./parity-new.json
```

The comparison config supplies `instrument` with `symbol`, `priceDigits` and `volumeDigits`, a `clock` schedule, and optional `tolerances` for time, price and cash. `volumeDigits` maps native lots to integer replay units. The default 999 ms tolerance accommodates reports with whole-second timestamps. Use a narrower tolerance when the source includes subsecond times.

## Minimum action for the native demo

A fresh build-6410 portable directory was staged from the previously tested isolated binaries at `C:\Users\joshp\AppData\Local\Temp\TJ-MT5-Independent-Demo-75ad31ae`. No account database, credentials or chart profile were copied. Open `Open-Isolated-Demo.cmd`, choose **Login to Trade Account** for an existing **MetaQuotes-Demo** account, wait for successful authorization, then close that isolated copy of MT5. If there is no existing demo, stop there. Account creation is outside this directive.

Once authorized, run the pinned smoke plan with `-ProfileDirectory <staged directory> -Run`. The launcher requires saved demo account state and matching recent demo authorization in that profile. It starts only that portable binary, stages a unique EX5 and optional SET, uses a dedicated local agent port, disables live EA trading, DLLs, remote and cloud agents, and captures the specific run's report and appended tester journal. It keeps no account secrets in its plan or INI. [Native MT5 startup and tester options](https://www.metatrader5.com/en/terminal/help/start_advanced/start)

The prepare-only mode succeeded. The unsigned-in profile was rejected before process launch. Native real-tick evidence and true replay-to-tester parity remain pending the isolated demo authorization and matching run inputs. FundedNext account-profile facts and a frozen APEX candidate remain unverified.
