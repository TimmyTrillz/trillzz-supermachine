# SENTINEL 005 · independent execution audit

12 December 2026 · Native parity **HOLD / PREPARED**

## Reproduction and test-ID reconciliation

The attached 005 archive SHA-256 is 4ede18bc05f6ba2350e592e3a4963484de40d26ebc977cea9f11661b7dea3df3. All 15 listed member hashes matched. The runner verified all ten original Search D SHA-256 values and Git blob IDs before making disposable v1 and v2 copies. The 213-line transcript matched all behavioral output. Six generated-source digest lines differed because Windows wrote CRLF. LF normalization recovered all six supplied digests exactly. Local runs used Python 3.11.9, Node 24.19.0 and PowerShell 7.7.0. Python 3.12.16 is the auditor's reported runtime.

| Executed suite | Original Search D v0.14 | Auditor v1 | Auditor v2 |
| --- | --- | --- | --- |
| Original tests, executed separately on each model | 29/29 | 29/29 | 29/29 |
| Auditor's 21 named probes | 2 pass, 17 fail, 2 errors | 21/21 | 21/21 |
| Additional eight cycle tests | Out of scope | 8/8 | 8/8 |
| D004 Windows 21 checks | 9 pass, 12 fail | Out of scope | Out of scope |

See suite-reconciliation.json for A01–A21 and W01–W21 with input, expected behavior, actual result and cross-references. The original auditor exceptions were zero pip and a missing stored field. The Windows checks counted the zero-pip throw as a failed controlled refusal. Its stop-crossing, disconnected, stale, missing and zero-quote cases are mainly absent from the A-series. The auditor includes more numeric and symbol validation, a floating kill and multiple Quick Strike cases. Adapter probes are separate from both denominators.

## Matched fixtures and first divergences

| Fixture and implementation | Opening price / fee / balance / equity | +5 s result | Net |
| --- | --- | --- | --- |
| LOCK long and short, original and v1 | 1.10000 / $0 booked / $5,000.00 / $4,998.70 | Close gate false; $4,989.00 marked equity | No exit or net observed |
| LOCK long, v2 and independent | 1.10000 / $0.70 / $4,999.30 / $4,998.00 | Sell at 1.09887, fee $0.70, equity $4,987.30 | −$12.70 |
| LOCK short, v2 and independent | 1.10000 / $0.70 / $4,999.30 / $4,998.00 | Buy at 1.10113, fee $0.70, equity $4,987.30 | −$12.70 |
| D003 EURUSD, original and v1 | 1.10006 / $0 booked / $5,000.00 / $4,999.94 | Close gate false; $4,999.04 marked equity | No exit or net observed |
| D003 EURUSD, v2 | 1.10006 / $0.05 / $4,999.95 / $4,999.89 | Sell at 1.09907, fee $0.70, equity $4,998.26 | −$1.74 |
| D003 EURUSD, independent | 1.10006 / $0.05 / $4,999.95 / $4,999.89 | Sell at 1.09908, fee $0.05, equity $4,998.92 | −$1.08 |

LOCK opens 2030-01-08 at 10:00:00 UTC and D003 opens 2025-03-29 at 12:00:00 UTC. Protective decisions occur at +5.000 s and the discretionary hold stays in effect. Both original/v1 account interfaces first diverge at entry fee booking on both fixtures. Their generic close gates were exercised directly. MQL dispatch is a static observation. For v2 versus independent D003, entry price, fee, time, balance and equity agree. At the exit, v2's fixed three points and $0.70 differ from the frozen fixture's two points and $0.05. The $0.66 change is $0.01 in price plus $0.65 in commission.

LOCK pins the filled opening price but not an opening BBO. Both models use the synthetic augmentation 1.09987/1.09997 for the long and 1.10003/1.10013 for the short. D003 remains unchanged. The profits and losses above are fixture accounting.

## Persistence, recovery and quote findings

| Fault | Direct v2 observation |
| --- | --- |
| First reservation save fails | No open returned or recorded in memory. |
| Second save fails after successful reservation | The call returned false, but memory held the position and had deducted commission. The restarted account lacked the position, was not halted and admitted an unrelated ID without reconciliation. The original ID stayed blocked. |
| Close write fails | Returned a priced close and net despite the disk still retaining the open. |
| Crash after simulated external close receipt, before local commit | Child exited at the intended checkpoint. Restart emitted the same close again. The authoritative close receipt must be reconciled first. |
| Stale backup after committed close | Corrupt primary selected a halted backup with an old open. It blocked entries, then tick handling emitted the same close again. |
| Clean committed close | A repeated tick returned no fill. |
| Offline, stale, zero or NaN quote | No fill. A validated breached but unexecutable quotation latched protection. After restart, the first executable quote closed at the recovery price. |

Freshness and connection indicators are injected in these Python tests. A real clock/feed adapter was outside scope. The earlier independent engine handles ordinary gaps but does not model a separate executable flag on a valid BBO or authoritative native receipts. No missing fill was reconstructed as if it had occurred.

For the $40 at 10,000 ms, $10 at exactly 30,000 ms and $50 at 90,000 ms cohort, strict and inclusive Quick Strike shares are 40% and 50%. The v1 emitted review only. The v2 emitted review, warning and threshold. The independent D005 adapter preserves both definite flags from the lower bound. Raw millisecond times and the 29,999/30,000/30,001 ms probes are included. The firm still needs to confirm exact equality and timestamp rounding. [FundedNext Quick Strike](https://help.fundednext.com/en/articles/14702484-understanding-the-quick-strike-parameter-on-fundednext)

## Static native preparation

Source inspection shows the original native MarkActed mutates memory before checking the file, and the caller can continue to Open. Its stop and target calls both use CanClose. Direct flatten calls Close without the stop loop's nonpositive-quote guard. Both commission sides are booked on exit. Native time stamps in these paths are whole seconds. SaveState's publication error logs without fencing, and startup has no checked position/receipt reconciliation. See the pinned Search D PaperBroker.mqh, RiskEngine.mqh and TRZ_PaperShell.mq5.

The isolated paper-only source and diff check journal writes and readback, fence a pre-existing or uncertain journal, require executable quotes, separate protective routing from discretionary holding, use millisecond fixture timestamps and charge each side once. They include separate Quick Strike review and definite flags, two mirrored synthetic EURUSD tapes and their expected event ledgers. The intended behavior is to fence an uncertain close pending authoritative reconciliation. FileFlush and readback do not verify physical disk durability. These sources are uncompiled and unrun. The smallest native dependency is a separately authorised isolated compile/run plus an authoritative receipt interface for restart testing. No terminal, native compile or deployment occurred.

## Preserved evidence and delivery

Directive 003 and 004 archive bytes matched their existing hashes. D005 includes the prior red results, digest correction, hashes, reconstruction input plan, algorithm and newly generated 14,506-event trace. SHA-256 of JSON.stringify(orderedMarks) is 25f177477fbf71f0d1630421e930f5f7ac7f62a00ba86574075a7b6550f08af3. The raw BI5 and decoded tick bytes remain in the original workspace under their recorded pins. Historical native evidence is separate. Raw account reports, private identifiers, credentials and terminal profiles are excluded.

This Codex chat exposes attachment actions only for Git worktrees and pull requests. A binary upload route was unavailable. The local evidence ZIPs were retained without publishing them to another service.
