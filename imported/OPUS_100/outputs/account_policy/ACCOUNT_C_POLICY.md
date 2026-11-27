# ACCOUNT_C: account-wide risk policy (owner decision, 2026-11-26)

- **Model:** claude-opus-5-5
- **Workspace:** OPUS_100
- **Sealed:** see `ACCOUNT_C_SEAL_SHA256.txt`.

## Owner decision (in chat, 2026-11-26)
The owner chose to make the Sleeve C limits the **whole account's** policy, not a side sleeve for slow trades. The relevant messages:
1. "I don't think it should be just for small trades. I think it should be a set account."
2. "Let's drop the 5 trading days minimum… make the 3 times, 4 times take profit default."

The source is Risk Sleeve C as sealed in TRILLZZ_TRUE_OPUS_100 (`outputs/risk_sleeve_c/`, sha `08b9f71d…`). That file is not modified; the True Opus copy stays as it is until that project is told separately.

## Limits (USD; floating equity marked at bar extremes; costs at C14)
| Limit | ACCOUNT_C | Old P0 (kept for reference and for comparing past results) |
|---|---|---|
| Planned risk per trade (stop + round-trip cost) | **$50** | $12.50 |
| Total planned risk of open trades | **$150** | $25 |
| Open positions at once | **3** | n/a |
| Daily loss (floating) | **$100** | $50 |
| Overall loss (shutdown) | **$300** | $150 |
| Notional cap (open positions combined) | **$5,000** | $1,000 |
| Lot size | **0.01 fixed** | 0.01 |
| Minimum holding period | **none** (dropped by owner) | none |
| Take-profit | **default 4R; 3R or more recommended. Each strategy fixes its own target in its pre-registration before testing; it is a default, not a requirement** | none |
| Every trade has a stop loss and a maximum holding time | required | required |

## Scope and rules
- **Applies to:** every strategy and horizon, in research backtests and the owner's MT5 **demo** only. No live or funded account.
- **Limits are frozen:** they are not changed after any result is seen. Another change needs a new owner decision in chat, a ledger row and a new seal.
- **Past results are not re-decided:** a looser limit cannot turn a strategy that lost money with no limits into a winner. Past verdicts stand.
- **Disclosure:** a reward-to-risk ratio does not create an edge. Without an edge, a 4R target wins about 1 trade in 5 and breaks even before costs.
- **Accepted tail risk:** if three positions gap 5% together, the loss is about $165–195. That breaches the $100 daily limit, so it is reported, not hidden.
