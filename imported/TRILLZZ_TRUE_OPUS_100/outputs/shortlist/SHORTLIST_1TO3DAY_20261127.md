# Shortlist: 1-3 day (and same-day session) mechanisms on data we own (counting only, 2026-11-27)

Model claude-opus-5-5. Skills used: trillzz-team, trillzz-idea-screen, trillzz-challenge-math. **No returns computed.**

**Team check:**
- OPUS 1 is working on its "M62" (US macro-release-day currency premium; reading a UIP high-frequency paper). Per
  LANES.md, True Opus skips anything macro-release-related.
- **ID clash:** True Opus already used M62 for equity turn-of-month (sealed 4eee8d1e). The shared-registry rebuild must
  renumber one of the two.

**Counting basis:**
- K = 3.865 (test #41).
- Holding-window cost/RMS:
  - 1 day: 0.07;
  - gold session hold: 0.06 (measured 5-6%);
  - 4h: 0.15.
- Ceiling 0.150.
- Data: MT5 M15 2010-2024 (15 years).

| # | Mechanism (who is forced to trade) | Registry | Hold | Trades/mo | N_eff vs needed | Verdict |
|---|---|---|---|---|---|---|
| 1 | **Gold session drift**: Asian physical buyers (China/India jewellery, central banks, local ETFs) buy in Asian/London hours; Western futures/ETF selling in New York hours | **New** (nearest closed: M44 same-time persistence, M10 home-currency hours; F06 family has 0 successes) | 1 session, same day, no swap | ~21 | 4,160 vs 1,851 | **PASSES counting**, with margin |
| 2 | **Daily equity-hedge rebalancing**: investors with fixed hedge ratios must buy or sell currency after their foreign stocks move (US500 / DE40 day t -> 7 FX pairs day t+1) | Daily horizon of **M06** (BLOCKED, never tested); neighbours M14 and M21 CONTESTED | 1 day | ~146 (7 pairs) | ~6,500 vs 2,343 | **PASSES counting**, but the mechanism is weak (most hedgers rebalance monthly) |
| 3 | **USD to gold lag**: gold catches up next session to a dollar move (Asian buyers react to the prior US session) | Like **M14** (CONTESTED) | 1 session | ~21 | ~4,200 vs 2,343 | Passes counting; weakest reason (arbitrage is fast) |
| 4 | Weekend-gap partial reversal | **M27** CONTESTED | 1 day | ~30 | 1,365 vs 2,343 | **FAILS counting** (needs 26 years) |
| 5 | Month-end equity-hedge flow | M06 BLOCKED | 1 day | 7 | 368 vs 2,343 | **FAILS counting** (rare) |
| 6 | Quarter-end USD window dressing (bank balance sheets) | not in registry | 1-3 days | 2 | ~130 | **FAILS counting** (rare) |
| 7 | Wednesday triple-swap avoidance by carry traders | not in registry | hours | 17 | - | **FAILS on cost** |
| 8 | Gold/silver ratio reversion | close to closed M09 (relative value); no forced flow | 1-3 days | ~10 | 1,800 vs 2,343 | **FAILS counting**; indicator only |
| 9 | Gotobi / Tokyo-fix importer USD demand | **M41 CLOSED** (cost) | hours | - | - | KILL |
| 10 | Reversal after a big day (liquidity provision) | **M25, M26 CLOSED**; factory B1 2/72 | 1-3 days | - | - | KILL |
| 11 | Home currency weak in home hours | **M10 CLOSED** | session | - | - | KILL |
| 12 | Macro-release-day premium | OPUS 1's lane (their M62) | - | - | - | skip (lane) |

## Challenge odds (FundedNext 2-phase, 6 months, 1% risk; luck baseline 22%)

| Edge (annual Sharpe) | Pass both phases | Fail |
|---|---|---|
| 0 (luck) | 22% | 51% |
| 0.5 (a typical single weak real effect) | 33% | 42% |
| 0.7 | 38% | 38% |
| 1.0 | 45% | 31% |
| 1.2 | 51% | 28% |

- A single effect at a plausible Sharpe of 0.5-0.7 gives only **1.5-1.7x** the luck baseline. That is below the
  idea-screen's "2x" bar.
- **Combining independent edges** raises Sharpe by about sqrt(n) if they are uncorrelated:
  - two at 0.7 gives about 1.0 (45% pass);
  - three at 0.7 gives about 1.2 (51% pass).
- **Candidates 1 and 2 are a natural pair:** gold sessions vs FX after equity moves have different drivers and markets.
- **CVM is too slow to help a 6-month pass** (3 trades/month, about 0.3% pass alone). It is still a long-run
  diversifier.

## Recommendation
1. **Gate #1, gold session drift, first:**
   - it is the only new mechanism, so it uses no contested or closed ID;
   - it is gold, which the owner wants;
   - it passes counting with margin;
   - it trades about 21 times a month (the challenge zone);
   - it has no overlap with OPUS 1 (OPUS 1's gold work is monthly trend).
2. **Gate #2, equity-hedge daily, second:** it is the planned partner for a combined bot.
3. **Honest odds:** low to medium that #1 is real after costs. Time-of-day ideas in FX (F06) have all failed. Gold's
   Asia-vs-New York split is a different, physically driven flow, but unproven here.
