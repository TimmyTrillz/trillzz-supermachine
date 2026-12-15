# M82: one-trade AUDJPY version of M80, two-step plan (sealed before any number)

Date 2026-12-15 · model claude-opus-5-5 · sealed in `M82_SEAL_SHA256.txt` before step 1 is computed.

**Owner, in chat (verbatim):** "I approve opening 2025+ data ONCE, only if the gate below is met ... Build the
one-trade version of M80: AUDJPY cross (synthetic from AUDUSD x USDJPY, costed as ONE FundedNext trade), direction
against the prior US500 day, 01:00-22:45 next day. Step 1 (information only, seen data): run it on 2018-2024. Step 2:
ONLY if 2018-2024 net is clearly positive (net > 0, twin p <= 0.05, 4+ of 7 years positive), seal the exact rules,
then run them ONCE on all 2025+ data available as the final exam (net > 0, twin p <= 0.10, pass odds >= 2x luck). If
step 1 fails, stop and do not open 2025."

## Disclosure
- **Origin:** derived from M80 (sealed ed9539d8). M80's AUDUSD and USDJPY legs were already seen on 2018-2024. Step 1
  is therefore **information on seen data**, not evidence. Only step 2 (2025+) would be clean.
- **Expectation stated in advance:** roughly break-even. M80's gross was about $0.12 per leg per trade, against about
  $0.20 for one AUDJPY trade.

## Rules (frozen)
- **Signal:** `r` = US500 close(d) / close(previous day) - 1 (MT5 server days). If r = 0, no trade.
- **Trade on the next trading day:** AUDJPY at 01:00 server, exit at 22:45 server, same day, so no swap.
  - Direction is **against r**: r > 0 means SELL AUDJPY; r < 0 means BUY.
- **Price:** synthetic AUDJPY = AUDUSD open x USDJPY open at the same M15 bar time. Both bars must exist.
- **P&L (USD) at 0.01 lot:** 1000 x dir x (exit - entry) / USDJPY(exit).
- **Cost, one FundedNext trade:**
  - (AUDJPY spread **0.8 pip** + 0.4 pip slippage) x pip value + $0.14 commission;
  - pip value = 10 JPY / USDJPY(exit) in USD;
  - the cross raw spread is not in trillzz-costs, so 0.8 is a cautious assumption above the majors' 0.35;
  - **information only:** spread 0.35.
- **Data:** the same MT5 loader as H1/M80.

## Step 1 gate: 2018-2024, information only. ALL must hold to go to step 2
- net > 0;
- twin z >= 1.645, and 1,000-flip Monte Carlo p <= 0.05 (seed 20261127);
- at least 4 of 7 years net positive.

**If any fails:** STOP. 2025+ data is **not** opened. M82 is closed.

## Step 2 (only if step 1 passes): the final exam, run once on all available 2025+ data
- The exact rules above, re-sealed with the step 1 outcome recorded.
- Requires a 2025+ export of US500, AUDUSD and USDJPY, which does not exist on disk. It needs an MT5 export, to be
  arranged then.

**Pass, all of:**
- net > 0;
- twin p <= 0.10;
- $5k Stellar Lite pass odds (6 months, 1% risk) >= 2x luck.

Nothing is changed after any number is seen.
