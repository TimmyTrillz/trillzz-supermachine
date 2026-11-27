# Next research priorities (batch 7; replaces the v8 version, archived in outputs/archive_pre_batch7/)

Date: 2026-11-20. Model: claude-opus-5-5.

## The structural finding behind this ranking
`python -I src/b7_horizon_power.py` → `outputs/b7/horizon_power.json` (unconditional magnitudes only):

| Holding horizon | Data available | RMS move (EURUSD) | Round-trip cost ÷ move sd | Smallest detectable net edge ÷ sd | **Gross per-trade Sharpe needed** |
|---|---|---|---|---|---|
| 1 hour | 2023-24 candles, about 12,400 hours | 9.5 pips | **0.23** (AUD/NZD 0.36-0.39) | 0.03 | **0.26-0.42** |
| 1 day | 2023-24 candles, 520 days | 46 pips | 0.05-0.08 | 0.15 | 0.20-0.23 |
| **1 week** | Fed H.10 1999-2022, 1,238 weeks | 156 pips | **0.01-0.03** | 0.10 | **0.11-0.12** |
| 1 month | Fed H.10, 284 months | 331 pips | ≈ 0.01 | 0.20 | 0.21 |

**Reading:** at 0.01 lot the fixed costs ($0.14 commission plus spread plus slippage, 2.2-3 pips) eat a large share of
short-horizon moves.
- **Hourly and intraday ideas** need implausibly large per-trade edges. This is why S002, S003, S005, S006, S009,
  S010, S012, S013, H1 and S004 all failed or are blocked.
- **The weekly horizon** with long official history is the only place where costs are negligible **and** the sample is
  large enough.
- **Caveat:** multi-day holds pay **swaps**, which remain **UNKNOWN** for the owner's account. At about 0.5 pip a night
  that is about 3.5 pips a week, still only about 2% of a weekly move.

## Ranked shortlist (none registered)
| Rank | Mechanism | Different from earlier tests? | Data completeness (free, ≤ 2024) | Power | Plausible after-cost value |
|---|---|---|---|---|---|
| **0 (prerequisite, owner)** | Read the actual Stellar Lite symbol specification: commission lot basis, swap long/short per pair, minimum lot and step | - | Owner's platform | - | Decides whether *any* multi-day idea is viable. The single largest cost unknown ($0.07 vs $0.14; swaps) |
| **1** | **Currency value (real-exchange-rate reversion)**: currencies far above purchasing-power parity tend to depreciate over months to years (literature, e.g. Menkhoff, Sarno, Schmeling and Schrimpf 2017 "Currency Value", RFS; **not yet read**) | Yes: no PPP or valuation signal has been tested (S001 and S008 used price momentum; S019 interest carry) | H.10 FX 1999-2022 (public domain) plus project candles 2023-24. US CPI (BLS, public domain); euro-area HICP (Eurostat), UK CPI (ONS, OGL), AU and NZ CPI (ABS and Stats NZ, **quarterly**; licences to verify) | **Weak:** about 300 months; to reach expected t = 3.34 a per-year Sharpe of about 0.65 is needed, above typical published values (about 0.3-0.5, unverified). **Likely to fail a power gate** with only 4 currencies | **Highest plausible after-cost value of the candidates:** costs about 1% of monthly moves. But the signal is slow and noisy, and swap-dependent |
| **2** | **Volatility-managed exposure (risk overlay)**: trade only (or smaller) when recent realised volatility is low, because volatility clusters while expected returns do not scale with it (Moreira and Muir 2017, JF; **not yet read**) | Yes: a sizing and risk rule, not a signal. Must not be used to rescue S019 or any rejected strategy | Complete (project candles, H.10 daily, cached HistData) | **Strong for its real target:** volatility persistence is highly detectable with thousands of days. Weak as a return claim | Indirect: fewer breaches of the $50 daily and $150 overall limits. At the 0.01-lot minimum it can only switch a position on or off, not scale it |
| 3 | Weekly short-term reversal after extreme weekly moves (liquidity-provision mechanism) | Partly: S006 and S017 tested intraday/daily liquidity reversals (rejected); weekly is new but related, so **exploratory** | Complete (H.10 weekly 1999-2022) | Adequate sample (1,238 weeks), but the likely effect is small and the evidence base is thin | Low to uncertain |
| - | Excluded: re-testing S001/S008 momentum on long history, S004 variants, H1 variants | They would be modifications of rejected or blocked hypotheses (exploratory at best) | - | - | - |

## Honest bottom line
- **No candidate has both complete data and adequate power for a confirmatory profit claim.**
- **Highest plausible after-cost value: currency value (rank 1).** It is the most promising, but probably
  underpowered with four currencies.
- **Best use of effort, in order:**
  1. the owner reads the platform specification;
  2. a power-first, preregistered feasibility gate for currency value, built only from official public-domain data,
     stopping if the gate fails;
  3. the volatility overlay as reusable risk infrastructure.
- **After this many failed or blocked hypotheses (no edge after costs in 20+ tests),** the owner should also consider a
  stopping decision. A verified, cost-surviving edge may not be achievable at 0.01-lot scale with $0.14 round-trip
  commission and a two-year development window.
