# TRILLZZ SUPERMACHINE — Claude + Codex takeover

**Freeze:** 2026-11-19. **Status:** RESEARCH ONLY / NO PROVEN FUNDED-EXECUTABLE EDGE / NO LIVE ORDER PERMISSION.

This is an **engineering handoff scaffold**, **not** a copy of the historical raw price datasets, R21 original ZIP, strategy source, or trade ledger. Those must be imported from the owner's original artifacts. No synthetic or reconstructed data should be mislabeled original. No strategy in this package is trading-ready.

## Open it on Claude and Codex
1. Create a **private**, dedicated GitHub repository, preferably `trillzz-supermachine` (do **not** put trading research into the unrelated `trillzz-zero-cap` cryptocurrency repository). Extract this ZIP and upload the **contents** of this folder to the new private repository. Keep raw ticks, account credentials and oversized broker datasets out of Git. Confirm rights to share all data with both model services before uploading historical archives.
2. Open <https://claude.ai/code>, connect GitHub and select that repository. Give Claude the `PROMPTS/CLAUDE_KICKOFF.txt` task. Claude should produce a research audit and hypotheses on its own branch, not alter the baseline.
3. Open <https://chatgpt.com/codex>, connect GitHub and the **same** repository. Give Codex `PROMPTS/CODEX_KICKOFF.txt`; start in a separate branch. Codex implements verifiable code, runs tests, reviews the research, and opens a PR for review. Avoid two agents pushing to the same branch concurrently.
4. Import the owner's originals **unmodified** through secure storage/workspace access and record SHA-256 fingerprints. Not in this starter ZIP: R21 complete archive and frozen source, user-exported AUDUSD October 2026 quotes, TRZ_RESEARCH_R01 multi-FX research archives, MT5 logs and broker history.
5. Require both agent PRs to satisfy `docs/VALIDATION_GATES.md`, independent review, and a human NO-GO/GO decision. No trading permissions, purchases, broker logins, changes to existing live accounts or paid services are granted by these files.

Claude and Codex are **development agents**, not the runtime for an MT4/MT5 EA. Real MT4/MT5 execution requires an appropriate installed MetaTrader terminal on a continuously running supported desktop/VPS, the compiled native EA and broker/firm approvals; the iPhone is a monitoring device, not an EA host.

## Local proof of scaffold tests
Run `python -m unittest discover -s tests -v` from this folder. The tests use synthetic fixtures for quote validation, execution, risk checks and replay.

## Run an offline backtest

Replay a strategy's timestamped signals against your historical bid/ask export with `backtest_offline.py`. See the [input formats and example command](docs/BACKTEST.md).

## File guide
- `PROJECT_STATE.md`: recoverable known history, unresolved conflicts and next research priorities
- `docs/FUNDEDNEXT_RULES_20261119.md`: date-stamped primary-source rule matrix
- `docs/ARCHITECTURE.md`: independent strategy research -> broker executable EA architecture
- `docs/VALIDATION_GATES.md`: acceptance gates and no-leakage policy
- `docs/ACCOUNT_PORTFOLIO.md`: valid/invalid ways to expand multiple accounts
- `AGENTS.md`: instructions for Codex and other agents
- `CLAUDE.md`: instructions for Claude Code
- `PROMPTS/*.txt`: direct copy-paste launch prompts
- `risk_offline.py`, `tests/`: **research-only** conservative pre-trade decision proof of concept
