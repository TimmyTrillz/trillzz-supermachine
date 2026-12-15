# Risk-policy fact check: mandatory rules, internal rules and provisional assumptions

Date: 2026-11-20. Model: claude-opus-5-5.

**Sources:** official FundedNext help-centre pages (help.fundednext.com), read this session by a web-fetch helper.
Each row gives the URL and the page's own modification date. Nothing was logged into, purchased, downloaded or
submitted.

**Caveats:**
- Several key tables (leverage, forex commission) are published only as images and could not be read. They are
  marked **NOT CONFIRMED** rather than filled in.
- Rules change; re-check before any real use.
- While reading one page, the helper saw text inside the fetched content asking it to create an unrelated document.
  The helper ignored it and nothing was created.

## A. Mandatory account rules (FundedNext Stellar Lite, $5,000 size; stated in readable page text)
| Rule | What the official page says | $ on $5,000 | Source (page date) |
|---|---|---|---|
| Profit target | Phase 1: 8%; Phase 2: 4% of initial balance. No time limit. Funded stage: no target | $400 / $200 | [Stellar Lite](https://help.fundednext.com/en/articles/17253939-stellar-lite-account) (2026-11-05) |
| Minimum trading days | "2 separate calendar days per phase, with a minimum of 1 trade per day". Note: the same page also contains legacy text mentioning 5 minimum days for accounts bought before 12 Oct 2026. **Inconsistent; clarify with FundedNext** | - | same |
| Daily loss limit | 4% of **initial balance** per day. It counts closed trades plus open (floating) positions, swaps, commissions and fees. That day's profit adds headroom. Resets 00:00 server time | $200 | [Daily loss](https://help.fundednext.com/en/articles/8019811-how-can-i-calculate-the-daily-loss-limit) (2026-04-08) |
| Maximum loss | 8% of initial balance; balance **or equity** must never fall below 92% of initial balance (static, not trailing) | equity floor $4,600 | [Max loss](https://help.fundednext.com/en/articles/8019915-what-is-the-maximum-loss-limit) (2026-09-21) |
| Funded-stage risk rule | Risk at most **3% at any time** (realised plus floating, across trades, against initial balance). Swaps and commission are excluded. Warning on the first breach; then reclassification to 1%. Applies to funded accounts, not challenge phases | $150 | [Risk limits](https://help.fundednext.com/en/articles/14702245-what-are-the-risk-limits-on-a-fundednext-account) (2026-07-06) |
| Maximum lot size | "There is no fixed maximum lot size" (challenge, including Stellar Lite, and funded accounts) | - | [Max lot](https://help.fundednext.com/en/articles/11982225-what-is-the-maximum-lot-size-in-fundednext) (2026-02-24) |
| Contract size | Forex 100,000 units per lot, all accounts | 0.01 lot = 1,000 units | [Contract size](https://help.fundednext.com/en/articles/8020350-what-is-the-contract-size-of-the-instruments) (2026-11-20) |
| News rule | Funded stage only (challenge exempt): trades opened or closed within 5 minutes before or after a listed high-impact news event on a correlated pair count only 40% of their profit; losses count fully. Holding through news is allowed | - | [News trading](https://help.fundednext.com/en/articles/10701447-is-news-trading-allowed-at-fundednext) (2026-09-08) |
| Restricted strategies | Settlement window 00:00-02:00 server time (trades may be reviewed or voided); one-sided betting; HFT; grid; tick scalping; latency trading; arbitrage. Quick Strike (positions under 30s) 30% or more is a violation. Hedging within one account is allowed | - | [Prohibited strategies](https://help.fundednext.com/en/articles/8020351-what-are-the-restricted-prohibited-trading-strategies-at-fundednext) (2026-11-13) |
| Server time | GMT+2, or GMT+3 under daylight saving. 24/5 trading | - | [Session time](https://help.fundednext.com/en/articles/9857265-trading-session-time) (2026-07-17) |
| EAs | Allowed on MT4/MT5 for accounts below $50,000, with conditions; not on cTrader or Match-Trader. **Conflict:** this page mentions an EA usage fee, while the Lite page lists an "EA Add-On" for the $5k size | - | [EAs](https://help.fundednext.com/en/articles/8020763-do-you-allow-eas-indicators) (2026-09-08) |
| Overnight and weekend | Allowed on Stellar Lite. Swaps count toward daily loss. Triple swap on Wednesday for forex. A swap-free option exists at a higher price | - | [Overnight](https://help.fundednext.com/en/articles/11982358-does-fundednext-allow-holding-trades-over-the-night-weekend) (2026-09-08) |

## B. Internal capital-preservation rules (this project's own choices, NOT FundedNext rules)
| Rule | Value | Status |
|---|---|---|
| Aggregate gross notional ceiling | $1,000 (P0). P1 $5,000 and P2 $10,000 are research comparison scenarios only | **Internal.** FundedNext publishes no such cap. The earlier "most strategies cannot execute" conclusion is a consequence of this internal cap, not of the account rules |
| Per-trade cash stop-risk | $12.50 (0.25%), including modelled spread, slippage, commission and a 5-pip gap allowance | Internal |
| Aggregate simultaneous stop-risk | $25 (0.5%), with no diversification credit | Internal, new this round; justified in `outputs/v8/V8_RISK_POLICY_PREREGISTRATION.md` |
| Daily loss stop | $50 (1%), on floating equity | Internal; the firm's limit is $200 |
| Overall drawdown stop | $150 (3%) below $5,000, static | Internal; the firm's limit is $400 |
| Margin utilisation | at most 20% of equity | FundedNext's published "safe" **guidance** ([margin](https://help.fundednext.com/en/articles/10816788-how-to-calculate-margin-utilization), 2026-01-10), adopted internally. Not a firm rule |

## C. Provisional broker assumptions (not confirmed by a readable official source)
| Item | Assumption used | Why provisional |
|---|---|---|
| Leverage for forex | 1:100 for margin; 1:30 used as a conservative check | The help page [leverage table](https://help.fundednext.com/en/articles/8019669-what-is-the-leverage-of-the-trading-account) is an **image** (unread). 1:100 appears only as a "Stellar Account" example in a [general article](https://help.fundednext.com/en/articles/10804932-understanding-leverage-in-forex-trading). **NOT CONFIRMED for Stellar Lite.** The owner's note of 1:100 is consistent with that example but was not verified from the Lite table |
| Minimum volume and step | 0.01 lot, step 0.01 | Not stated in readable text (MT4/MT5 retail convention) |
| Margin call / stop-out levels | not modelled | Not stated on the pages read |
| Forex commission | $0.07 per 0.01 lot round turn (BASE), $0.10 (STRESS) | The Stellar commission table is an image. The Stellar **Instant** page says "$7 per lot for forex" on open; not Lite-specific |
| Spreads, slippage | BASE / STRESS models in ENGINE_AUDIT.md (max of assumed and recorded) | No published spreads read |
| Swap rates | 0.5 / 1.0 / 2.0 pips per night sensitivity (engine v5) | Per-symbol swaps are not published in readable text |
| Broker clock | UTC+2/+3 on EU DST rules | Inferred from FOMC and payroll timing; consistent with the server-time page |

## What changed versus earlier rounds
- The $1,000 cap is now explicitly labelled **internal**. Whether to keep it is an owner decision informed by the
  scenario analysis (RISK_POLICY_SCENARIOS.csv).
- A third mandatory rule now matters at the funded stage: the 3% simultaneous-risk rule. Our $25 aggregate stop-risk
  cap is one sixth of it.
- Leverage could **not** be confirmed for Stellar Lite. In every scenario margin is non-binding even at 1:30: P2 needs
  $333, 6.7% of equity. So leverage does not decide the policy question; the internal risk caps do.
