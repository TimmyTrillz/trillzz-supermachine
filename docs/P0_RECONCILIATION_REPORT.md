# P0 follow-up research report

## What was done

This work continues commit `8e41b2b` on the branch attached to draft PR #4. The original Codex and Claude branches were preserved. The team can review the earlier regression hashes at their original commit. This report records the updated files and evidence.

- A reservation transaction uses SQLite with `BEGIN IMMEDIATE` and `synchronous=FULL`. An account-specific database binds observations to the revision captured before collection and requires a newer account snapshot than the last accepted observation. Reconciliation and budget checks run while the write lock is held. The commit persists the new reservation and revision together. Missing databases, superseded observations, and ambiguous outcomes block allocation.
- The reconciliation input requires complete positions, open orders and outcomes from a trusted offline adapter. Every outstanding reservation must have a matching active exposure or an explicit compatible terminal outcome. Unknown exposures, missing pending outcomes and changes to reserved size or risk block. Terminal IDs remain recorded and cannot be reused. Confirmed rejection releases its budget. Budget checks retain all previous limits, including the provider allowance and 97% nominal equity floor.
- Execution requires an explicit fill-time context backed by session evidence for the quote and execution times. Closed, unknown, stale, future and zero-spread quotes cannot produce executable prices. Entry replay can skip known closures and zero spreads within its window. A stop evaluated on the first fresh quote after reopening uses that quote's executable side plus adverse slippage.
- The AUDUSD ingestion interface copies the supplied CSV to a private temporary directory, checks the expected SHA-256 and structural validity before exposing data, and streams UTC quotes with positive spreads in source order. The audit records all zero-spread observations. A change to the source during replay does not change the audited working copy.

## Verified

```bash
python -B -m unittest discover -s tests -v
sha256sum -c evidence/p0-followup-sha256.txt
```

[Linux cloud transcript](../evidence/p0-followup-tests.txt) records 74 passing tests on Python 3.12.14. New coverage includes separate connections racing for one account budget, an abrupt worker exit after commit, unresolved pending entries, rejected orders, mismatched account data, midnight carryover, fresh and stale quotes, EU and US daylight-saving transitions, a market reopening gap, and AUDUSD checksum and zero-spread filtering. An [initial test run](../evidence/p0-followup-initial-tests.txt) failed because the test helper accessed the intentionally missing snapshot before calling the ledger. Passing the test clock explicitly exercised the intended guard.

## Deployment boundary and blockers

This is a Python single-host research design. All workers must share one intact SQLite file on a local filesystem with reliable locking. Use one trusted reconciliation adapter and one authoritative account observation at a time. Observations must map proposal IDs to broker ticket evidence and coherent snapshots. Completeness flags express the adapter's assertions. Understood partial fills, preexisting external exposure, broker-side submission, native EA integration and shared state across machines still require separate engineering. Unknown states block locally. Issue #3 returned HTTP 403 through the GitHub API, so comparison with its exact wording remains pending. I compared the code with the earlier P0 report and Claude’s Issue #3 acceptance checklist from PR #2 at `e89e556`, and ran that checklist’s 12 executable review specs. Owner approval requirements and historical broker evidence remain open. The ledger requires a reset time and evidence digest from the adapter. Contract evidence IDs must have SHA-256 format. The adapter remains responsible for verifying that these digests identify authoritative archived files.

## Next input for AUDUSD

1. Locate an authentic AUDUSD development-period bid/ask export. Leave the sealed R21 period in storage.
2. Attach it through private workspace storage. Provide the vendor and export provenance, SHA-256 if known, IANA time zone, timestamp precision, coverage dates, and evidence that the project may use the file.
3. If the export already has the exact UTF-8 CSV header `timestamp,bid,ask` and explicit ISO-8601 offsets, use it directly. Otherwise preserve the raw file, hash it independently, and document a separate normalization step before using the normalized CSV in `open_audusd`. The manifest SHA-256 identifies the actual CSV passed in. Choose the wide-spread and gap thresholds from documented vendor and session evidence.
4. Obtain the corresponding symbol specification and session calendar from existing records. Data ingestion alone needs neither a broker login nor a broker connection. The fill and sizing checks need verified specifications before any research claim.

No authentic dataset, broker specification or session calendar was supplied. No historical result or trading readiness was established.
