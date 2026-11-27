# Multi-pair FX research decision

27 November 2026. Read the linked Claude Code session **Bot skills organization** and the local M80 report. M80 recorded approximately $822 before costs, a random-direction p-value of 0.01, and a loss of $702 after costs across 2018–2024. Only one year was profitable. Keep M80 closed. Reducing four legs to one AUD/JPY trade changes the exposure as well as the execution cost, so the result motivates a separate hypothesis. The old M80 sample is development data for that hypothesis.

## EUR/USD check completed today

Repriced the v2 trend pullback’s fixed archived fills using the baseline fields in `v2/artifacts/comparison.json` and `v2/artifacts/comparison-full-development.json`. The earlier block is full development less the comparable slice. Bid/ask price P&L, fills, stop sizing and spread stay fixed. Round-trip lots are `(before_commission_pnl - archived_net) / 14`, and net at any fee rate is price P&L less lots times that rate. The $7 column is a round-trip sensitivity. FundedNext's published Stellar Lite schedule lists $7 per side for FX. [Symbols and conditions](https://fundednext.com/general-rules/cfds/symbols-and-conditions)

| Development block | Fills | Zero commission | $7/lot round trip | $14/lot round trip |
|---|---:|---:|---:|---:|
| January 2023–December 2024 | 96 | −$7.11 | −$66.96 | −$126.81 |
| January 2025–October 2026 | 80 | +$9.31 | −$42.28 | −$93.87 |

The later block breaks even at about $1.26 per round-trip lot. At its observed pace, 80 fills over 478 weekdays project to 30 whole fills in 180 weekdays. That is about $3.49 before commission at the observed average, versus $400 required and $13.33 net required per fill. This is a pace check, with no path replay or position resizing. Cheaper fees leave this setup closed. These are archived development aggregates. No held-out prices, orders or live systems were accessed.

## AUD/JPY data inventory

The M80 archive has annual MT5 M15 bar files for US500, AUD/USD and USD/JPY in all seven years from 2018 through 2024, and zero direct AUD/JPY files in that series. This is a file-presence check. Endpoint coverage and clock alignment remain unverified. Multiplying the two USD legs can approximate the cross price for diagnostics. A tradable result requires direct AUD/JPY bid/ask data and a causal JPY-to-USD conversion, with spreads, commissions, slippage and any applicable rollover modeled. FundedNext lists AUD/JPY. [Tradable assets](https://help.fundednext.com/en/articles/8224087-fundednext-tradable-assets-what-can-i-trade-on-fundednext-cfd-accounts)

Before running returns, verify the US500 CFD’s completed-session timing and coverage, and obtain documented direct AUD/JPY quotes for development dates. Freeze a single direction, entry/exit clock, stop and USD lot calculation at the existing $12.50 planned risk. Use the original profitability, stress, frequency, $400 pace and two-phase gates. Keep Claude’s 2025+ holdout and this project’s November 2026 onward holdout sealed. The shared portfolio is a later comparison of independently qualified strategies against their standalone results. It must reserve risk across all strategies and account for overlapping currency exposure and fill timing. No deployment change was made.
