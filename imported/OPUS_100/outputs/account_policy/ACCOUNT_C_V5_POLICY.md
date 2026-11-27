# ACCOUNT_C v5: account-wide risk policy (owner decision, 2026-11-26)

- **Model:** claude-opus-5-5
- **Workspace:** OPUS_100
- **Replaces:** ACCOUNT_C v4 (sealed `152698d5`). v1 (`fc979d9f`), v2 (`52c78fa0`), v3 (`80b34726`) and v4 are kept unchanged on record.
- **Sealed:** see `ACCOUNT_C_V5_SEAL_SHA256.txt`.

## Owner decision (in chat, 2026-11-26)
> "My decision: seal ACCOUNT_C v5 = v4 except the danger total counts realised losses ONLY when the account is a funded account (FundedNext 3% rule); in challenge phases the danger total = open stop risk + pending + floating losses."

**Why:** the CVM test (`cvm_long/CVM_LONG_RESULT.md`) showed that under v4 a slow strategy freezes for good after about 81 of closed losses (3 × 40 stops against a 120 danger total). FundedNext's 3% rule applies only to **funded** accounts (Stellar Lite page and risk-limits page, read 2026-11-26).

## The only change from v4
| Account stage | Danger total (must stay ≤ 2.4% = 120 on 5,000) |
|---|---|
| **Challenge phase** (phase 1 or 2) | open stop risk + stop risk of pending orders + floating losses |
| **Funded account** | the same **plus realised losses since the start of the payout cycle** (profits do not offset losses until FundedNext confirms otherwise), exactly as in v4 |

- **Stage flag:** the account stage is a setting the owner gives the bot, `funded = true/false`. The bot never infers it.
- **Default:** `false` on the demo.

## Everything else is exactly v4
- **Amounts:** shares of the initial balance, in the account currency.
- **Per-trade cap:** 40.
- **Loss stops:** daily 100 and total 300, on floating equity.
- **Notional:** 5,000, open + pending.
- **Positions:** 3, open + pending.
- **Entry budget:** each entry must fit the remaining daily, total and danger budget.
- **Lots:** sized from the stop, rounded down; skip the trade if 0.01 is too big.
- **Brakes:** fast strategies halve risk; slow strategies cut positions 3 → 2 → 1.
- **Timing:** target lock; settlement window 00:00–02:00 blocked; at least 2 trading days per phase.
- **Exits:** take-profit defaults to 4R, fixed per strategy.
- **Banned:** no martingale or grid.
- **Scope:** demo and research only.
- **Frozen:** limits are never changed after results are seen.
- **Disclosure:** limits protect the account; they do not create an edge.
