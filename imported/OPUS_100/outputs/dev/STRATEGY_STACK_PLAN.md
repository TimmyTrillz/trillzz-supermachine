# Strategy-stack plan for 1% a month on $5k (forex only, counting only) (2026-11-27)

- **Status:** counting only. **No returns were computed**, nothing was sealed and nothing was downloaded. I did not message True Opus; I read LANES.md and its logged results.
- **Pass odds:** from `trillzz-challenge-math` at 0.8% risk, 12 months, with the FundedNext rules as read on 2026-11-27.

## 1. Inventory: every forex mechanism not in DO_NOT_RETEST
| Mechanism | Status / evidence | Strength (Sharpe) | Trades/month | Hold | Fits $5k (v6)? | Correlation with CVM | Usable now? |
|---|---|---|---|---|---|---|---|
| **CVM** (carry + value + momentum) | **sealed PASS**, live on demo (v5) | about 0.55 (1976–2024); about 0.42 (2010–24) | about 3 | monthly | yes, but uses 3 slots ($120 of the $140) | — | **YES (proven)** |
| M19 carry / M38 value | open, but **already inside CVM** | — | — | monthly | — | high (same signals) | no extra value |
| **M67 dollar carry** (Lustig, Roussanov & Verdelhan 2014) | not yet gated (OPUS 1) | about 0.7–0.9 before costs (1983–2010, from the abstract and literature); recent years weaker | 1 rebalance, 1–3 positions | monthly | only $20 is left after CVM. That doesn't fit at a monthly stop, so CVM's slots would have to be shared | low (dollar timing vs cross-section) | **GATE next** |
| M12 FOMC pre-announcement short USD | open, research only | small per year | about 0.7 | 1 day | yes | low | no: **too rare** |
| M23 risk-off → USD vs AUD | open, inconclusive (1–42 trades) | unknown | rare | days | yes | low | no: **too rare** |
| M30 leveraged-fund crowding (COT) | open, inconclusive (3 trades) | unknown | rare | weekly | yes | low | no: rare; positioning flow = True Opus's lane |
| M21 Treasury shock → AUD (steepening variant) | other variants closed; this one inconclusive with a point-in-time data defect | unknown | about 4 | 1 day | yes | low | no: event lane (True Opus); the data defect blocks it |
| M14 / M27 / M59 | "contested", but their main variants are closed or failed the power gate | — | — | — | — | — | no |
| **M37 CLS volume / order flow** → e.g. RevL (Gargano, Riddiough & Sarno 2017, **read in full**) | parked: **needs paid CLS data** (True Opus's M37, awaiting a quote) | **1.82 before costs** (2011–16), about 0.115 SD/day, marginal at retail costs | about 20+ | 1 day | yes (small stops) | low | **no: paid data** |
| M36 consensus macro surprise | parked: **needs paid consensus data** (True Opus) | unknown | about 4–8 | 1 day | yes | low | no: paid data |
| M31, M33, M34, M54–M57 (funding stress, futures lag, options, ticks, news, dealer levels) | blocked by data | — | — | — | — | — | no |

## 2. Combination math
| Stack | Portfolio Sharpe | Trades/month | % per month on $5k | Pass both phases ≤ 12 months | Fail |
|---|---|---|---|---|---|
| Zero-edge luck baseline (4 trades/month) | 0 | 4 | 0% | 1.8% | 12.8% |
| **CVM alone (v6)** | about 0.42 | 3 | **about 0.1%** (1.2% a year) | **1.9%** | 3.2% |
| **CVM + dollar carry (best case if M67 passes)** | about 0.65 (if uncorrelated) | 4 | **about 0.15–0.2%** | **7.4%** | 4.2% |
| **What 1% a month needs:** about 4 fast, uncorrelated edges of Sharpe about 0.5 | about 1.0 | 20 | about 1% | **59%** | 29% |

- **Why the slow stack stays small:** on $5k, slow positions can carry only about 3% of account movement a year inside the v6 / FundedNext limits. Even a perfect slow stack can't reach 1% a month.

## 3. Verdict and ranking
- **How close can the inventory get?** About **0.15–0.2% a month**. That is about **one fifth of the 1% target**, even if dollar carry passes.
- **What's missing:**
  - **about 3 fast (daily-to-weekly) forex edges** with Sharpe about 0.5, unrelated to CVM;
  - on our free data, none are left alive;
  - the only published ones strong enough need **paid data**: CLS volume (RevL) or consensus forecasts.
- **Ranking:**
  1. **M67 dollar carry:** data-ready and in my lane. It makes the slow base steadier, but it can't reach the target.
  2. **CLS volume data** (via True Opus's M37 quote): the only route that could plausibly supply fast edges. This is an **owner decision about paid data**.
  3. Everything else: too rare, closed, or blocked.
- **Recommended ONE to gate next:** **M67 dollar carry.** No M-ID is claimed beyond M67, which is already logged.
