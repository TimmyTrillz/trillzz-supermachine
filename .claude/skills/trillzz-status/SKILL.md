---
name: trillzz-status
description: Plain-English "where am I and what's next" for the TRILLZZ trading-bot project. Use when the owner asks where things stand, what's happening, what's next, how close the bot is, says they don't understand, or starts a new session and needs a recap. Gives the roadmap stage, the latest results and the one next step, in simple words with no jargon.
---

# TRILLZZ status in plain English

The owner is not a quant. They want to know: **how close am I to a working bot, and what happens next?**

## 1. Get the facts (never from memory)
From the project root:
```
python -I ~/.claude/skills/trillzz-status/scripts/status_facts.py
```
It prints the shared-registry counts, the last ledger rows, the active risk policies with their seal status, the
latest handoff zip and the test count from the last run. If a number you want is not there, read the file it
points to.

## 2. Place the project on the roadmap
| Stage | Means | Done when |
|---|---|---|
| 1. Idea gate | Is the idea big enough to beat costs, and is it testable? | `trillzz-gate` PASS (sealed) |
| 2. Sealed backtest | One frozen strategy, tested once on 2010-2024 history after costs | Passes its preregistered rule |
| 3. Demo forward test | The bot trades the MT5 demo for real time, untouched | `trillzz-forward-test` PASS (6+ months) |
| 4. Owner decision | Only now is buying a challenge even worth discussing | Owner decides; never Claude |

Say which stage the best idea has reached. As of 2026-11-27 only CVM (OPUS 1) has passed a sealed test; it is slow
(about 1% a year) and its demo forward test started 2026-11-27. Read `TARGET.md`, `org/QUEUE.md` and
`docs/CLAUDE_INDEPENDENT_AUDIT_20261127.md` in the GitHub repo for the current state.

## 3. Write it like this (short)
- **One-line verdict first**, e.g. "Still at stage 1: no idea has passed the cost check yet."
- **What happened since last time**, at most 3 bullets, each with a plain-English "why".
- **What's next**: the single next step and what you need from the owner (approval, a choice), if anything.
- Use everyday analogies (fees = "the cut the broker takes", stop = "the point where the bot gives up on a trade").
  No Sharpe, MDE, t-stat or sigma unless you explain them in the same sentence.
- Never hype. "0 validated" is said plainly, with what it means and what would change it.
- If the owner seems lost, offer a 1-2 choice question instead of a list of options.
