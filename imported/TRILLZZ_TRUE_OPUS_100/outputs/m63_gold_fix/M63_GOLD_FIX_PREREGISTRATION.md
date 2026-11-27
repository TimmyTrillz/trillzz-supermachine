# M63: gold reversal after the London PM gold fix. One trade a day, closed same day (gate + replay rules)

Date: 2026-11-27. Model: claude-opus-5-5. Sealed in `M63_GOLD_FIX_SEAL_SHA256.txt` before any number from these
rules is computed.

**Owner request, verbatim:** "Use trillzz-gate on a NEW mechanism: gold (XAUUSD) intraday flow around the LBMA London
gold fixes (10:30 and 15:00 London), one trade per day, held within the session and closed before the daily rollover
(no swap) ... seal the exact rules ... run the power check with NO returns. Show me the gate result and ask before any
backtest."

## Registry position
- No gold or metals mechanism exists in the shared registry. This one is **M63**, test **#36**.
- **Family disclosure:** it is in the same family as **M04**, the post-London-fix USD reversal in FX, which is closed
  (TOP-S003, ARN-D2-06, SON-S003). Benchmark-fix pressure followed by a reversal is the same economic idea, applied to
  a different market with different participants.
  - If gold behaves like FX, this test should fail. It is not a parameter variant of M04.

## Mechanism (plain English)
- Every London business day the **LBMA Gold Price** is set in auctions at **10:30 and 15:00 London**. Bullion banks,
  refiners, jewellers, central banks and gold ETFs route large orders to these auctions.
- Dealers who take the other side of that flow during the day push the price in its direction. After the 15:00
  (PM) auction the pressure ends and dealers unwind, so **part of the London-morning-to-PM-fix move should reverse**
  during the rest of the New York session.
- **References, not read this session:**
  - Caminschi and Heaney (2014), "Fixing a leaky fixing: short-term market reactions to the London PM gold price
    fixing", J. Futures Markets;
  - Abrantes-Metz and Metz (2014), work on behaviour around the gold fix.
- The auction moved to an electronic platform (ICE) in March 2015. Our data starts in 2015, so every day in the sample
  is under the current process.
- **Literature effect assumed:** no reliable effect size is known after 2015. The project ceiling (per-trade Sharpe
  0.15) is the only bar.

## Data and clock
- **Data:** XAUUSD MetaQuotes-Demo M15 bid bars, 2015-01-01 to 2024-12-31 (hashes in `hist_multi5_SHA256SUMS.txt`).
- **Clock:** server time = UTC+2 in winter and UTC+3 in summer, on EU DST dates, verified from 2015. London = UTC+0 /
  UTC+1 on the same EU dates. So **server = London + 2 hours on every date**.

## Rules (frozen)
**Days:** Monday-Friday server dates that have all four bars below. Days missing any of them are skipped (holidays).

| Step | Server time | London time | What happens |
|---|---|---|---|
| Run-up start | open of the 10:00 bar | 08:00 | measure from here |
| Run-up end | close of the 17:00 bar | 15:15, just after the PM auction starts | measure to here |
| **Entry** | open of the **17:15** bar | 15:15 | enter |
| **Exit** | open of the **22:45** bar | 20:45 | exit, before the 00:00 server rollover; **no swap is ever paid** |

**Signal and direction:**
- Run-up = ln(close 17:00 / open 10:00).
- Trade **against** it: SELL if the run-up > 0, BUY if < 0. No trade if it is exactly 0.
- Every eligible day trades, with no filter. That gives the most trades and the fewest choices.

**Stop:**
- Stop = **3 x the RMS of the entry-to-exit window**, measured over the **previous 60 eligible days**. Only days that
  have already ended are used. At least 60 are needed, so the first ~60 days of 2015 are warm-up.
- Target = 4R. The time exit closes most trades.

**Size and risk (FN25_RESEARCH, $25,000):**
- Lots = the largest on the 0.01 grid with stop x 100 oz/lot x lots + cost <= **$187.50**, and at least the minimum
  0.01 lot (1 oz). If even 0.01 lot doesn't fit, the day is skipped.
- One position at a time.
- Internal 3% daily stop and 7% overall stop (permanent). Equity is marked every M15 bar at the worst extreme. In a
  bar that touches both, the stop is taken first.

**Costs per round trip, per ounce:**
| Item | Assumption |
|---|---|
| Spread | **$0.35** |
| Slippage | $0.10 per side |
| Commission | $0.14 per 0.01 lot ($7 per lot per side, unverified for metals) |
| **Total** | **$0.69/oz** |
| Swap | none (closed before rollover) |

**Stress test, reported only:** spread $0.60, total $0.94/oz.

## Gate (unconditional only: no run-up x future return, no window mean)
- **N** = eligible days after warm-up.
- **RMS** = RMS of the entry-to-exit window move in $/oz.
- **Cost/RMS** = $0.69 / RMS (stress $0.94 / RMS reported).
- Single instrument, one trade a day: N_eff = N. Day-to-day dependence is ignored, because returns are close to
  serially uncorrelated.
- **K** = z(1 - 0.05/36) + 0.8416. **S_req** = K / sqrt(N) + cost / RMS.
- **PASS, all of:**
  - **P1:** S_req <= 0.15.
  - **P2:** N >= 300.
  - **P3:** 0.01 lot fits $187.50 at the median stop.
- **Decision:** PASS allows the replay below **only after the owner says so in chat**. FAIL closes M63 on this data.

## Replay win criteria (frozen now; all must hold)
- **W1:** the 7% overall stop is never hit.
- **W2:** net profit after costs > $0 (2015-2024).
- **W3:** beats **at least 95% of 1,000 random-direction twins**: same days, same entries, exits, stops and sizes,
  random BUY/SELL, seed 20261127.
- **W4:** **2020-2024 net positive**, so it still works recently.
- **W5:** at least 7 of the 10 years are net positive.
- **W6:** average net profit >= **4% a year** ($1,000/yr on $25k). This is the same goalpost as S-MT2 and S-MT3.

**Also reported:** the stress-cost result, trades, win rate, by year, by weekday, every trade, and the random-twin
histogram.

## Meaning
- A WIN is a **candidate only**. The next step would be a demo forward test or the one-time 2025+ exam, chosen
  beforehand.
- Nothing here is changed after any number is seen.
