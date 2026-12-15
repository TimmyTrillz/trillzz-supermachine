# Independent validation handoff v1

Archive each APEX submission as an immutable, read-only input to validation. Include the following information with each candidate.

| Field | Required evidence |
| --- | --- |
| Identity | Candidate and run IDs, revision or source archive SHA-256, EA entry point, include dependencies, exact input file and its hash |
| Claim | Exact claim, acceptance thresholds, metrics, known limitations, excluded periods and failed runs |
| Data | Broker/feed and exact symbol, point and contract specifications, server time and DST convention, date ranges, warm-up, tick coverage |
| Research history | Chronological discovery, validation and held-out windows, search space, number of variants tried, selection rule and timestamp when parameters were frozen |
| Execution | Market/pending semantics, bid/ask sides, commissions, spread, swap, stop behavior, slippage/delay, leverage and currency, margin and position mode |
| Reproduction | Terminal and compiler builds, native tester configuration, input and output hashes, tester journal, report, full deals ledger |
| Stress and compliance | Costs and execution stress cases, daily and maximum equity drawdown, exposure, rule cohort, and evidence for assumptions about challenge and reward eligibility |

Record each independent run in a new folder. Recompile the submitted source and record the hash chain. Freeze acceptance criteria before reading the held-out results. Re-run the claimed configuration, reconcile timestamped orders and deals, then use the frozen settings in the independent period and stress cases. Verify effective tick model and coverage from tester artifacts and preserve discrepancies and negative results. If weekends, DST, gaps, fills, fee schedules, symbol specifications, or data revisions can change the comparison, record them explicitly.

Give each material claim a status of reproduced, contradicted, or unverified and cite the corresponding run artifact. Keep an independent review separate from APEX’s original evidence. Keep compiler success, synthetic execution checks, historical testing, and forward demo evidence as distinct statuses.
