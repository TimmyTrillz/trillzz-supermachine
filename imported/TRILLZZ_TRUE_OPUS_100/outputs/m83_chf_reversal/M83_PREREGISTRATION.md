# M83: the Swiss franc reverses the day after a US stock-market move (USDCHF only)

Date 2026-12-15 · model claude-opus-5-5 · sealed in `M83_PREREGISTRATION_SEAL_SHA256.txt` before any 2012-2017 USDCHF
number is computed.

**Owner, in chat (2026-12-15):** "back to the way we were working now but with the added effect your're also gonna be
your own auditor ... EVERYTHIGN YOU NEED TO DO TO MAKE THAT HAPPEN ... MUST BE DONE".

## Honest origin
- **Where the idea came from:**
  - The self-audit of M80 (sealed ed9539d8, 2018-2024) found the USDCHF leg carried most of the reversal: gross
    +$651 vs cost $394.
  - **That period is used up for this idea.**
- **2012-09 to 2017 has partial contamination:**
  - H1's M79 (sealed e2ccb86e) saw the *four-leg* aggregate there (strongly negative for "follow", z -3.24);
  - **the USDCHF leg was never computed on its own for 2012-2017.**
  - So this test is a confirmation on a period where the four-leg aggregate already leaned the same way. Weaker than
    fully unseen data; disclosed.
- **Only 2025+ would be fully clean.** That needs a new owner yes, because the earlier yes was only for M82's gate.

## Economic reason
- The franc is a safe haven. On a strong US equity day, funds de-risking or re-risking mechanically buy or sell CHF
  late in the US session.
- The next day, liquidity providers and value traders reverse part of the move.
- **SNB disclosure:** the EURCHF 1.20 floor (2011-09 to 2015-01-15) muted CHF moves for part of this sample, which
  makes a pass harder.

## Rules (frozen; identical to M80's USDCHF leg)
- **Signal:** `r` = US500 close(d) / close(previous day) - 1 (MT5 server days); r = 0 means no trade.
- **Trade:** next trading day, USDCHF 0.01 lot, 01:00 to 22:45 server, same day, so no swap.
  - Direction: r > 0 means **SELL** USDCHF (franc up); r < 0 means **BUY**.
- **Cost:** FundedNext view, (0.35 + 0.40 pips) x pip value + $0.14. C14 is reported for information.
- **Sample:** 2012-09-01 to 2017-12-31 (US500 history starts 2012-08). Nothing from 2018 or later is used.

## Win rules (ALL must hold)
- **W1:** net > 0.
- **W2:** twin z >= 1.645, and 1,000-flip Monte Carlo p <= 0.05 (seed 20261127).
- **W3:** at least 4 of the 6 calendar years 2012-2017 net positive.
- **W4:** $5k Stellar Lite pass odds within 6 months at 1% risk >= 2x the luck baseline at the same trades/month.

**What a WIN means:**
- Candidate only. Its 2018-2024 behaviour is already known (net about +$258 on the leg), so the next real proof is
  the 2025+ exam, which needs a new owner yes, or a demo forward test.
- **What a FAIL means:** M83 is closed. Nothing is changed after any number is seen.
