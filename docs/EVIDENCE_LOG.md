# Evidence log — new work must append here

| UTC date | Agent | Artifact or dataset SHA256 | Command / environment | Observed output | Gate | Limitations |
|---|---|---|---|---|---|---|
| 2026-11-19 | Scaffold | See PACKAGE_SHA256.txt | `python -m unittest discover -s tests -v` | offline synthetic guard tests | RESEARCH ONLY | No strategy source, tick data, MQL compile, broker input, or real trading |
| 2026-11-27 | Claude (independent review) | import/true-opus-100 b8c4ce6, import/codex-bot 286aec2 (MANIFEST SHA-256 lists) | manifest re-hash; 25 seal checks; router recompute from `multiasset400/nasdaq-regime/Q4-*.json` + `quiet-gap/Q4-*.json`; N2/S2 approx from `TRADE-LEDGER.jsonl.gz`; `python -m unittest discover -s tests` | 1,568/1,568 files match; seals match; router 57 fills +$253.87 reproduced, t 0.57 (fresh 0.28); 20 repo tests OK | NO-GO for every candidate; CVM pending | No price re-runs (raw data excluded); OPUS_100 and STRUCT-FX not yet imported. Report: docs/CLAUDE_INDEPENDENT_AUDIT_20261127.md |
