# TB04 Independent Replay | SENTINEL 005

12 December 2026 · Offline audit v1.0 · **HOLD for native parity**

## Decision register

I inspected the previous SENTINEL-004 decision, MT5-001 handoff, trial register, prior checks and pinned [Search D source](https://github.com/TimmyTrillz/trillzz-supermachine/tree/27a0650c9f1ce6a4f2879cb41817c5e3fe81069f/live/strategy-research/shared). All ten private GitHub blob IDs and file SHA-256 digests matched. The two Windows ZIPs were unavailable in the accessible workspace and searches. The supplied Windows paths point to the other machine. No remote code or job was changed. The prepared 005 directive is unsent.

SENTINEL reported 13/13 independent checks, two restart drills, original Search D 29/29 and 9/21, a matching 14,506-event trace and one prepared fixture. None of those Windows outputs was independently read. The counts below use our own suite. The original fee difference is consistent with the pinned code, but the first mismatch in the Windows trace remains unverified.

| Offline Python version | Prior original checks | Prior TB04 probes | Prior additional cycle cases | New observations |
|---|---|---|---|---|
| Pinned v0.14 | 29/29 | 2/21 with 17 failures and two exceptions | Not run | Both generic five-second close requests refused. No alert for 40% fast positive profit with one fast close in five. |
| Previous TB04 v1 | 29/29 | 21/21 | 8/8 | Same general timer and entry accounting. Exact-boundary review could suppress an already certain threshold. |
| Separate TB04 v2 test adapter | 29/29 | 21/21 | 8/8 | Dedicated protective route executed both stops. Split fee booking and pending-stop restart worked on the frozen artificial inputs. A definite threshold survives an ambiguous trade. |

The new tests use scripted inputs, separate from the Windows fixture. The original and v1 Python calls test permission to close. They do not emulate a complete execution engine. The original MQL paper code explicitly consults this timer for stops. The v2 general gate still refuses early discretionary exits. Only its separate protective path bypasses that timer.

## Trace and assumptions

Two independent synthetic EURUSD cases, 8 January 2030 at 10:00 UTC. No market sample. Each opens at 1.10000 with 0.10 lot. The adapter deducts $0.70 on entry, placing cash at $4,999.30 versus $5,000 without the entry fee. At five seconds the long exits at 1.09887 and the short at 1.10113. Each loses $11.30 before costs and $12.70 including both $0.70 fees. The two losses are separate fixtures. They illustrate accounting timing and are not estimates of trading performance. Actual broker fees and timing are unverified.

At 29,999 ms the positive-profit share is 40% and close count is 20%. At 30,000 ms strict and inclusive results are 0% and 40%. At 30,001 ms both give zero. A separate 40 / 10 / 50 profit example produces 40% strict and 50% inclusive. Both exceed 30%. v1 emitted review alone, v2 retained review, warning and threshold. The [FundedNext article dated 2 July 2026](https://help.fundednext.com/en/articles/14702484-understanding-the-quick-strike-parameter-on-fundednext) uses profitable trades by cycle, a 20% warning and a 30% threshold. The precise equality and time rounding need clarification. Fixtures assume recorded net cents. No stage enforcement or account simulation was performed.

The new adapter also withheld synthetic fills on disconnected, stale, zero, crossed and NaN quotes. A triggered but unexecutable stop survived restart and used the first scripted executable quote even after recovery. A failed first save prevented the synthetic open. A corrupted main state restored a halted backup. This does not establish crash safety after a later write fault, recovery of missing files, stale backup reconciliation, concurrency safety, or real fill handling. The v2 entry helper is deliberately limited to a single artificial position. It is not a general admission or sizing engine. Never use these test copies with real state.

## Native code inspection only

* PaperBroker.mqh Update gates both stops and targets through CanClose. RiskEngine.mqh sets 60 seconds. PaperBroker.mqh Close books both commission sides on exit. The native timestamps used here have second precision.
* TRZ_PaperShell.mq5 MarkActed adds the ID in memory and silently returns on file-open failure. Its caller can still open a simulated position. SaveState also omits the frozen reason. Durable reservation and state recovery need separate fault tests.
* Step calls Update and Check before gating new entries. Update skips nonpositive quotes, but MarkPrice and FlattenAll through Close lack an equivalent guard. Test invalid and stale marks during a kill separately. These observations do not establish runtime behaviour.

## Reproduction

Use Python 3.12.16 and the existing original SENTINEL-Search-D-v014.zip with SHA-256 2d615408fd7e62be0fb8241bfd9cb618d74caf2df41bba8b959891a91a656cd7. No private repository checkout or new market data is required if the original ZIP is available. The script works only in temporary copies. The generated state format is for tests only.

```
python -B replay.py ../../sentinel/SENTINEL-Search-D-v014.zip
```

Replace the ZIP path with its location. Compare stdout with replay.log. The previous baseline was also run via python -B replay.py --flat src from the MT5-001 directory. Native MT5 was neither compiled nor run. No strategies, trials, failed or abandoned trials, demo or live trades, account starts or holdouts. Historical P&L, profit factor and worst daily and total equity losses are unmeasured. Profitability, pass and breach fractions, survival and first cash receipt within 14 days remain unknown.

Next action is to match test IDs and replay both fixtures offline using the actual Windows evidence. The native comparison remains a separate isolated task.
