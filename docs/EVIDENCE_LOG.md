# Evidence log — new work must append here

| UTC date | Agent | Artifact or dataset SHA256 | Command / environment | Observed output | Gate | Limitations |
|---|---|---|---|---|---|---|
| 2026-11-19 | Scaffold | See PACKAGE_SHA256.txt | `python -m unittest discover -s tests -v` | offline synthetic guard tests | RESEARCH ONLY | No strategy source, tick data, MQL compile, broker input, or real trading |
| 2026-11-19 | Codex | [Baseline Git file hashes](../evidence/baseline-sha256.txt) | Python 3.12.14, `python -m unittest discover -s tests -v` | [20 passed](../evidence/baseline.txt) | Offline baseline | Workspace inventory found no historical originals |
| 2026-11-19 | Codex | [Sprint artifact hashes](../evidence/sprint-sha256.txt) | Python 3.12.14, `python -B -m unittest discover -s tests -v` | [30 passed](../evidence/sprint-tests.txt), [synthetic CLI audit](../evidence/synthetic-cli.json) | Offline engineering only | [Sprint report and limits](CODEX_SPRINT_REPORT.md) |
| 2026-11-19 | Codex | [P0 hashes](../evidence/p0-sha256.txt) | Python 3.12.14, `python -B -m unittest discover -s tests -v` | [48 passed](../evidence/p0-after.txt), [six pre-fix failures](../evidence/p0-before.txt) | Offline regressions | [P0 report](P0_REGRESSION_REPORT.md) |
| 2026-11-19 | Codex | [Follow-up hashes](../evidence/p0-followup-sha256.txt) | Python 3.12.14, `python -B -m unittest discover -s tests -v` | [74 passed](../evidence/p0-followup-tests.txt) | Offline reconciliation and ingestion | [Follow-up report](P0_RECONCILIATION_REPORT.md) |
| 2026-11-19 | Codex | [AUDUSD source and member hashes](../evidence/audusd-oct2026-source-audit.json), [artifact hashes](../evidence/audusd-oct2026-sha256.txt) | Python 3.12.14, `TRILLZZ_AUDUSD_ORIGINAL="$ORIGINAL" python -B -m unittest discover -s tests -v` | [79 passed](../evidence/audusd-oct2026-tests.txt); 3,373,787 events audited | Source-format validation | [Clock and contract blockers](AUDUSD_ORIGINAL_SOURCE_REPORT.md) |
