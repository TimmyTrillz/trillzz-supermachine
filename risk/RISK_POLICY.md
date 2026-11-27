# TRILLZZ risk policy — the one set of internal limits

**Name:** `OWNER_2026_11_27`. **Owner-approved 2026-11-27** (chose "Moderate"). Machine-readable copy: `risk/risk_policy.json`.

Every new backtest, gate, sizing check and EA uses these numbers. If a script, skill or status file uses different ones, it is out of date: flag it and do not quietly use the looser value. Only the owner changes this file, in writing, with a new date.

## Internal limits ($5,000 account)

| Limit | Value | How it is measured |
|---|---|---|
| Equity floor | **$4,700** (max $300 drawdown) | Floating equity, never below this |
| Daily loss | **$100** | Including floating losses, reset at broker server midnight |
| Risk per trade | **$25** (0.5%) | Stop distance × lot, plus stressed costs to the stop |
| Aggregate open risk | **$50** | Sum over all open positions |
| Gross notional | **$10,000** | Sum over all open positions |
| Margin | **$1,250** | Sum over all open positions |
| Lot minimum / step | 0.01 / 0.01 | **Assumption** until read from the actual account's MT5 symbol spec |

FundedNext's own limits still apply on top: $4,600 floor, $200 daily loss, 3% at risk at any time on funded accounts (realised losses counted).

On a larger account (for example $10k or $25k), scale every dollar limit proportionally, except the lot minimum and step.

## Rules
- **A trade that doesn't fit at the minimum lot is skipped**, never forced: log `size_infeasible`.
- **No variant is created to fit the limits** (for example a tighter stop) unless it is preregistered as a new hypothesis.
- **Results run under older policies stay labelled with that policy.** They are never re-labelled as passing under this one.

## Retired policies (historical labels only)
P0 ($12.50/trade, $1,000 notional, $4,850 floor), Sleeve C ($50/trade), ACCOUNT_C v1–v6 (OPUS 1; v5/v6 $40/trade, $120 danger total), the $4,900 floor / notional cap used in Codex chats, the Nasdaq router's $50/trade.

## Open decision for the owner (recorded, not decided here)
- **CVM does not fit this policy.** Its ~430–520-pip monthly stops risk ≈ $40–50 per 0.01-lot position, three at once.
- Its demo forward test (started 2026-11-27) keeps running unchanged under ACCOUNT_C v5, because changing a live forward test mid-way would spoil it. That is a **demo-only exception**.
- Before CVM is used on any real or challenge account, the owner must choose one:
  - (a) a written CVM exception;
  - (b) a larger account where it fits;
  - (c) drop it.

## Owner decisions 2026-11-27 (later)
1. **$10k sizing basis for monthly FX strategies (BOT-3).** Monthly FX tests are sized as if the account were $10,000. Percentages are unchanged; dollar limits double: $50 per trade, $100 aggregate open risk, $200 daily, $9,400 floor (−$600), $20,000 notional, $2,500 margin. Target: 1–2%/month = $100–200/month.
   - **Why:** the 0.01-lot minimum doesn't scale down. A monthly FX stop of 400–500 pips risks $40–50 at 0.01 lot, which fits 0.5% of $10k but not of $5k.
   - **What it means later:** a passing monthly FX strategy would run on a $10k Stellar Lite account (EAs are allowed; higher challenge fee). Nothing is bought now.
   - Other bots stay on the $5k basis unless they hit the same minimum-lot problem, and must then ask the owner.
2. **No paid data or services until the bot is making money.** M36 (consensus news surprise) and M37 (CLS order flow) stay PARKED.
3. **Balanced long/short FX baskets: total open risk up to 3%** (owner, 2026-11-27 night; chose "Yes, up to 3%").
   - **Applies only to** a portfolio that holds equal numbers of long and short currency positions vs USD, rebalanced together (e.g. EMOM top-3 / bottom-3).
   - On the $10k basis, aggregate open risk (the sum of stops) may reach **$300** instead of $100. This equals FundedNext's own 3%-at-risk ceiling for funded accounts.
   - **Unchanged:** $50 per position, $200 daily loss, $9,400 floor, $20,000 notional, $2,500 margin.
   - **Why:** EMOM's tradable 2-position version had only ~23% power; 6 positions give ~71% at the paper's Sharpe (~29% if the edge has halved).
   - **What it means:** if every stop hit at once, the loss could be $300 (3%), up from $100.
