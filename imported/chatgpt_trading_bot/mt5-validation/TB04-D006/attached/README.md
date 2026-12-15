# TB04 Independent Replay | SENTINEL 006

12 December 2026 · Standalone Python paper reference v3.1 · **HOLD for native parity and any deployment**

## Decision register

**Reject v2 for restart safety.** I reproduced all four reported symptoms on the pinned 005 adapter. An entry reservation survived but its position did not, so a new key was admitted after restart. A failed close save returned a simulated fill. A forced process exit after the simulated effect allowed a second close. Restoring an older open position from backup allowed another close despite a halt flag. See red.py and red.log. The process marker represents a simulated effect, not a broker confirmation.

**v3.1 is a separate reference implementation.** It does not modify v2, MT5, Search D or OMNI. It journals an intent, creates a separate mock receipt, and confirms the matching local record before returning a fill. The third SQLite file stores simulated receipt digests. An incomplete reservation with no receipt stays blocked. A matching receipt allows explicit reconciliation without generating another fill. A stale or conflicting history blocks the reference. Only single-position, whole-fill EURUSD fixtures are supported. No autonomous signal generation or execution API is present.

| Offline check | Observed result |
|---|---|
| Prior suite | The previous 005 replay log reproduced byte for byte on its pinned inputs. Its 29 and 21 checks apply to the earlier versions. SENTINEL reports its own 21 checks are different. The Windows per-ID map was unavailable. |
| LOCK | Separate long and short at five seconds both net −1,270 cents, including 70 cents each side. The five-second protection is independent of a discretionary timer. Alternate synthetic costs and size yield −249 cents. |
| Faults | Fourteen child-process exits across entry and close, including two checkpoint gaps. Each produced the expected recovery or refusal. Failed confirmations returned no new fill. In each four-process race there was one successful operation. |
| Rollback | Initial two-file model accepted joint rewind. With the added witness, joint rewind of local plus receipt files is refused. Rewinding all three still permits a duplicate simulated close. This deliberately failing control demonstrates why a separate trust source matters. |
| Timing | Synthetic 29,999 / 30,000 / 30,001 ms checks passed. Mixed 40% strict and 50% inclusive retained both flags and boundary review. Exact firm rounding remains unresolved. |
| D003 | SENTINEL reports −174 cents in v2 against −108 cents independently, a 66-cent difference. The D003 fixture, original report, settings and ledgers were not accessible. No D003 result was reconstructed or back-solved. |

The tests compare a model with its own generated receipts. The three stores are local to one test environment. A matching local digest cannot authenticate a broker fill. Process termination does not demonstrate power-loss durability. The reference cannot replace missing market data or reconstruct a stop tick lost before reservation without replay. It assumes strictly increasing millisecond times, no partial fills and exact cents. It rejects sub-cent values. Repeated timestamps, concurrent positions, actual native restarts, broker-side protection, and independent reconciliation require separate tests. While blocked, this offline model performs no actions. It must never be used as the sole protective control for a live position.

## Inputs and scope

Read prior TB04 handoff, lock and source, recovered trial register, last APEX budget snapshot, OMNI-002 summary and TJ's SENTINEL 005 report. OMNI's external-checkpoint work informed the negative control only. No transfer of reported OMNI test results. The original Windows 003–005 ZIPs, the 14,506-event digest, native diff and compilation remain unverified. No remote process status assumed.

No market period tested. LOCK uses synthetic elapsed milliseconds on 8 January 2030 relative to 10:00 UTC. The two separate fixed losses are engineering fixtures. No strategy or account starts, no new registrations, attempts, failures or abandonments, no demo or live trades, no holdout opened. Net trading P&L, profit factor, daily and total equity loss, profitability, challenge pass, breach, survival, first cash within 14 days and net payout are all unmeasured. The separate APEX snapshot showed 18 local slots and zero remote authority. No trial authority was used here.

## Reproduction

Python 3.12.16, standard library, Linux. Extract into a clean folder. These commands create only disposable test data and comparison logs. Run the main v3.1 checks without any additional inputs.

```bash
sha256sum -c SHA256SUMS
python -B test.py > repeat.log
cmp repeat.log tests.log
python -B reference.py lock.json > repeat.json
cmp repeat.json lock_trace.json
python -B initial/test.py > initial-repeat.log
cmp initial-repeat.log initial/tests.log
```

The earlier reproduction used python -B replay.py ../../sentinel/SENTINEL-Search-D-v014.zip from s5/bundle. The v2 failure demonstration used the following command from s6/bundle. The original pinned archives are required only for that demonstration.

```bash
python -B red.py ../../TB04-SENTINEL-005.zip ../../sentinel/SENTINEL-Search-D-v014.zip
```

## Exchange format

Use lock.json as a schema example. Integers represent USD cents, EUR base units, elapsed milliseconds and price points divided by point_scale. Entry is the actual filled entry, including any entry slippage. Entry and exit fees are total per fill in cents. Stop fills apply exit_slip_points adversely to the first executable bid for a long or ask for a short. Pass fresh, online and executable as explicit booleans. A stale or disconnected input raises a refusal. A valid stop trigger without execution records pending protection. No cost defaults or inferred D003 values. The reference reports cash and event prices, not a continuous equity trace. A full equity comparison requires the original engine's quote ledger.

Next step is the unsent SENTINEL-006.txt. It asks for a short inline record of D003 so no file transfer or remote access is needed.
