# Risk Sleeve C: preregistration (owner-approved 2026-11-26)

Model: claude-opus-5-5. Owner decision in chat on 2026-11-26: "Yeah, pick C. And like the take profit should like be 3
times or 4 times the risk as well". The decision is recorded in `outputs/TRIAL_LEDGER.csv` (row `POLICY_SLEEVE_C`) and
the background is in `outputs/RISK_BUDGET_OPTIONS.md`. This file was sealed before any slow-horizon test was
preregistered or run.

## Scope
- **Used for:** only strategies whose preregistration names Sleeve C and whose planned holding period is **5 trading
  days or longer** (weekly to monthly).
- **Allowed environments:** research backtests and the owner's MT5 **demo**. No live or funded account.
- **P0 stays the baseline** for everything else and is unchanged.

## Limits (USD; floating equity marked at bar extremes; costs at C14 per the `trillzz-costs` skill)
| Limit | Sleeve C | P0 (for reference) |
|---|---|---|
| Planned risk per trade (stop loss + round-trip cost) | **$50** | $12.50 |
| Total planned risk of open trades | **$150** (equals the FundedNext funded-stage 3% rule) | $25 |
| Open positions at once | **3** | n/a |
| Daily loss (floating) | **$100** | $50 |
| Overall loss (shutdown) | **$300** | $150 |
| Notional cap | **$5,000** | $1,000 |
| Lot size | **0.01 fixed** (no scaling up after wins) | 0.01 |

## Exits
- Every trade has a **stop loss**; planned risk is at most $50.
- Every trade has a **take-profit of at least 3x its stop distance (3R)**. The default is **4R**. The ratio is fixed
  per strategy in that strategy's own preregistration and is never changed after results are seen.
- Every trade has a **maximum holding time** set in its preregistration. For slow strategies, this time exit is
  expected to close most trades.
- **Disclosure:** a reward:risk ratio does not create an edge. With no edge, a 4R target wins about 1 time in 5 and
  breaks even before costs. Only the mechanism can make money.

## Rules that cannot change after sealing
1. The limits above are not changed or resized after any result is seen. A new sleeve needs a new owner decision
   and a new seal.
2. The sleeve is demo-only until a strategy passes a sealed `trillzz-gate` AND a preregistered demo forward test
   (`trillzz-forward-test` skill).
3. Accepted tail risk (owner informed): three positions gapping 5% together lose about $165-195. That breaches
   the $100 sleeve daily limit but stays under FundedNext's $200. It is reported, not hidden.
