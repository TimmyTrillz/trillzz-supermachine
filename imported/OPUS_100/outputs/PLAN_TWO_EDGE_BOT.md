# Plan: the realistic two-edge bot and the path to funding (planning only), 2026-11-27

- **Inputs, all results on file:**
  - the CVM sealed test (`99d60a5a` + RA1);
  - the CVM demo, running since 2026-11-27 on one chart;
  - the edge #2 override replay (`aaccdf12`, NOT validated);
  - `ACCOUNT_SIZE_SCENARIOS.md` and `RISK_LEVEL_SCENARIOS.md`;
  - the FundedNext pages read 2026-11-27.
- **Nothing is traded, bought or changed by this plan.**

## 1. What the bot would trade (at a $25k FundedNext Stellar Lite account)
| Edge | What | Positions | Risk |
|---|---|---|---|
| **CVM** (currency carry + value + momentum) | 7 USD pairs; top 3 by combined score; monthly rebalance; 0.05 lots (0.01 per $5k) with the sealed monthly stop | up to 3 | up to 0.8% each ($200) |
| **Edge #2** (12-month trend) | gold + US tech index (Nasdaq) + Japan index (Nikkei); monthly; 2× monthly-volatility stop | up to 3 | together at most one 0.8% slot ($200, so ~$67 each) |

**Owner decisions it needs** (none are made yet; each would be a new sealed policy, v6):

| Decision | Options | FundedNext rules | Recommendation |
|---|---|---|---|
| **Position cap** | 3 (v5) → **6** | FundedNext has no position-count limit; only total risk counts (3% funded) | 6, with total risk unchanged: more, smaller bets, which is the diversification we want |
| **Danger total** | 2.4% (v5) → 2.8% or 3.0% | The funded rule is **3% maximum**, counting stop risk plus floating and realised losses. Breach 1 = warning and loss of that trade's profit; breach 2 = cut to 1% for good | **2.8%**: most of the extra return (the 3% diagnostic tripled CVM's 2010–24 return), with a small buffer below the 3% line. Exactly 3% leaves no room for slippage |
| **EA add-on** | buy / don't buy | Bots are allowed on MT4/MT5 **below $50k** only, with the EA add-on (price not on file) | needed for any automated account; $25k is the largest size allowed |
| **Account size** | $5k / $10k / $25k | Rules are identical percentages; fees on file: $32.99 / $59.99 / $139.99, refunded with the 3rd payout | **$25k only if** edge #2 is proven, because gold only fits next to CVM at $25k; otherwise $5–10k |

## 2. Evidence still missing before edge #2 can join the demo
1. **A live definition.**
   - **The problem:** the replay used World Bank **monthly averages** for gold and FRED index closes. A live bot must use **MT5 month-end closes**, which changes the rule.
   - **What's needed:** a new sealed pre-registration on MT5 prices, and a check that the demo has enough gold and index history (a read-only bar count) for the 12-month signal and 36-month volatility.
2. **Somewhere indices can actually trade.**
   - **The problem:** the MetaQuotes demo **disables all index CFDs**. Gold (XAUUSD) is tradable there.
   - **Options:** (a) demo edge #2 as **gold-only** on MetaQuotes; or (b) the owner opens a demo with a broker or prop platform where indices trade.
   - **Still unpublished by FundedNext:** minimum lot, lot step and swaps; contract size is 10 for indices and 100 oz for gold.
3. **Its own sealed forward plan and demo run.** At least 6 months, mechanics-only, like CVM's. It **cannot** reuse CVM's plan.
4. **The CVM demo must run to its sealed minimum:** 6 months and 6 rebalances from 2026-12-01, so it is judged on or after about **2027-06-01**.

## 3. Money and time, honestly ($25k, risk ×1, from the sealed series)
| Scenario | Pass both phases | Fail | Median time to pass | Profit per year |
|---|---|---|---|---|
| CVM + edge #2, **1976–2009-like** markets | about 78–82% | 0–5% | about **5 years** (61–62 months) | about $530 |
| CVM + edge #2, **2010–2024-like** markets | **0%** within 15 years | about 2% | — | about $106 |
| Same, with danger total raised to 3% (diagnostic) | higher | higher | still years | CVM part about $260 a year on 2010–24 |

**If recent conditions continue, this bot will not pass a FundedNext challenge in any useful time.** Its job then is a verified, steady, small-profit demo track record. It is not a fast-payout machine.

## 4. Roadmap (owner action = 🧑, Claude action = 🤖)
| When | Step | Who | Cost |
|---|---|---|---|
| Now → 2027-06 | CVM demo runs untouched; weekly read-only checks; monthly input refresh by the last weekday of each month | 🤖 checks, 🧑 approves downloads | $0 |
| 2 Dec 2026 | First scheduled rebalance; weekly check #1 | 🤖 | $0 |
| Dec 2026 | Decide on v6 (position cap 6, danger total 2.8%) for **future** bots only; the live test stays on v5 | 🧑 | $0 |
| Dec 2026 – Jan 2027 | Edge #2 live re-specification on MT5 month-end closes: read-only history check, sealed pre-registration, EA v2 (two edges) compile-only, Strategy Tester mechanics check | 🤖 (🧑 runs the read-only script on a spare chart) | $0 |
| Jan 2027 | Choose where edge #2 demos: gold-only on MetaQuotes, or open an index-capable demo | 🧑 | $0 |
| Feb 2027 → Aug 2027 | Edge #2 demo forward test (6 months), on its own dedicated demo account | 🧑 attaches, 🤖 checks | $0 |
| ~Jun 2027 | **Judge the CVM forward test** (sealed rules) | 🤖 | $0 |
| ~Aug 2027 | **Judge the edge #2 forward test** | 🤖 | $0 |
| After both | Owner decides whether a $25k Stellar Lite + EA add-on is worth it, given the honest time and money figures above | 🧑 | $139.99 + add-on |

**Bottom line:** the realistic plan is slow and cheap. It proves a working two-edge bot on demo through 2027 before any money is spent. Expect a small, steady result, not a fast payout.
