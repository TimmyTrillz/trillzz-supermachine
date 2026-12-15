# SENTINEL 007 · independent recovery and execution validation

15 December 2026 · **HOLD**

## Results and missing input

The D003 inputs produced six source rows and seven execution events, including the derived protective exit. A separate arithmetic reconstruction from the pinned CSV agrees with the offline replay on both fills, fees, cash and final equity. The original result has no live valuation at the stale event. The marked values there are the last known observation.

The chat attachment list was empty, and the workspace, local chat attachment cache and Downloads checks did not locate a v4 package or its verify.py. The package verification, Python execution, direct v4 comparison and v4 fault probes are blocked by the missing bundle. No executable or source was substituted.

The D006 all-three-store rollback remains previously observed against v3.1 only. The described v4 full rollback and execution-history-only rollback are unverified in this directive.

## Required v4 probes

| Probe | Required evidence |
| --- | --- |
| Process termination | Interrupt before durable stop observation, after observation and before reservation, after reservation and before effect, after effect and before local commit, then after commit and before acknowledgement. Check receipt counts, exact outstanding quantity, and the first valid executable quote after restart. |
| Lost acknowledgement | Distinguish accepted, partially filled, filled, canceled, rejected and unresolved. An unpaired acknowledgement or timeout must keep the intent fenced. Proven committed effects must survive without a duplicate. |
| Stale quote and adverse gap | Inject delayed, future, crossed, invalid and fresh executable BBO. Require long liquidation at bid and short liquidation at ask. Reject stale local valuation. Retain a verified crossing through a recovery quote. |
| Partial fill | Reconcile exact filled and remaining quantity, fees and separate execution IDs. A repeat callback or reconciliation may not consume any executed quantity twice. Do not release the risk fence while residual position is unresolved. |
| Competing recovery | Start independent processes from the same unresolved position. Allow only one fenced reconciler per authority cursor and position. Verify the authoritative effect count, not just exit codes. |
| Full rollback | Rewind all locally mutable stores to their pre-close states after a close. Supply an independently retained completed receipt or keep the intent fenced. |
| Execution history rollback with quote continuity | Complete a close, then revert the mutable execution history without reverting quote history or chronological time. Feed a newer valid quote with the position or liquidation intent as the same semantic identity. Check that the authority reports the position already closed and the original executed quantity is never sent twice. If authoritative status is unavailable, require an unresolved fence. This probe must not get its pass from rejecting an old quote timestamp. |

## Minimum evidence from an independent authority

An execution stream and position snapshot must be authenticated, complete through a monotonic high-water mark, and outside the rollback domain of all terminal-local journals. Bind account and venue context, symbol, direction, position identity, stable intent and idempotency key, order and deal IDs, exact timestamp and time basis, signed quantity, partial fills, prices, fees, status, and remaining quantity. Retain watermarks across restart and require evidence of final absence before treating possible submission as a non-event. Missing local files, callbacks, and fresh quotes supply no proof of no execution.

Stop reconstruction separately needs a durable stop-observation record or a trusted replayable quote stream with source timestamps, executable bid/ask and continuity. Treat loss of either stream as unresolved and fence new exposure while protection is uncertain. Previous sanitized archives supplied fixture traces, import summaries and mock receipts, with no authority-owned execution stream for this intent. Building another witness within the same failure domain leaves the evidence gap.

## Static architecture

| Existing source | Gap | Necessary change |
| --- | --- | --- |
| Search D PaperBroker.mqh lines 26–56 and RiskEngine.mqh line 140 | Synchronous local paper fills. Both stops and targets use the discretionary hold. Flatten calls Close directly. Costs are booked together at exit. | Separate stop detection, protected intent and verified execution. Apply the executable BBO and freshness checks to every exit route. Keep protection active independently of the discretionary hold and assign costs to the actual execution events. |
| Search D TRZ_PaperShell.mq5 lines 39–49, 69–94, 119–138 and 174–198 | Acted-file failure does not prevent a paper open. State is stored after open, publication failure only logs, and quote freshness has a tester bypass. Restart does not join to an authority-owned stream. | Put idempotency and early egress behind fencing that survives restart, use one consistent timestamped BBO and deterministic sequencing, and reconcile order/deal receipts and remaining position from the authenticated authority before enabling either entry route. |
| TB04005Paper.mq5 lines 45–103 and Journal005.mqh lines 5–48 | Fixture separates stop and holding behavior, checks journal publication and fences a pre-existing local run. Single-position fixture, local readback only, and no independently verified partial-fill or restart reconciliation. | Keep as paper scaffolding. Add authoritative receipt ingestion and a position reducer, writer fencing with durable authority-side idempotency, and replayable protection checkpoints. Bind the quote and execution streams independently. |

The current native architecture is useful for synthetic arithmetic and state-transition testing. Its existing interfaces cannot prove recovery under the two rollback scenarios. This conclusion is source-only.

## Commands and digests

From the original workspace root:

```powershell
$b = './mt5-validation'
node "$b/TB04-D007/reconcile-d003.mjs" "$b/TB04/native-prepared/tb04-paper-EURUSD.csv" "$b/TB04/native-prepared/tb04-paper-EURUSD-expected.json" "$b/TB04-D007/d003-results.json"
```

Output files are exclusive. For another run choose a new output filename. Intended v4 command in a freshly extracted folder, pending archive membership and digest validation: python -B verify.py.

- D003 frozen CSV SHA-256 ec851003406ef5c23a9e10e9ed77a38560ecdee606d0b1eeffdff663dedf603a
- D003 ordered input tape SHA-256 2c5056d846f9a962fab5d4ddd358d1d448f3f8c92216eb1f43f36c3eae0ec043
- D007 reconciliation source SHA-256 32d9aea1951cc33e726024a0126d6f38dbe86baaa9b43d3c5b435b499e44ae12
- D007 reconciliation output SHA-256 dc2438031baca0ab7997250589bb454cc62340b2b74d6723f3d832b9cdf7781f

No terminal was opened or compiled. No accounts, orders, deployments, holdouts or prior evidence were changed.
