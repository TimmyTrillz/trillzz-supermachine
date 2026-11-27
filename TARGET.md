# TRILLZZ target — the one place the goal is written

**Owner-approved 2026-11-27.** Every chat (Claude or Codex) reads this before proposing or testing anything. If a chat's memory, notes or status files say something different, **this file wins**. Only the owner changes it, in writing, with a new date below.

## The goal
- **Start:** a bot that grows the account by **1–2% a month** after all costs.
- **Later:** 2–3% a month, built by combining several independently verified strategies in one bot.
- **First account:** FundedNext **Stellar Lite $5,000**. EAs are allowed only on accounts under $50,000 ($5k, $10k, $25k).

## What that means in numbers ($5,000 account)

| Monthly target | $ per month | Phase 1 (+$400) takes | Net needed per trade at $25 risk, 20 trades/month | at 10 trades/month |
|---|---|---|---|---|
| 1% | $50 | ~8 months | $2.50 | $5.00 |
| 2% | $100 | ~4 months | $5.00 | $10.00 |
| 3% | $150 | ~3 months | $7.50 | $15.00 |

FundedNext Stellar Lite $5k: phase 1 +8% ($400), phase 2 +4% ($200), daily loss 4% ($200), max loss 8% (floor $4,600), no time limit. Re-check on the account dashboard before buying anything (`docs/FUNDEDNEXT_RULES_20261119.md`).

## What counts as progress
A strategy only counts toward the target if it passes, in order:
1. the idea screen and the power gate (`.claude/skills/trillzz-idea-screen`, `trillzz-gate`);
2. **one** sealed test on data it was never fitted to, at the costs in `trillzz-costs`, under `risk/RISK_POLICY.md`;
3. the independent review (`docs/REVIEWER_PROTOCOL.md`);
4. a demo forward test.

Backtests on already-seen data, retrospectively selected windows and results above the risk limits **do not count**.

## Honest status (2026-11-27)
- The best verified strategy, **CVM**, makes about **0.1% a month** (about 1% a year), and its post-2010 edge could still be zero.
- Nothing tested across all workstreams (more than 1,000 rule variations) supports 1–2% a month at FundedNext costs.
- That makes this a **research target, not a forecast**. See `docs/CLAUDE_INDEPENDENT_AUDIT_20261127.md`.

## Not the target
- "1–2% a year" (an earlier slip, recorded in OPUS 1's status and memory notes).
- "$400 a week".
- "Pass in 1–6 months" as a requirement. It is a hope, not a rule.

## Change log
- 2026-11-27: written from the owner's statement "I need at least 1–2% to start and then 2–3% a month".
