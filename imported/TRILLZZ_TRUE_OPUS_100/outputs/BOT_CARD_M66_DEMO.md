# Bot card: TRILLZZ_FN_SafeBody v2 (gold breakout), own demo terminal

Built 2026-11-27 by True Opus. **Demo only. Unproven:** it is running to collect live evidence, not because it is
validated.

| | |
|---|---|
| Terminal | `C:\TRILLZZ_MT5_BOT3` (portable; start with `START_BOT3_MT5.bat`). Separate from OPUS 1's live CVM terminal and its BOT2 terminal |
| EA file | `MQL5\Experts\TRILLZZ_OPUS\TRILLZZ_FN_SafeBody.ex5` (v2, sha 8c1ad195...; source `mql5_ea/TRILLZZ_FN_SafeBody.mq5`, compiled 0/0) |
| Market | XAUUSD, attach to any XAUUSD chart (it reads daily bars itself) |
| Trades | about 1-2 a month in history (10-day breakouts only); max 3 a week |
| Brain | Gold closes above its 10-day high: buy next day. Below its 10-day low: sell. Stop and target 2 x ATR14 |
| Safety | 0.5% risk per trade; 2% daily loss lock; permanent stop at -7% (FundedNext 8%); no Friday entries; flat Friday 21:45 server; no entry 2h before big USD news; waits for a gold spread under $0.50 after rollover (else skips the day); refuses real-money accounts |
| History (M66, sealed 061e82bd) | At FundedNext-like costs: +$2,071 2010-24 on $25k, but only +$264 in 2018-24. At the project's sealed costs: -$1,312. Beat random directions (p = 0.002) |
| Log | `C:\TRILLZZ_MT5_BOT3\MQL5\Files\TRILLZZ_OPUS\fn_body\events.csv` |

**Differences from the backtest (execution only, disclosed):**
- entry waits for a normal spread (up to 04:00 server);
- the news skip and the 7% permanent stop are added.

**What would count as live evidence:**
- a pre-agreed forward test of 6 months, judged with trillzz-forward-test;
- it is not a FundedNext candidate before that.
