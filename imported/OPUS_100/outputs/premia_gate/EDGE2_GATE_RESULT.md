# Edge #2 gate: multi-asset trend (stock indices + gold): FAIL, 2026-11-27 (gate only, no returns)

- **Registry:** no TRILLZZ project has tested indices or gold. M01 (time-series momentum) was closed **in FX only**, so trend on indices and metals is a **new configuration in new asset classes**, not a duplicate.
- **M = 126** distinct configurations (including this one), so K = **4.20**.
- **The live CVM bot was not touched.**

## What the demo can actually trade (2026-11-26 spec export)
- **Stock indices:** all **26 index CFDs** (US500, USTEC, US30, DE40, UK100, JPN225 and others) are **`trade_mode = DISABLED`** on this MetaQuotes demo. **They cannot be traded here at all.**
- **Metals tradable at the minimum lot:**

| Metal | Min lot (= size) | Notional | Stop that keeps risk at the $40 cap | Chance the stop is touched in a month | Fits v5? |
|---|---|---|---|---|---|
| Gold XAUUSD | 0.01 = 1 oz | ~$2,620 | 1.5% move | **~73%** | **no** |
| Silver XAGUSD | 0.01 = 50 oz | ~$1,450 | 2.8% move | **~73%** | **no** |
| Platinum XPTUSD | 0.1 = 0.1 oz | ~$93 | 43% move | ~0% | yes, but the swings are only about $6–9 a month: too small to matter |
| Palladium XPDUSD | 0.1 = 0.1 oz | ~$92 | 43% move | ~0% | yes, same problem |

- **Base metals:** LEAD and NICKEL charge about 17–19% a year to hold long; ALUMINIUM and COPPER are close-only.
- **Basis of these figures:** prices are approximate end-2024 levels; volatilities are typical literature values, not computed.

## Free long history (FRED and official pages, read-only)
| Market | Source | Status | Licence |
|---|---|---|---|
| Nasdaq | FRED NASDAQCOM | daily | "pre-approval required" |
| Nikkei | FRED NIKKEI225 | daily | research use allowed |
| S&P 500 and Dow | FRED SP500, DJIA | **only 10 years**, and reproduction needs permission | |
| Gold | LBMA, formerly on FRED | **removed from FRED in 2022** | |
| Gold | World Bank Pink Sheet | monthly file exists; gold and start year not confirmed | CC BY 4.0 likely, not confirmed |
| S&P since 1871 | Shiller | site unreachable | |
| Any | MT5 demo history | **not checked**: MT5 must stay open for the live bot, so no script was run | |

## Power (unconditional; literature values marked "not read")
- **Required per-trade Sharpe:** with about 600 months and breadth about 2.5 (developed indices move together, correlation about 0.6–0.9; gold about 0), it is about **0.108, before costs**.
- **Costs:** index financing on long holds is about 5–7% a year, roughly 11% of a monthly move. Gold's long swap is about $3.8 a month at 1 oz, about 3% of its monthly move.
- **Expected edge:** published per-instrument trend Sharpe is about 0.3–0.4 a year, i.e. **0.09–0.12 per month** (Moskowitz, Ooi & Pedersen 2012; not read this session). That is **below** the required 0.11 plus cost.
- **Combined with CVM:** if edge #2 had an annual Sharpe of about 0.35, uncorrelated with FX carry, the two together would be about 0.61, against 0.50 for CVM alone.

## Verdict: FAIL
- **P3 feasibility:** indices are not tradable on this demo, and gold and silver at the minimum lot don't fit the £40 per-trade cap with a monthly stop.
- **P2 power:** the published effect size is below what is required.

**What would have to change:**
1. **A platform where indices are tradable.** FundedNext's own servers list indices, so its published symbol specs would need checking.
2. **A larger account, so gold fits.** A monthly gold stop of about 2 standard deviations at 1 oz needs about $230 of risk per trade. At 0.8% per trade, that means an account of about **$30k**.
3. **Fine-grained sizing (index CFDs with small contract sizes) plus a cap on positions higher than 3,** with total risk kept the same. That is an owner policy decision.

**No downloads requested.**
