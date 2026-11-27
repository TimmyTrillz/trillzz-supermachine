# ACCOUNT_C v6: risk policy for FUTURE bots (owner decision, 2026-11-27)

- **Model:** claude-opus-5-5
- **Workspace:** OPUS_100
- **Sealed:** see `ACCOUNT_C_V6_SEAL_SHA256.txt`. v1–v5 are kept unchanged on record.

## Owner decision (in chat, 2026-11-27)
> "yeah, bro, V6 do that, bro, because if that's what we need"

This answered Claude's recommendation in `PLAN_TWO_EDGE_BOT.md`: position cap 6, danger total 2.8%.

**Scope:** **future bots only.** The live CVM demo forward test stays on **v5** (sealed `439ef8e9`), unchanged, because its test is frozen.

## The only changes from v5
| Rule | v5 | **v6** | FundedNext rule |
|---|---|---|---|
| Positions + pending orders at once | 3 | **6** | no count limit; only total risk counts |
| Danger total (stop risk + pending + floating; plus realised losses on funded accounts) | 2.4% | **2.8%** | the funded rule is a 3% maximum; 2.8% keeps a 0.2% buffer for slippage and gaps |

## Everything else is exactly v5
- **Amounts:** shares of the initial balance, in the account currency.
- **Per trade:** at most 0.8%.
- **Loss stops:** daily 2% and total 6%, on floating equity.
- **Notional cap:** 100% of the balance, open + pending.
- **Entries:** each must fit the remaining budget. Lots are sized from the stop and rounded down; skip the trade if the minimum lot is too big.
- **Brakes:** fast strategies halve risk; slow strategies cut positions. With a cap of 6, one brake allows 5 positions and both brakes allow 4.
- **Realised losses** count toward the danger total only on funded accounts.
- **Timing:** target lock; the 00:00–02:00 window is blocked; at least 2 trading days per phase.
- **Exits:** 4R take-profit by default, fixed per strategy.
- **Banned:** martingale, grid, averaging down.
- **Scope:** demo and research only until the owner decides otherwise.
- **Frozen:** limits are never changed after results are seen.
- **Disclosure:** limits protect the account; they do not create an edge.
