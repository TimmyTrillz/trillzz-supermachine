# Evidence log — new work must append here

| UTC date | Agent | Artifact or dataset SHA256 | Command / environment | Observed output | Gate | Limitations |
|---|---|---|---|---|---|---|
| 2026-11-19 | Scaffold | See PACKAGE_SHA256.txt | `python -m unittest discover -s tests -v` | offline synthetic guard tests | RESEARCH ONLY | No strategy source, tick data, MQL compile, broker input, or real trading |
| 2026-11-19 | Codex | [Baseline Git file hashes](../evidence/baseline-sha256.txt) | Python 3.12.14, `python -m unittest discover -s tests -v` | [20 passed](../evidence/baseline.txt) | Offline baseline | Workspace inventory found no historical originals |
| 2026-11-19 | Codex | [Sprint artifact hashes](../evidence/sprint-sha256.txt) | Python 3.12.14, `python -B -m unittest discover -s tests -v` | [30 passed](../evidence/sprint-tests.txt), [synthetic CLI audit](../evidence/synthetic-cli.json) | Offline engineering only | [Sprint report and limits](CODEX_SPRINT_REPORT.md) |
| 2026-12-17 | Codex | [Synthetic replay fixtures](../tests/test_backtest.py) | `python -B -m unittest discover -s tests -v`, Python 3.13.11, tzdata 2025.3 | 33 passed, including 3 replay CLI tests | Offline engineering only | [Replay inputs and fill assumptions](BACKTEST.md). Historical quotes and strategy signals were unavailable for this run. |
| 2026-12-17 | Codex | [Synthetic reversal fixtures](../tests/test_london_reversal.py) | `python -B -m unittest discover -s tests -v`, Python 3.13.11, tzdata 2025.3 | 36 passed, including 3 strategy tests | Offline engineering only | [Fixed EURUSD strategy rules and evaluation plan](LONDON_REVERSAL.md). Synthetic tests verify behavior. |
