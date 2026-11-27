# FundedNext account-rules evidence and reconciliation (Stellar Lite, $5,000)

Date: 2026-11-21. Model: claude-opus-5-5.

**Pages re-read 2026-11-21** by a web-fetch helper (read only: no login, purchase or form). Earlier reads
(RISK_POLICY_FACT_CHECK.md 2026-11-20, OFFICIAL_BROKER_EVIDENCE.md v2) are preserved.

**This is category A evidence:** official **published** conditions. It is **not** the actual server specification
(category B), which nobody has read yet.

## 1. Rules as published (2026-11-21)
| Rule | Published statement | $ on $5,000 | Source (page date) |
|---|---|---|---|
| Profit target | Phase 1 8%, Phase 2 4% of initial balance; no time limit | $400 / $200 | [Stellar Lite](https://help.fundednext.com/en/articles/17253939-stellar-lite-account) (2026-11-05) |
| Daily loss limit | 4% of **initial balance**. Includes closed results, **open (floating) positions, swaps, commissions and fees**. Profit earned earlier that day **raises** that day's limit. Resets 00:00 server time | $200 | [Daily loss](https://help.fundednext.com/en/articles/8019811-how-can-i-calculate-the-daily-loss-limit) (2026-04-08). The Lite 4% is from the Lite page; this page's examples use 5% (2-Step) |
| Maximum loss | 8% of initial balance (an optional add-on raises it to 10%) | floor $4,600 | Lite page; [Max loss](https://help.fundednext.com/en/articles/8019915-what-is-the-maximum-loss-limit) (2026-09-21) |
| Funded-stage risk rule | At most **3% of initial balance at risk at any time**: stop-loss-based potential loss plus realised and floating losses across trades. **Swaps and commission excluded.** 1st breach: warning plus profit deduction; 2nd: permanent reclassification to 1% | $150 | [Risk limits](https://help.fundednext.com/en/articles/14702245-what-are-the-risk-limits-on-a-fundednext-account) (2026-07-06) |
| Minimum trading days | 2 calendar days per phase, at least 1 trade per day | - | Lite page |
| Leverage | Forex **1:100** (challenge and funded) | - | [Symbols and conditions](https://fundednext.com/general-rules/cfds/symbols-and-conditions) (no page date). The leverage help article's tables are images (unreadable) |
| Commission | **$7** on forex, "charged per side"; **lot basis not stated** | $0.07-0.14 per 0.01-lot round trip | Symbols and conditions |
| Swap | Based on the interest differential; counts toward daily and maximum loss | - | Symbols and conditions |
| Holding | Overnight and weekend allowed | - | Symbols and conditions |
| Maximum lot | No fixed maximum (margin permitting) | - | [Max lot](https://help.fundednext.com/en/articles/11982225-what-is-the-maximum-lot-size-in-fundednext) (2026-02-24) |
| Minimum lot, lot step, stop level, margin call, stop-out | **Not published** on any page read | - | - |
| EAs | MT4/MT5 accounts below $50k: allowed with an **EA usage fee** (add-on). $50k and above: manual only. **cTrader and Match-Trader: no EAs at any size** | - | [EAs](https://help.fundednext.com/en/articles/8020763-do-you-allow-eas-indicators) (2026-09-08) |
| Margin | "No formal margin limit"; 20-30% utilisation recommended | - | Risk-limits page |
| News rule, restricted strategies, Quick Strike under 30% | As recorded in RISK_POLICY_FACT_CHECK.md (unchanged) | - | - |
| Server time | GMT+2, or GMT+3 under daylight saving | - | Session-time page (2026-07-17) |

## 2. Conflicts and how they are reconciled
**Rule:** never take the more favourable reading silently. Research uses the **stricter** reading, and the conflict stays
open until the owner confirms it on the actual account.

| # | Conflict | Readings | Research treatment (stricter) | Resolve by |
|---|---|---|---|---|
| 1 | Minimum trading days | 2 days per phase (current) vs **5 days** plus a 21-day first payout for accounts bought or reset before 12 Oct 2026 (legacy text on the same page) | Assume **5 days** unless the purchase date is on or after 12 Oct 2026 | Account purchase date / dashboard |
| 2 | Maximum-loss floor | "Balance **or equity** must not fall below 92%" (Lite page) vs "balance cannot fall below" (max-loss page) | **Equity** (floating losses count) | Account dashboard or support |
| 3 | Triple swap | "3x on Wednesday for Forex" vs "triple-swap days vary by instrument and platform" (same page) | Wednesday in scenarios; **unknown for execution** until read from the symbol specification | Server spec ("3-days swap" field) |
| 4 | Commission basis | "$7 … per side" with no lot basis; an earlier Stellar **Instant** article said commission is charged only at opening | **$7 per lot per side** ($0.14 per 0.01-lot round trip): the most expensive reading | Server spec / first-trade statement (owner, not the research) |
| 5 | EA platform scope | Lite page: EAs free below $50k (no platform limit) vs EA page: MT4/MT5 only, with a usage fee; never on cTrader or Match-Trader | **EAs only on MT4/MT5, with a fee; impossible on Match-Trader** (the only platform for US clients) | Owner's platform and region |
| 6 | Leverage | 1:100 (symbols page text) vs leverage help tables (images, unreadable) | 1:100 for margin arithmetic; **1:30 stress** in conservative mode | Server spec / account dashboard |
| 7 | Swaps in limits | Included in daily and maximum loss; **excluded** from the 3% funded risk rule | Not a contradiction (different metrics). Both are modelled | - |
| 8 | Account sizes in add-ons | Add-on lists mention $6k and $15k sizes that are absent from the size table | Irrelevant to the $5,000 baseline; noted | - |

## 3. Internal research limits (unchanged baseline; NOT FundedNext rules)
- $12.50 per-trade cost-inclusive planned stop risk.
- $25 aggregate planned stop risk.
- $50 daily loss.
- $150 overall loss.
- P0 $1,000 notional baseline; P1 $5,000 research only.

These are stricter than every published firm limit: daily $200, maximum loss $400, funded 3% = $150 at any time.
