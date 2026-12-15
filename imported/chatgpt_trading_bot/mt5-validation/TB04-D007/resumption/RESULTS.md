# D007 resumption · HOLD

The supplied JSON fallback decoded to the pinned original ZIP. All 22 member digests matched. Python 3.11.9 reproduced all six verifier outputs after CRLF normalization. The v4 suite emitted 24 PASS lines and two LIMIT lines. The separately pinned process driver reproduced the same feed, intent and mock execution ID across conflicting effects.

Both rollback limits were reproduced separately on untouched v4. Full rollback reissued the same close after restoring the old stream and trusted head. Execution-only rollback retained the accepted quote prefix and its watermark. The independently retained post-close commitment rejected the rewind. Letting the rewound mock authority issue a replacement head admitted a second simulated effect at 1743249606000 and 110018 points, after the first at 1743249605000 and 109908. Chronological time advanced.

The verifier-matched v4 trace agrees with the existing D007 checkpoint on seven event times and kinds, prices, fees, gross/net, cash, equity and remaining units. Net is −108 cents. The original D003 replay was not rerun.

## Offline candidate

The new Python module is a read-only reducer. It takes an already authenticated authority response bound to a fresh challenge and a retained non-rollback checkpoint. It checks lineage, time, intent, unique execution IDs, filled units and resulting position. Missing or unresolved receipts fence entries. A canceled partial leaves residual exposure for review. It never sends or reissues a close. It creates no additional local witness.

Seven tests passed, including duplicate and conflicting receipt deliveries, delayed acknowledgements, residual position after a partial fill, short-side reconciliation, stale and forked heads, and abrupt exit followed by two competing read-only recovery processes. The fixture parent alone modeled authority-side idempotency and held its effect counter. The tests demonstrate behavior under that contract. They do not authenticate a real authority, establish durable authority-side atomicity, or recover actual market execution.

## Remaining requirements

- A separately trusted execution authority must atomically bind the stable close key to one execution lineage and retain terminal and partial outcomes across its own restart and rollback. A newer quote alone carries no proof of a position or a receipt.
- The transport must authenticate source, response challenge, data coverage, exact effect and position fields, and lineage or ancestry against the external retained checkpoint before supplying the candidate's authenticated flag. No such integration was exercised.
- An independent quote cursor and durable stop observation must retain the crossing through a process failure. If observation was interrupted before ingestion, a source sequence gap requires HOLD until reconciled. The reducer does not dispatch protection or infer a missed quote.
- Untouched v4 only rejects partial receipts that conflict with its single-fill model. The candidate handles partial and short receipt reconciliation synthetically. Residual protection and genuine receipt semantics are unverified.

## Commands

From the fresh verifier directory:

```text
python -B verify.py
python -B fresh_process.py
python -B challenge4.py
```

From the D007 resumption directory:

```text
python -B reproduce_v4_limits.py bundle v4-independent-limits.json
python -B test_candidate.py
```

Archive SHA-256 769323fcf4f26bc73eaaa8f6934f5d28e55fa7e4b26ef9e254676c13e1fb246d.
Independent rollback result SHA-256 3b9edfafafe7e99b87dbbb79c9268d8f2b772b8668b3f2f3872f2088cdeeb5a4.
Seven-event comparison SHA-256 ff84871302a65d95b74a1766f8f45b1d97cd3248a52759540a06a42d13af69c9.
Recovery candidate SHA-256 7652c062e218f0319fbae662be02729107e44f7151050e0e6efc7aaf477f2ba3.
Candidate tests SHA-256 3a1d2e050d7deec1c4b1bad5cb6cea8099ee82df8be7227be8cf2a70db6a3b86.

No native work, account access, orders, deployment or holdout access occurred.
