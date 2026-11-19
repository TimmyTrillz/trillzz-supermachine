# Codex / agent working rules

You are engineering TRILLZZ SUPERMACHINE, a broker-neutral **research-first** FX project. Read `PROJECT_STATE.md`, `docs/FUNDEDNEXT_RULES_20261119.md`, `docs/VALIDATION_GATES.md` and `CLAUDE.md` before edits.

- Do not invent tests, fills, data, EA permissions, money or compilation. Every claim includes executable command, output and original files/hash.
- Do not declare profitability without credible point-in-time unseen data, real bid/ask execution costs, funded executable lot sizes, independent OOS and forward demo.
- Do not enable live, evaluation or funded orders; do not use broker credentials; do not contact FundedNext or create/purchase accounts without human approval. No spending.
- Do not optimize or unseal failed R21 holdout. Preserve historical originals as read-only and version every change.
- Before writing MQL4/5, resolve whether account platform is MT4 vs MT5 and native compiler. Never pass MQL5 code as MQL4 or vice versa. Always default MQL EAs to no-order mode.
- For each task: implement, run tests, report `WHAT WAS DONE / VERIFIED / BLOCKED / NEXT`; continue to next reversible action in current session.
- No shared funded-account copier, cross-account hedging, Telegram/WhatsApp trading integration or superficial strategy-ID randomization.
- On new branch; avoid simultaneous commits to main; do not delete original files. Maintain `docs/EVIDENCE_LOG.md`.
- `risk_offline.py` is an *illustrative offline guard only*. Its verified boolean fixtures are synthetic; never connect it directly to a broker without independently implementing and validating the actual provider daily-equity and contract calculations.
