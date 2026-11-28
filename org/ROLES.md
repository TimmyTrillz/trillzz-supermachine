# TRILLZZ roles and workflow (from 2026-11-27)

> **Codex phase: four bots (owner, 2026-11-27 evening).** OPUS 1 and True Opus are paused until the owner's Claude usage resets.
> Each Codex chat owns ONE bot with its own lane. It works through its lane's pipeline one mechanism at a time.
> A killed mechanism goes to the register and the chat moves to the next one. A passing mechanism becomes a
> "sleeve" of that chat's bot, and the chat keeps adding uncorrelated sleeves until the bot reaches `TARGET.md`.
> The independent reviewer approves each preregistration before its single test and checks each result after.
>
> **Owner, 2026-11-27 (later):** the directions and pipelines below are **starting suggestions, not limits**. Each chat designs its own strategies. Only the honesty rules are fixed: costs, risk limits, register check, sealed rules and pass/fail lines before the test that counts, an unseen test period, every failure logged, and reviewer review. A chat tells the reviewer before building outside its direction. Chat names stay **Chat 1, 2, 3, 4**.
>
> | Chat | Bot / direction | Example starting ideas (optional) |
> |---|---|---|
> | 1 | **BOT-1 INDICES**: stock indices, any holding period | (1) NDX-TREND-VOL-V1; (2) same frozen rule on other index CFDs for breadth, only after (1) passes; (3) volatility-managed always-long index exposure (Moreira & Muir 2017) |
> | 2 | **BOT-2 TIMING**: when returns arrive (overnight, holidays, sessions, calendar), any market | (1) overnight premium (close→open); (2) pre-holiday drift; (3) next from the idea screen. Market intraday momentum (Gao et al. 2018) only if not the same mechanism as closed M02 |
> | 3 | **BOT-3 FX-MACRO**: forex driven by economic forces (rates, value, carry, momentum, macro) | (1) CVM-OOS on new currencies; (2) CVM breadth, only if (1) confirms; (3) a stand-alone value sleeve (M38), tested only on currencies never used for CVM |
> | 4 | **BOT-4 EVENTS**: scheduled events (central banks, data, auctions, rebalances, expiries), any market | (1) pre-central-bank index drift; (2) pre-FOMC short-USD in FX (M12, open); (3) next from the idea screen |
>
> **Update (owner, 2026-11-27 night):** BOT-4's events direction is nearly empty under the limits (pre-FOMC drift gone after 2015; announcement-day, month-end and index-rebalance effects killed on paper). **Chat 4 now supports BOT-3** on the top FX candidate, EMOM:
> - **Chat 3** writes the EMOM rules and preregistration.
> - **Chat 4** builds the point-in-time macro data pack (only numbers known at each date, no later revisions) into `C:\Users\joshp\trillzz-shared\data\emom (git: data/emom on claude/vibrant-keller-u7v0e5)\` (inside Chat 4's workspace; Chat 3 reads it there), and the CVM + EMOM combination/correlation code.
> - Chat 4 does not design EMOM's signal and does not run the counted test.
> Owner priority: a winning FX strategy first, crypto only after.
> **Update (owner, 2026-11-27 late):** Chat 2's timing direction is **exhausted** (M82, M83 and M84 killed). Chat 2 now researches a **second FX strategy for BOT-3**, uncorrelated with EMOM/CVM (e.g. yield-curve slope, Taylor-rule fundamentals), on the $10k monthly-FX basis with the balanced-basket risk rule. It works in its own worktree and writes register rows to `research/register_additions/chat2.csv`.
> **Update (owner, 2026-11-27 late):** Chat 1's index direction is **exhausted** too (NDX-TREND-VOL-V1 and the FOMC post-surprise idea killed). The FX search is split between them:
> - **Chat 2: yield-curve slope** (Ang & Chen).
> - **Chat 1: Taylor-rule fundamentals** (Molodtsova & Papell family).
> Both are candidate additional strategies for BOT-3, on the $10k monthly-FX basis and balanced-basket rule. Chat 1 works in worktree `bot1-indices2` on branch `codex/bot1-indices-v2` and writes register rows to `research/register_additions/chat1.csv`.
>
> **Bot rules:**
> - A bot's MQL5 EA is built only after its first sleeve gets a reviewer PASS.
> - All sleeves in one bot share the `risk/RISK_POLICY.md` budget ($50 aggregate on $5k).
> - A new sleeve must have dev-period correlation < 0.3 with the sleeves already in the bot.
> - Each bot runs on its own demo, then later on its own account.
> - Bots must never place identical or copied trades on other accounts (FundedNext rule).

**Owner-approved 2026-11-27** ("yes lock in"). This replaces the six parallel workstreams. The owner can reassign a role by editing this file.

## Three roles (plus one operator)

| Role | Who | Does | Never does |
|---|---|---|---|
| **Research lead** | True Opus ("Bot skills organization", Claude on the laptop) | Screens ideas, writes and seals preregistrations, keeps `org/QUEUE.md`, appends every attempt to `research/combined_attempt_register.csv` | Runs a sealed test before the reviewer has seen the preregistration; builds EAs for unvalidated ideas |
| **Builder** | One Codex chat (rename it **BUILDER**) | Implements a sealed spec exactly; writes the replay, tests and ledgers; pushes to a branch | Picks its own next idea; changes a sealed rule; writes its own next prompt |
| **Independent reviewer** | Claude cloud session "Bot direction and progress review" | Checks every preregistration before it runs and every result after it runs (`docs/REVIEWER_PROTOCOL.md`); gives PASS / FAIL / NOT-YET; keeps the audit report | Designs strategies; edits other roles' files except the shared register and audit |
| **CVM demo operator** | OPUS 1 | Keeps the CVM demo forward test running untouched and reports each monthly rebalance | New research; any change to the live EA |

**Superseded during the Codex phase (owner, 2026-11-27 evening):** the "one builder, Chats 2–4 parked" setup above is **not in force**. Codex Chats 1, 2, 3 and 4 are all **active**, and each owns and designs its own bot (BOT-1 to BOT-4, see the Codex phase box at the top). Each chat may design strategies, not just implement them. The honesty rules and the reviewer steps still apply. Chat 4's old autonomous STRUCT-FX generator stays **off**. The table above applies again when the Claude sessions resume, unless the owner changes it.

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

## Coordination rule (reviewer, 2026-11-28)
Before choosing a new idea, a chat must `git fetch supermachine` and read the `research/register_additions/*.csv` on EVERY other chat's branch (`codex/bot1-indices-v2`, `codex/bot2-timing`, `codex/bot3-emom`), plus the main register on `claude/vibrant-keller-u7v0e5`. A "SCREENING" claim written only to a chat's own branch is invisible to the others. Chats 1 and 2 both screened M101 on 2026-11-28 because of this.
