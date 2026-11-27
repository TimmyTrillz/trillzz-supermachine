# TRILLZZ roles and workflow (from 2026-11-27)

> **Codex phase (owner, 2026-11-27 evening):** OPUS 1 and True Opus are paused until the owner's Claude usage resets.
> Codex Chats 1–4 each run ONE avenue from `org/QUEUE.md` (items A–D), same target, different mechanism. The
> independent reviewer approves each preregistration before its single test and checks each result after.

**Owner-approved 2026-11-27** ("yes lock in"). This replaces the six parallel workstreams. The owner can reassign a role by editing this file.

## Three roles (plus one operator)

| Role | Who | Does | Never does |
|---|---|---|---|
| **Research lead** | True Opus ("Bot skills organization", Claude on the laptop) | Screens ideas, writes and seals preregistrations, keeps `org/QUEUE.md`, appends every attempt to `research/combined_attempt_register.csv` | Runs a sealed test before the reviewer has seen the preregistration; builds EAs for unvalidated ideas |
| **Builder** | One Codex chat (rename it **BUILDER**) | Implements a sealed spec exactly; writes the replay, tests and ledgers; pushes to a branch | Picks its own next idea; changes a sealed rule; writes its own next prompt |
| **Independent reviewer** | Claude cloud session "Bot direction and progress review" | Checks every preregistration before it runs and every result after it runs (`docs/REVIEWER_PROTOCOL.md`); gives PASS / FAIL / NOT-YET; keeps the audit report | Designs strategies; edits other roles' files except the shared register and audit |
| **CVM demo operator** | OPUS 1 | Keeps the CVM demo forward test running untouched and reports each monthly rebalance | New research; any change to the live EA |

**Parked:** Codex Chats 2 (COSTS), 3 (LEADS-AUDIT) and 4 (INDEPENDENT-REPLAY / STRUCT-FX generator).
- Chat 4's autonomous generator stays **off**.
- Any parked chat can be woken for one specific task from the queue.

## One source of truth: this GitHub repo
- **Target:** `TARGET.md`.
- **Risk limits:** `risk/RISK_POLICY.md` / `risk/risk_policy.json`.
- **Every attempt ever made:** `research/combined_attempt_register.csv`.
  - Do-not-retest list: `TRILLZZ_SHARED_REGISTRY/DO_NOT_RETEST.csv`, built by `tools/registry/build_shared_registry.py`, which now keeps manually added rows.
- **IDs:** take the next free ID from the register's last row **in the same commit** that uses it.
  - Format `M##` for mechanisms. No chat-specific numbering.
- **Skills:** `.claude/skills/trillzz-*` in this repo are the master copies. Laptop copies under `~/.claude/skills/` mirror them.
- Local folders are working copies. Anything that matters is pushed to a branch here. Nothing counts if it exists only in a chat.

## Workflow for one idea
1. **Research lead:** idea screen → power gate → preregistration in `org/QUEUE.md` (status `PROPOSED`).
2. **Reviewer:** checks the preregistration (data never seen, costs, risk policy, kill line) → `APPROVED` or `CHANGES NEEDED`.
3. **Owner:** says yes. Spending or any 2025+ data needs an explicit yes.
4. **Builder or research lead:** runs it **once**, pushes code, ledger and result.
5. **Reviewer:** reproduces the headline numbers from the ledger → `PASS` / `FAIL` / `NOT-YET`.
6. **Research lead:** appends the outcome to the register (and DO_NOT_RETEST if closed).

## Next prompts
- A chat ends with a next prompt **only** when that prompt is the next `APPROVED` item in `org/QUEUE.md`, or when the owner asks for one.
- Otherwise it ends with one line: **"Waiting for: <decision or item>"**.
- "Nothing new until X is decided" is a valid and often correct answer.
