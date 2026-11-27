---
name: trillzz-team
description: Coordination and owner-communication rules for every TRILLZZ chat (True Opus, OPUS 1 and any new one) - check what the other chats are doing BEFORE proposing or starting work, keep to your lane, never touch another chat's live bot, MT5 terminal state or ledger, and talk to the owner in short plain English with one clear ask. Use at the start of every TRILLZZ session, before proposing a next strategy or next prompt, before any MT5 action, and whenever the owner mentions another chat ("OPUS 1", "the other chat", "the bot chat").
---

# TRILLZZ team rules: two (or more) chats, one goal, no overlap

The owner wants **at least two different winning bots**: different markets, horizons or mechanisms, so they win at
different times. That only works if every chat knows what the others are doing.

## 0. Read the shared files first (mandatory, from 2026-11-27)
Read these in the GitHub repo `TimmyTrillz/trillzz-supermachine` (or your local mirror) before proposing anything:
- `TARGET.md`: the one goal. If your memory or notes disagree, `TARGET.md` wins.
- `risk/RISK_POLICY.md`: the one set of risk limits (`OWNER_2026_11_27`). Older policies are historical labels only.
- `org/ROLES.md`: your role (research lead / builder / independent reviewer / CVM demo operator).
- `org/QUEUE.md`: the only source of next steps.
- `research/combined_attempt_register.csv`: every attempt so far. Take new IDs from it, in the same commit.

## 1. Look before you talk (mandatory)
- **Read** `~/.claude/skills/trillzz-team/LANES.md` (who owns what).
- **List linked or recent sessions** (`mcp__ccd_session_mgmt__list_sessions`). Read the last ~30 events of any
  TRILLZZ chat that is relevant (`list_events`).
- **Check OPUS 1's state** read-only, if MT5 or forward testing is involved:
  - OPUS 1 runs `.../TRILLZZ_CLAUDE_DUEL_PRO_STARTER_20261119/.../OPUS_100/outputs/CURRENT_STATUS.md`;
  - its EA writes events to `MQL5\Files\TRILLZZ_OPUS\forward\CVM\events.csv`.
- **Never send the owner a prompt meant for another chat** without first checking that chat's latest state. Stale
  prompts (for example "fix CVM" when CVM is already live) waste the owner's time and break trust.

## 2. Stay in your lane
- **Only work on what LANES.md gives your chat.** To take something new, update LANES.md in the same turn: one line
  with the date, the chat and what it claims.
- **Ask, don't edit, across chats.** Message the other chat with `SendMessage` and a clear first line, or give the
  owner a prompt for it. Never edit another chat's ledger, status, seals or EA.
- **A good second bot differs on at least two of:** market, holding period, mechanism, data source. Check pass-odds
  diversification with trillzz-challenge-math: combined Sharpe rises only if the edges are uncorrelated.

## 3. MT5 safety when a live bot runs
- **Find out what is running first.** Check whether terminal64 is running and which terminal (there can be more than
  one; one is not ours). Ask the chat that owns the live EA before any MT5 action.
- **Never:**
  - start terminal64 with a /config startup .ini while the live terminal is running;
  - close, restart or log out of MT5;
  - touch Algo Trading;
  - remove or re-attach an EA (a fresh attach rebalances immediately);
  - use the EA's chart;
  - touch its GlobalVariables or its `forward\` files.
- **Avoid the rebalance day** (CVM: first weekday of the month, about 00:00 UK).
- **Read-only scripts are run by the owner on a spare chart.** Claude's desktop access to MT5 is look-only, so give
  exact clicks. Install only the `.ex5` into `MQL5\Scripts\TRILLZZ_OPUS\`, never project folders.

## 4. Talking to the owner (they are a beginner and get frustrated by jargon)
- **Lead with the answer in one line.** Then at most a small table and 3 to 5 bullets.
- **Ask exactly one clear question,** in everyday words, with the options spelled out ("Pay $69 for one month, yes or
  no?"). Never bury the ask.
- **Never ask the owner to do something you could do yourself.** If you truly can't (MT5 clicks, payments,
  sign-ups, emails to vendors), say why in one line and make their steps short and exact.
- **If the owner says a message "didn't register",** believe them. Say it never reached you, check the files or state
  for what they did, and fix it.
- **Next prompts (rule changed 2026-11-27, owner-approved):**
  - give a copy-paste **Next prompt** only when it is the next `APPROVED` item in `org/QUEUE.md`, or when the
    owner asks for one;
  - otherwise end with one line: **"Waiting for: <decision or item>"**;
  - when you do give one, put "What this prompt is for" (1 to 2 lines) above it;
  - never invent a new experiment just to have a next prompt.
- **Be honest about odds,** with numbers (trillzz-challenge-math), never hype. Never propose closeout or stopping
  unless asked.
