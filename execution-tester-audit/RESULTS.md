# EUR/USD v1 MT5 execution audit

**27 November 2026. Archived executions reconciled. Fresh Strategy Tester checks blocked before any trade. Paid challenge remains on hold.**

The fresh tests targeted January through March 2025 in a disposable portable terminal. The isolated terminal running outside the sandbox authenticated to MetaQuotes-Demo with terminal Expert Advisor trading disabled. It stalled after M1 synchronization without reaching a test trade. Online startup automatically populated later quotes in disposable broker caches. No quotes from November 2026 onward were inspected or used. The cache-only retry retained the development ticks and MT5 refused to start while disconnected. The instrumented EA compiled with zero errors and warnings. No account orders were sent, and no profiles from other bots were loaded. The current v1 source and binary were preserved.

The fallback reconciled the archived MetaQuotes-Demo v1 Phase 1 journal with its deal audit. This used 2025 Q1 only. The archived journal reports an EA load of 49,236 bytes, and the current workspace `.ex5` is 49,206 bytes. The recorded fills cannot establish exact-build runtime parity for the current binary. [Fresh startup logs](startup-evidence.log) · [Archived native order examples](archive-examples.log) · [Reconciled fills](archive-reconciliation.json)

| Check | Evidence and verdict |
|---|---|
| Bid and ask | **Archived pass.** All 20 buys filled at ask and all 13 sells at bid. All 11 journaled market closes used the correct opposite side. |
| Protective stop and target | **Archived pass.** All 33 requests had the stop on the loss side, 6–25 pips from entry, and the target two stop distances away. Seventeen stop-trigger events matched the recorded requested stop. Realized stop fills can differ from the trigger. |
| $12.50 planned risk and lot rounding | **Archived pass.** Using the fill-to-stop distance, $14/lot modeled commission and $5/lot slippage reserve, planned risk ranged from $11.20 to $12.48. For each of the 33 trades, the next 0.01-lot step exceeded $12.50. This is a sizing check. Gaps can push actual losses beyond planned risk. |
| Minimum-lot skip | **Arithmetic and source check pass. Runtime pending.** The current code checks the rounded volume against the venue minimum before submitting. A forced 0.20-lot minimum would have put all 33 archived orders over budget, starting at $16.20. The compiled probe applies that floor and would log `skip,minimum_volume`. No native branch event was observed. |
| Duplicate order prevention | **Restart runtime pending.** The archive shows 33 entries on 33 dates in normal operation. In the current source, `RefreshHistory()` rebuilds the London-day `entered` flag for matching symbol and magic number. `Run()` blocks entries if that flag, an active position, or an active order is present. The compiled probe resets v1 memory with a position still open and after a position closes, keeping tester account history intact. Neither simulation reached its restart checkpoint. |
| Open-position restart recovery | **Source-level failure.** `OnInit()` and `RefreshHistory()` do not recover `tracked_id` or `submitted_budget`. A matching open position can still be managed by `OwnPosition()`. The live post-fill risk recheck depends on a positive `submitted_budget`, and the close audit depends on `tracked_id`. Restarting discards both until a new qualifying entry is tracked. This is separate from duplicate suppression. [v1 source](../StellarLiteORB.mq5#L132) |

Representative archived orders use the broker server clock.

| Entry | Bid / ask | Fill | Stop | Lot | Planned risk |
|---|---|---|---|---:|---:|
| 2025-01-03 11:15:00 buy | 1.02932 / 1.02936 | 1.02936 | 1.02792 | 0.07 | $11.41 |
| 2025-01-08 11:00:00 sell | 1.03183 / 1.03187 | 1.03183 | 1.03292 | 0.09 | $11.52 |

## Reproduction

`Run.ps1` generates the tester presets in this folder. `-PrepareOnly` verifies setup and compiles the two probe configurations without connecting to a broker. The current cache-only launcher needs a tester environment that can initialize an already-synchronized isolated demo profile. Its startup blocker is recorded above. `build_probe.py` creates a tester-only copy of the unchanged v1 source. The `instrumented` scenario keeps the real demo minimum and exercises in-process reinitialization. The `minimum` scenario injects a 0.20-lot floor and leaves reinitialization off. A later actual terminal restart test requires a dedicated demo and explicit authorization for its test fills.

```powershell
.\execution-tester-audit\Run.ps1 baseline -PrepareOnly
.\execution-tester-audit\Run.ps1 instrumented -PrepareOnly
.\execution-tester-audit\Run.ps1 minimum -PrepareOnly
python -B execution-tester-audit/check_archive.py <archived-20261126-tester-journal> artifacts/stellar-phase1-audit.csv
```

## Paid challenge evidence still required

Recover risk and audit state around open orders and positions, exercise restart and minimum-lot cases in native MT5, and verify fees, spreads, lot constraints, calendar and order handling on a representative target-server demo. The original demo gate is 30 trading days and 20 reconciled entries. The strategy still needs 100 untouched executed observations, positive expectancy under baseline and stress, baseline profit factor of at least 1.20, and sequential completion of both phases on at least 60% of paths with at most 5% firm breaches within 180 weekdays. The archived v1 strategy failed the profitability screen. The rate differential stays parked pending synchronized timestamped samples for both two-year rates in both development blocks. [Project audit](../EURUSD-PROJECT-AUDIT.md) · [Rates preflight](../EURUSD-NEXT-CANDIDATE-PREFLIGHT.md)
