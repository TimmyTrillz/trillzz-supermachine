# TB04 decision register

| Date | ID | Decision | Evidence or smallest dependency |
| --- | --- | --- | --- |
| 2026-12-12 | D003-01 | Freeze tests and market fixtures before corrections | `acceptance.sha256` pins both files. Red TAP precedes all overlay work. Originals unchanged. |
| 2026-12-12 | D003-02 | Keep the preliminary audit failure | A mistyped expected ledger digest caused the first recovery attempt to fail. The recorded Directive 002 digest and both reruns agree. |
| 2026-12-12 | D003-03 | Treat historical fills as scripted decisions on observed quotes | Complete original per-event equity tape was unavailable. Both independent mark traces agree and reconcile to the original ledger summaries. |
| 2026-12-12 | D003-04 | Keep protection separate from discretionary holding | Synthetic mirrored gap stops close at the first valid executable quote with adverse slippage. Invalid and disconnected quotes are ineligible. |
| 2026-12-12 | D003-05 | Require positive venue evidence before reopening admission | Read, write, rename, and crashed-submission cases fail closed. Duplicate tombstones survive reconciled restarts. |
| 2026-12-12 | D003-06 | Treat exact 30 seconds as unresolved | Dashboard evidence or FundedNext clarification required. Twenty percent warns and thirty percent is the threshold on positive recorded profit. |
| 2026-12-12 | D003-07 | Keep native at PREPARED | An authorised isolated environment and the returned no-order paper output are required. No native or broker parity claim. |
| 2026-12-12 | D003-08 | Keep Search D separate and blocked | A pinned read-only v0.14 source and include bundle is required. This directive did not run any strategy. |
