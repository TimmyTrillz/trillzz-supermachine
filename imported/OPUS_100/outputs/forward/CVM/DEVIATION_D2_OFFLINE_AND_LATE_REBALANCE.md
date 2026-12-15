# Deviation D2: the CVM bot was offline and its December rebalance was late (found 2026-12-15)

- **How found:** True Opus reported it; OPUS 1 confirmed it read-only from the MT5 logs. MT5 was not touched.
- **Times:** PC time (UK) unless marked "server" (server = UK + 2 h).

## Timeline
| When | What the logs show |
|---|---|
| 30 Nov 19:59 | EA removed as MT5 shut down. No further MT5 logs until 11 Dec |
| **1 Dec 02:00 server** | **Scheduled rebalance missed** (MT5 was closed) |
| 11 Dec 15:40 | EA loaded for about 7 seconds, then MT5 shut down. No decision |
| 12 Dec 02:31 (Saturday) | EA loaded for about 45 seconds. It logged the December decision, stamped with the last server time, 11 Dec 23:59:59. Algo Trading was then switched off and MT5 closed |
| 12 Dec 02:35 onwards | MT5 restarted many times for automatic Strategy Tester runs. The EA was not loaded in any of them |
| 15 Dec 01:49 | MT5 opened again and started another automatic test (90% at 04:15) |
| 15 Dec 04:18 | Algo Trading switched on. Still no EA loaded at 04:18:47 |

## Cause
- **MT5 was closed** from 30 Nov to 11 Dec.
- **Wrong chart profile since 12 Dec:** the EA is saved on a chart in the **Default** profile. The newest profile folder is `TRZ_TESTER` (modified 15 Dec 01:49, when MT5 started), so MT5 appears to be open in that one. Who or what started the tester runs is not established.

## Effect
- **Selection:** the late December decision (signal month 2026-11) picked the same three positions as November: short EUR, long AUD, short CHF. No orders were needed or sent.
- **Replay on the logs copied 15 Dec:** 0 mismatches (2 selections, 3 entry checks, 3 stops).
- **Positions:** MT5 reported 3 open positions at its 15 Dec 01:50 sync. Their stop-losses were sent with the orders on 27 Nov; whether they are still set was not checked.
- **Protection gap:** the EA's daily (£100) and total (£300) account stops were **not running** while it was unloaded. Only the individual stop-losses protected the account.
- **Not known from the logs:** current profit, swap and equity.

## Against the sealed plan
- The plan set the first rebalance for the first weekday of December. It happened on 11 Dec server time, so the schedule was not met.
- The sealed fail rules cover a risk breach, an unexplained replay mismatch, or excess costs. None is shown by the logs, but the logs cannot show limits that were not being monitored.
- **Owner decision needed:** continue with D2 disclosed, or end the test. OPUS 1 suggests continuing, and counting the 6 months and 6 rebalances from the January 2027 rebalance.

## To restore it (owner only)
1. Wait for the running Strategy Tester job to finish.
2. In the main MT5: **File → Profiles → Default**.
3. Check that the EURUSD H1 chart shows TRILLZZ_FWD_CVM and that Algo Trading is green.
- **Expected:** no trades. The EA's "last month handled" marker is present in MT5's saved variables; if it were lost, the EA would redo November's signal, which selects the same three positions.

## Next deadline
- The January rebalance needs December's inputs row. If it is missing, the EA waits and then closes its positions on day 10 of January.

## Owner decision (2026-12-15, in chat)
- **"Yes, keep going".** The test continues with D2 disclosed. The 6 calendar months and 6 rebalances are counted from the **January 2027** rebalance, so the earliest judging date moves from about 2027-06-01 to about **2027-07-01**. EA, settings, policy and pass/fail rules are unchanged.

## Restored (2026-12-15)
- EA loaded at 04:24:44 UK; no removal logged at the last check. 3 positions, 0 pending orders, no new deals; replay 0 mismatches.
- **Cause of the tester runs and of the 04:21 closure,** as reported by True Opus in LANES.md (not checked by OPUS 1): another chat used the main terminal for Strategy Tester runs, and its guard closed MT5 when Algo Trading was switched on. The owner has since reserved the main terminal for CVM.
