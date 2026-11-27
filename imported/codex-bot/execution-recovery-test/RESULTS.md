# EUR/USD v1 restart recovery test

**27 November 2026. Both restart assertions and the forced minimum-lot assertion passed in native MT5.**

The test used EUR/USD on M15 in real-tick mode, with a $5,000 simulated account and the saved Phase 1 settings. The EA ran from January through March 2025. Both final runs used the rebuilt EA and the restored archive. SHA-256 checks after each run matched the archived 2024 and 2025 M1 bar files and all three Q1 2025 tick files. The isolated MetaQuotes-Demo terminal disabled account EA trading, remote agents and cloud agents. The original v1 files, live accounts, other bots and original Stellar Lite gates were preserved.

| Check | Native result |
|---|---|
| Restart while open | **Pass.** At 08:45:03 London on 10 January, MT5 restored position 10, the original $12.50 budget, the 1.03085 opening fill, the 1.03002 stop, 0.12 lots and the original deal time. Order submissions stayed at 5 across reinitialization. |
| Restart after close on the same London day | **Pass.** At 09:01:28 London the position was flat. The EA restored its same-day entry flag from history before the final entry window. Order submissions stayed at 5 across reinitialization. The quarter finished with 33 submissions and zero same-day duplicates. |
| Forced minimum lot above $12.50 | **Pass.** A 0.20-lot floor caused 41 valid signals to skip, with zero orders submitted. The forced minimum would have risked $15.80–$41.60. |

[Restart native journal](restart-dedicated-agent.log) · [Minimum-lot native journal](minimum-dedicated-agent.log) · [Final compile log](checkpoint-compile.log)

## Startup blocker and EA failure

The cache-only starts failed before EA initialization because MT5 required synchronization with its trade server. The synchronized default-port starts then reached the local agent, which returned `tester agent authorization error` on port 3000. Neither of those was an EA assertion failure. A dedicated local port let the agent load the EA. [Cache-only restart journal](restart-cache-only-native.log) · [Default-port restart journal](restart-journal.log) · [Default-port minimum journal](minimum-journal.log)

The first run on a dedicated port reached the EA and produced a distinct failure. The `excursion_checkpoint_failed` lock fired after the first fill, before the restart fixture. The recovery copy now appends and flushes complete checkpoint records, including a cleared-state record. It reads the last complete record after reinitialization. The earlier journal is retained with its failed summary. [Checkpoint failure journal](restart-checkpoint-failure.log)

## Scope

The restart fixture resets volatile EA state and reruns initialization inside one native Strategy Tester run. MT5 retains the position ledger and local checkpoint file. This demonstrates EA reinitialization. A terminal process restart, target-server execution and strategy profitability remain outside this result. November 2026 onward was excluded from test execution and analysis. MetaTrader can cache newer history during broker synchronization. Such cache files are excluded from all evidence and hashes.

## Reproduction

Launch the original saved preset in a disposable synchronized tester, then run the dedicated-agent retry with an unused local port. The retry script checks it is operating in the project's isolated `.mt5/orb-recovery-*` directory. `-RestoreSnapshot` recopies the archived M1 bars and Q1 tick files and records their post-run integrity.

```powershell
.\execution-recovery-test\retry-agent.ps1 -WarmedLab '<isolated-lab>' -Scenario restart -LocalAgentPort 31045 -RestoreSnapshot
.\execution-recovery-test\retry-agent.ps1 -WarmedLab '<isolated-lab>' -Scenario minimum -LocalAgentPort 31044 -RestoreSnapshot
```

The original after-cost profitability, sequential-phase and demo gates remain in force. [Project audit](../EURUSD-PROJECT-AUDIT.md)
