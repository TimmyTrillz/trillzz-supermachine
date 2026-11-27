# M80: risk currencies reverse the day after a US stock-market move. One run on untouched 2018-2024

Date 2026-11-27 · model claude-opus-5-5 · sealed in `M80_SEAL_SHA256.txt` before any 2018-2024 number is computed.

**Owner, in chat (verbatim):** "Test the hunt's lead as a NEW sealed hypothesis (M80, claim it in LANES.md): the day
after a US500 move, risk currencies REVERSE (AUDUSD, NZDUSD, USDJPY, USDCHF positioned against the equity move,
01:00-22:45 next day, FundedNext costs). Disclose honestly that the idea came from H1's 2010-2017 result (M79 z -3.24)
... run it ONCE on untouched 2018-2024 only with random twins (p<=0.05), 4 of 7 years positive, and $5k Stellar Lite
pass odds at 1% risk >= 2x luck. No changes after sealing."

## Honest origin (data-snooping disclosure)
- **Where the idea came from:**
  - Hunt H1 (sealed e2ccb86e) tested M79 "risk currencies FOLLOW the prior US500 day" on 2012-09 to 2017.
  - It came out strongly negative: twin z -3.24, gross -$1,236 over 1,361 trades.
  - This hypothesis is its mirror image, chosen **because** of that result.
- **What is clean:**
  - The 2010-2017 data cannot count as evidence for it.
  - **Only 2018-2024 counts.** No H1 strategy ever touched those years.
- **Already known from H1's numbers:**
  - In 2012-2017 the reversed rule would have made gross +$1,236 but costs about $1,170, so it would have netted
    **only about +$66** at FundedNext costs.
  - The edge, if real, is thin relative to 4 legs of cost.

## Economic reason (stated before testing)
- **Who is forced to trade:** when US stocks move, many FX positions are cut or added mechanically later in the US
  session and overnight, not on news about currency values:
  - volatility-targeting and risk-parity funds;
  - carry and macro books with risk limits;
  - stop-outs.
- That pushes AUD and NZD (risk-on) and JPY and CHF (safe havens) further than their fundamentals justify.
- The next day, liquidity providers and value-sensitive traders take the other side, and the excess partly reverses.
  That is the classic compensation for liquidity provision.
- **Related:**
  - M23 risk-off shock: OPEN, inconclusive;
  - M25/M26 FX reversals after own-currency stress or big days: CLOSED;
  - this test is cross-asset (the trigger is the equity move, not the currency's own move).

## Rules (frozen)
- **Signal:** `r` = US500 close(d) / close(previous available day) - 1, on MT5 server dates. If r = 0, no trade.
- **Trade on the next trading day of the traded pairs:**
  - **all four legs entered at 01:00 and exited at 22:45 server time** on that day;
  - each leg at 0.01 lot, so no swap is ever paid.
- **Direction, against the equity move:**
  - r > 0: **SELL** AUDUSD, **SELL** NZDUSD, **SELL** USDJPY, **SELL** USDCHF;
  - r < 0: **BUY** all four.
- **Costs (FundedNext view, trillzz-costs):** per leg, (0.35 + 0.40 pips) x pip value + $0.14 commission. C14 is
  reported for information only.
- **Data:** MT5 M15 bid bars; same loader as H1 (`src/hunt_h1.py`); any 2025+ row makes it refuse.
- **Sample: 2018-01-01 to 2024-12-31 only.** One run. Nothing before 2018 is computed in this test.

## Win rules (ALL must hold)
- **V1:** net after FundedNext costs > $0.
- **V2:** random-direction twins:
  - analytic z = sum(gross) / sqrt(sum(gross^2)) >= 1.645 (one-sided p <= 0.05);
  - 1,000-flip Monte Carlo check, seed 20261127, p <= 0.05.
- **V3:** at least 4 of 7 calendar years net positive.
- **V4:** $5k Stellar Lite 2-step pass odds within 6 months at **1% risk** must be >= 2x the luck baseline at the
  same trades/month.
  - Uses trillzz-challenge-math: +8%, then +4%; 4% daily; 8% max static; 20,000 simulations.
  - Uses the 2018-2024 annual Sharpe of per-trade net.

**A WIN means:** a candidate only. It is never called validated before a demo forward test (or the owner-chosen
2025+ exam). If any rule fails, M80 is closed. No changes after sealing.
