# ACCOUNT_C v2: account-wide risk policy (owner decision, 2026-11-26)

- **Model:** claude-opus-5-5
- **Workspace:** OPUS_100
- **Replaces:** ACCOUNT_C v1 (sealed `fc979d9f`; kept unchanged on record).
- **Sealed:** see `ACCOUNT_C_V2_SEAL_SHA256.txt`.

## Owner decision (in chat, 2026-11-26)
After the audit (`audit_20261126/PROJECT_AUDIT_20261126.md`, item A) and the plain explanation of v2, the owner answered:

> "yes but surely sometimes the stop loss could be smaller on validated ideas"

This is recorded as approval, with the clarification that $40 is a **maximum** per trade.

## Why v2
FundedNext's funded-stage risk rule (help page dated 2026-07-06) counts stop-based potential loss **plus "realized and unrealized (Floating) losses across all trades"** against the initial balance, at most 3% = $150 "at any given time". No window or reset is stated. v1 counted only open stop risk.

## Limits (USD; equity is floating, marked at bar extremes in backtests; costs at C14)
| Rule | v2 |
|---|---|
| **Danger total** = open stop risk (including cost) + floating losses of open trades + realised losses since the start of the payout cycle | **≤ $120** (FundedNext line $150; $30 buffer) |
| Realised profits offsetting realised losses | **Not assumed** until FundedNext support confirms (strict reading) |
| Risk per trade (stop + round-trip cost) | **at most $40**. Each strategy fixes its stop in its pre-registration before testing; smaller stops are allowed. A stop is never shrunk after results are seen |
| Lot size | **Computed from the stop**: lots = risk ÷ (stop pips × pip value). Minimum 0.01, step 0.01. Must also satisfy the notional cap. If even 0.01 lot would risk more than $40, the trade is refused |
| Open positions | at most **3** |
| Notional cap (open positions combined) | **$5,000** |
| Daily loss (realised + floating, broker day) | **$100**: close all and stop for the day (FundedNext: $200) |
| Total loss from the initial $5,000 (realised + floating) | **$300**: close all and stop for good (FundedNext: $400) |
| Drawdown brake | when equity is **$200 or more below** the initial balance, risk per trade is halved (at most $20) |
| Finish-line brake | within **$50** of the current phase target, risk per trade is halved |
| Trading days | entries on at least **2 different trading days** per phase |
| Take-profit | default **4R** (3R or more recommended), fixed per strategy in its pre-registration |
| Every trade | must have a stop loss and a maximum holding time |
| Restricted | no martingale, no grid, no averaging down, no trades under 30 seconds, no entries 00:00–02:00 server time (FundedNext settlement window) |

## Scope and rules
- **Applies to:** every strategy, in research backtests and the owner's MT5 **demo** only. No live or funded account.
- **Frozen limits:** they are not changed after any result is seen. Another change needs a new owner decision, a ledger row and a new seal.
- **Past verdicts stand.**
- **Disclosure:** limits protect the account; they do not create an edge.
