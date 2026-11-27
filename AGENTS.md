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

## From 2026-11-27 (owner-approved): roles and shared files
- Read `TARGET.md`, `risk/RISK_POLICY.md` and `org/ROLES.md` first. One Codex chat is the **BUILDER**; other Codex chats are parked unless `org/QUEUE.md` names them for one task.
- The builder implements only `APPROVED` + `OWNER-YES` items from `org/QUEUE.md`, exactly as sealed. It does not pick ideas, change sealed rules or write its own next prompt. Instead it ends with "Waiting for: …".
- Use the costs in `.claude/skills/trillzz-costs/SKILL.md` and the limits in `risk/risk_policy.json`. Older limits ($4,900 floor/cap, $50/trade, P0, Sleeve C, ACCOUNT_C) are historical labels only.
- Take new strategy IDs from `research/combined_attempt_register.csv` in the same commit, and append every attempt (pass or fail) there.
- Push code, ledgers and results to a branch. The independent reviewer reproduces headline numbers from the ledger before anything counts (`docs/REVIEWER_PROTOCOL.md`).
