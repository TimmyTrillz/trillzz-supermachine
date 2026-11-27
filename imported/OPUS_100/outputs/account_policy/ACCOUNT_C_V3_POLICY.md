# ACCOUNT_C v3: account-wide risk policy (owner decision, 2026-11-26)

- **Model:** claude-opus-5-5
- **Workspace:** OPUS_100
- **Replaces:** ACCOUNT_C v2 (sealed `52c78fa0`) and v1 (sealed `fc979d9f`). Both are kept unchanged on record.
- **Sealed:** see `ACCOUNT_C_V3_SEAL_SHA256.txt`.

## Owner decision (in chat, 2026-11-26)
The owner compared v2 with a rule set from ChatGPT and answered **"yes seal v3."** v3 is v2 plus five corrections taken from that comparison.

## All limits are a share of the INITIAL balance, counted in the ACCOUNT's currency
- **USD account:** on a $5,000 account (FundedNext Stellar Lite) the amounts are the dollar figures below.
- **GBP account:** on the owner's £5,000 MT5 demo they are the same numbers in **GBP**: £120, £40 and so on.
- **What is counted:** every loss figure includes commission, spread and a slippage allowance, converted at the current rate.

| Rule | Share | On 5,000 |
|---|---|---|
| **Danger total**: open stop risk + **stop risk of pending orders that could fill** + floating losses + losses realised since the start of the payout cycle (profits do not offset losses until FundedNext confirms otherwise) | 2.4% | **120** (FundedNext funded line: 3% = 150) |
| Maximum risk per trade (stop + cost) | 0.8% | **40** (smaller stops allowed; each strategy fixes its stop before testing) |
| Daily loss stop (realised + floating, broker day): close all and stop for the day | 2% | **100** (FundedNext: 4%) |
| Total loss stop from the initial balance (realised + floating): close all and stop for good | 6% | **300** (FundedNext: 8%) |
| Positions open **plus pending orders** | - | at most **3** |
| Gross notional of open **plus pending** positions | 100% | **5,000** |

## Entry checks (every one must pass, in this order)
1. A stop loss and a maximum holding time are set.
2. Not in the 00:00–02:00 server-time settlement window.
3. **Target lock is off** (see below).
4. The daily and total stops have not been hit.
5. Fewer than 3 positions and pending orders.
6. **Remaining budget:** the trade's risk is at most the **smallest** of:
   - the per-trade cap after brakes;
   - what is left before the daily stop (100 + today's P&L);
   - what is left before the total stop (300 − current drawdown);
   - what is left of the danger total (120 − danger total).

   This covers pending orders and open trades already at risk.
7. Notional: open + pending + this trade ≤ 5,000.
8. **Lot size:** lots = allowed risk ÷ (stop pips × pip value in account currency, with cost included), rounded **down** to the 0.01 step. If even 0.01 lot exceeds the allowed risk, the trade is **skipped**.

## Brakes
- **Drawdown brake:** when equity is 200 (4%) or more below the initial balance, the per-trade cap halves to 20.
- **Finish-line brake:** when **realised net profit** in the phase is within 50 (1%) of the phase target, the per-trade cap halves. Both brakes together give 10.

## Target lock
Once **realised** net profit reaches the phase target (+400 phase 1, +200 phase 2) **and** the minimum trading days are met:
- no new entries;
- all pending orders are cancelled;
- open trades keep their own stops and exits and are not force-closed.

The lock stays on until the owner confirms the next phase.

## Unchanged from v2
- Entries on at least 2 different trading days per phase.
- Take-profit 4R by default, fixed per strategy.
- No martingale, grid, averaging down or trades under 30 seconds.
- Research backtests and the MT5 **demo** only.
- Limits are never changed after results are seen.
- Limits protect the account; they do not create an edge.
