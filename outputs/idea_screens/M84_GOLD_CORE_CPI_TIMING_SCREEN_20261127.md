# BOT-2 timing screen — M84 XAUUSD response to U.S. core-CPI surprises

**Date:** 2026-11-27  
**Decision:** KILL at idea screen. Instrument and minimum-lot risk fit; the published per-event move does not clear the monthly contribution bar, even under a deliberately generous capture and low-cost assumption. No directional returns were replayed and no 2025+ market data was used.

## Instrument and $25 sizing gate (completed before literature review)

FundedNext lists XAUUSD (Gold) as a tradable commodity. Its Stellar Lite conditions list metals commission as 0.0018% per side and commodity leverage as 1:25 during the challenge. The local project specification assumes 100 oz per lot, making 0.01 lot = 1 oz; the actual account MT5 contract specification remains to be confirmed.

Frozen sizing screen: 0.01 lot, $15/oz stop, intraday close before rollover. Using the local conservative gold round-trip cost of $4.52/oz (the project sealed cost view, including spread, slippage and commission), loss at the stop is **$19.52** per trade. That fits the $25 cap with $5.48 room, before any gap/slippage beyond the stress assumption. At a deliberately round $2,000/oz reference price, notional is $2,000 and challenge margin at 1:25 is about $80. No overnight hold means $0 swap by design. The $15 stop is a feasibility assumption, not a fitted or validated stop.

Official instrument and commission source: https://fundednext.com/general-rules/cfds/symbols-and-conditions. Cost assumptions: `.claude/skills/trillzz-costs/SKILL.md`; risk cap: `risk/RISK_POLICY.md`.

## Register check and hypothesis

The fetched latest register was checked. It contains M65 (a broad US macro-release-day USD premium), M12 (pre-FOMC short-USD), gold session/fix tests, and gold intraday setups, but no gold direction conditional on a U.S. core-CPI surprise. M84 tests a distinct instrument-specific response.

Literature-only candidate rule: at the scheduled U.S. core-CPI release, define surprise using the standardized release surprise; after the first five minutes, go short XAUUSD for a positive surprise or long XAUUSD for a negative surprise, then exit at +25 minutes. Skip a zero surprise. Stop: fixed $15/oz from entry. This is a preflight hypothesis only; it is not a sealed test protocol.

## Source, frequency, and cost-adjusted ceiling

New York Fed Staff Report 1052 Table 6 reports a **−0.19%** gold response per one-standard-deviation core-CPI surprise in the 30-minute window from five minutes before to 25 minutes after the release, for 2017–2022. Table 8 reports −0.10% in the one-hour event window for 2000–2022. The sample ends in 2022. These are futures regression estimates, not FundedNext CFD trades. Source: https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr1052.pdf

At $2,000/oz, the larger, more recent coefficient translates to **$3.80 gross per 1 oz** for a one-standard-deviation surprise. As an optimistic published-response proxy, this grants the strategy the *entire* reported −5/+25-minute response even though entry is after +5 minutes; the paper does not isolate the +5-to-+25-minute return. The lowest previously supplied gold cost sensitivity ($0.35/oz) leaves **$3.45 net/trade**; the $0.69 sensitivity leaves $3.11; the local conservative $4.52 view gives **−$0.72**. Actual FundedNext spread/slippage at CPI time is unverified; these cost sensitivities are not represented as verified FundedNext execution costs.

U.S. core CPI is released monthly, giving approximately **1 eligible event/month** before excluding zero surprises or unusable quotes. At that frequency:

- BOT contribution bar: $16.50 net/month requires **$16.50 net/event**.
- $400 Phase 1 pace in 8 months ($50/month) requires **$50 net/event**.
- $400 Phase 1 pace in 4 months ($100/month) requires **$100 net/event**.

Even the optimistic $3.45 net/event proxy is only about one-fifth of the $16.50 contribution hurdle and about 3.5%–7% of the per-event net needed for the $400 pace. The corresponding gross move required is $16.85 for the contribution hurdle at $0.35 cost, and $50.35–$100.35 for the $400 pace. The published one-standard-deviation gross response is $3.80. The $15 stop fits the owner risk cap but cannot make the literature effect larger.

## Exact blocker and disposition

**Blocker:** the strongest usable published estimate is below costs-to-target economics. Even granting full capture of a response window that partly occurs before the proposed entry, the best prior cost sensitivity yields only $3.45 net per one-standard-deviation event versus $16.50 required per monthly strategy contribution and $50–$100 per event for the documented 4–8 month Phase 1 pace. The conservative cost view is net negative. No preregistration or return test is warranted.

M84 is closed at idea screen with zero counted tests. This is an economic screen failure, not evidence that the published event response is absent.
