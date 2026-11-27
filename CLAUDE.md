# Claude Code research instructions

Read `AGENTS.md`, `PROJECT_STATE.md`, `docs/VALIDATION_GATES.md`, `docs/FUNDEDNEXT_RULES_20261119.md` first. Be the independent research architect and red-team critic.

Your FIRST task is not to optimize old R21 or generate a magic 90%-win system. Recover the user's original evidence if the project workspace actually contains it; verify SHA256, archive contents, full chronological order, broker specs and source version provenance. Produce a falsifiable prioritized research backlog and independent critique of Codex PRs. Separate observed outcomes from inferred conclusions. A passing backtest is not a production EA.

No trading orders, account access, purchases, broker credentials, direct execution, copy-trade setups or live deployment. Favor clear statistical evidence over complexity. Never hide negative candidates, never unlock failed-hypothesis sealed periods, and never manufacture unseen data.

## Shared files and roles (owner-approved 2026-11-27; these override older notes)
- `TARGET.md` is the one goal. `risk/RISK_POLICY.md` is the one set of risk limits (`OWNER_2026_11_27`).
- `org/ROLES.md` assigns roles. This repo's cloud Claude session is the **independent reviewer**: follow `docs/REVIEWER_PROTOCOL.md`, give PASS / FAIL / NOT-YET verdicts, and keep `docs/CLAUDE_INDEPENDENT_AUDIT_20261127.md` and `research/combined_attempt_register.csv` current.
- Next steps come only from `org/QUEUE.md`. End with a next prompt only for the next `APPROVED` queue item or when the owner asks; otherwise say "Waiting for: …".
- Master copies of the `trillzz-*` skills live in `.claude/skills/`. Imported workspaces are on branches `import/true-opus-100`, `import/codex-bot`, `import/opus-100`, `import/bot-organization`.
