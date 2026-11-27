# Official broker evidence register (v2, 2026-11-20)

This version supersedes the broker sections of RISK_POLICY_FACT_CHECK.md, OFFICIAL_SOURCE_REGISTRY.md §5 and
CARRY_FINANCING_FEASIBILITY.md §2. Those files are preserved.

**Primary new source:** https://fundednext.com/general-rules/cfds/symbols-and-conditions (no page date shown; read
2026-11-20 by a web-fetch helper; all content readable text). Also read:
https://fundednext.com/general-rules/cfds/trading-platforms.

| Item | Official statement | Status | Earlier evidence |
|---|---|---|---|
| Stellar Lite forex leverage | Challenge **1:100**, funded **1:100** (Stellar 1-Step 1:30; Stellar Instant 1:30) | **Confirmed** | Help-centre tables were images; "1:100" was only seen for generic Stellar and 2-Step |
| Stellar Lite forex commission | **"$7 on Forex and Oil"**; "Commission charged per side, fixed by account model" (1-Step and 2-Step $5; Instant $7) | Amount confirmed. **Billing basis partly unresolved:** "per side" is stated, but the lot basis is not (presumably per standard lot of 100,000). A Stellar Instant help article says commission is "charged only at trade opening", which conflicts with "per side" for that model | Not readable for Lite before |
| Implied cost for 0.01 lot | If $7 per lot per side: $0.07 per side, **$0.14 round trip** | Provisional until the lot basis is confirmed | BASE assumed $0.07 round trip, STRESS $0.10: both understate |
| Swap method | "Calculated on the interest rate difference between the two currencies in the pair"; included in daily and maximum loss | Method stated; **rates not published** on the page ("check the symbol specs") | - |
| Triple swap | "3x swap is charged on Wednesday for Forex and Commodities". The same page also says triple-swap days "vary by instrument and platform" | Wednesday confirmed for forex in general; platform variation unresolved | Help article 11982358 (Wednesday) |
| Overnight / weekend holding | "Both overnight and weekend holding are allowed across every CFDs account, at every stage" | Confirmed | Help article 11982358 |
| Spreads | "Raw spreads starting from 0.0 pips"; live spreads only on the Symbols page | **No historical spreads.** HistData quotes (third-party) are used for cost distributions; they are **not FundedNext prices** | - |
| Minimum lot / step / maximum lot / contract size | Not on these pages. Help centre: no fixed maximum lot; contract size 100,000 | Minimum and step still unconfirmed | Unchanged |
| Platforms and region | MT4, MT5, cTrader, Match-Trader. **US clients (incl. Puerto Rico, American Samoa) can use only Match-Trader.** Platform must be chosen before the first trade; cTrader/Match-Trader carry a one-time $25 fee for global clients | Region-dependent | - |

## Owner actions before any deployment assumption (not done here; no account access)
1. **Confirm the account's region and programme** (Stellar Lite, account size, challenge or funded) and the platform.
   For a US resident, only Match-Trader is available, and EAs are not allowed on Match-Trader.
2. **Read the symbol specification on the actual platform** for AUDUSD, EURUSD, GBPUSD and NZDUSD: contract size,
   minimum and step volume, swap long/short (points or %), triple-swap day, commission per lot per side.
3. **Record live spreads** at representative hours, without trading.

## Assumptions kept for research (unchanged unless the owner confirms otherwise)
- Margin: 1:100 primary, **1:30 conservative stress**.
- Commission sensitivity: $0.07 (BASE), **$0.14 (official per-side reading)**, $0.10 (STRESS).
- Minimum lot 0.01 and step 0.01: provisional.
- Swap scenarios S0-S3: hypothetical; no historical swap quotes exist.
