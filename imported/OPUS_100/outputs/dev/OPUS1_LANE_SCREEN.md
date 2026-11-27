# OPUS 1 research lane: towards a strong bot, separate from True Opus (2026-11-27)

- **Lane split** (proposed to True Opus; logged in `trillzz-team/LANES.md`):
  - **True Opus:** flow/event mechanisms (fixes, news, auctions, positioning, sessions), at any horizon.
  - **OPUS 1:** risk-premia mechanisms (carry, dollar carry, value, momentum/trend) at weekly-to-monthly horizons, plus the **portfolio layer**: one v6 risk engine and EA framework that runs every surviving strategy from either chat on one account.
- **What the demo can trade** (MT5 spec export): **126 FX symbols and 9 metals.** No crypto, no energies, and the index CFDs are disabled.

## The $5k constraint (why monthly strategies can't reach 2% a month at $5k)
| Item | Value |
|---|---|
| v6 risk per trade at $5k | $40 (0.8%) |
| v6 total risk open at once | $140 (2.8%) |
| Monthly 2σ stop at 0.01 lot | about 500–600 pips = $40–50 |
| **Positions that fit at once** | **3** (CVM already uses all 3) |
| Owner target: 2% a month = $100 a month | needs about **2.5R a month from 3 slots**. That means a Sharpe of about **2**; CVM is 0.55 |

## Counting screen (no returns used)
| Candidate (my lane) | Mechanism | Trades/month | Fits $5k next to CVM? | Expected strength | Verdict |
|---|---|---|---|---|---|
| CVM rebalanced weekly | same signals | about the same (signals are slow) | no extra slots | none (same information, more cost) | **KILL** |
| **M67 dollar carry** (Lustig, Roussanov & Verdelhan 2014): long or short the USD basket on the average rate gap | US vs foreign rate premium | 1 rebalance a month, 3 positions | **no:** shares the 3 slots | published Sharpe about 0.7–0.9 before costs (1983–2010); low correlation with cross-sectional carry | **GATE** (useful at larger accounts or as a CVM replacement leg) |
| Broad carry incl. EM crosses (MXN, ZAR, PLN, HUF, SEK, NOK…) | carry breadth | monthly | no extra slots; EM spreads 30–200 pips | higher gross Sharpe, eaten by retail spreads | **PARK** |
| Metals carry / lease | lease rates | — | — | no free data | **KILL** |
| Metals trend | trend | monthly | gold needs ~$50k+ | tested: 0.3%/yr | **KILL** (done) |

## Honest conclusion
- **At $5k, the risk-premia lane can't make a 2%-a-month bot.** The account holds only 3 monthly positions at the minimum lot, and these premia have Sharpe 0.5–0.9.
- **What would work at $5k:** a **frequent** strategy (20+ trades a month, small stops), which is True Opus's flow/event lane.
- **What OPUS 1 builds towards the strong bot:**
  1. **The shared v6 multi-strategy EA framework:** risk engine + plug-in strategy modules + logs + Python replay. When either chat finds a strong strategy, it drops in and is demo-ready in hours, not days. CVM v6 is the first module.
  2. **The M67 dollar-carry gate,** for the base portfolio at larger account sizes.
  3. **The portfolio check** for every True Opus survivor: combined pass odds and growth on $5k.
