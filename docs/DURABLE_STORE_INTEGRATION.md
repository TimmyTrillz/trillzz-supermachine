# Durable store integration

The integration starts at Codex `40d3184` and includes both Claude audit commits through `aa6f057`. Claude's [audit report](../audit/CLAUDE_AUDIT_DURABLE_D1.md) records the original defects and pre-fix evidence.

All seven store defects now have passing regressions. Stored loss values must be finite and nonnegative; nonfinite equity and malformed state are rejected; duplicate state rows cannot erase a halt; loss revisions supersede older observations; and reservation admission cannot bypass a protective halt. The underlying tests also check rollback on an exception, a worker killed before commit, persist-and-reopen recovery, concurrent admission, and double settlement.

The loss-state hook now receives the optional proposal. Corrupt loss state blocks both modes. A verified observation with no proposal can transition known exposure from pending to open and then to closed while the loss account is halted or has a pending position. Incomplete or inconsistent exposure still blocks. A combined reconciliation-and-proposal request is rejected atomically in those protective states, without consuming the observation revision or transitioning the existing reservation. The generic base store refuses a durable loss database, so callers cannot sidestep the subclass admission check by reopening that database through the base store. Broker reservation reconciliation does not settle the separate simulated P/L position or clear the loss halt.

## Verification

Python 3.12.14 ran 115 tests with both private archives present. There were 114 passes, zero unexpected failures, zero errors, zero skipped tests and one expected failure. All three private-data tests ran. The complete protected D1 replay regenerated all 12 month-end cases and the shock-fade case byte for byte. The separate loss audit also reproduced byte for byte. Approved limits, frozen strategy code and frozen results were preserved. [Full transcript](../evidence/durable-store-integration-tests.txt)

```bash
TRILLZZ_EV_D1="$EV_ZIP" TRILLZZ_AUDUSD_ORIGINAL="$ORIGINAL" python -B -m unittest discover -s tests -v
python -B -m research.d1_protected "$EV_ZIP" | cmp - evidence/d1-protected-results.json
python -B -m research.d1_loss_audit | cmp - evidence/d1-loss-audit.json
sha256sum -c evidence/durable-store-integration-sha256.txt
```

## Remaining blockers

Calendar causality remains an expected failure. The rejected month-end diagnostic derives the final session from a later source date. Its full and truncated replays differ at the end of February 2018. An independently sourced, pre-supplied session calendar is needed before treating it as a causal execution model. Frozen results remain historical diagnostics.

The durable store is an offline local SQLite implementation. It has no authoritative broker risk-day, exposure, financing or fill integration. Structural validation rejects malformed rows; a plausible tampering edit remains outside those checks. Cross-host locking, restart cursor recovery and native placement remain unverified. No strategy was added or retuned. No reserved data was opened and no trades or merges occurred.
