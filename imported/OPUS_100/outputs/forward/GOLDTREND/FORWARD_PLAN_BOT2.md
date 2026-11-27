# Bot #2: GOLDTREND demo forward test (OWNER OVERRIDE, NOT validated) (2026-11-27)

- **Model:** claude-opus-5-5. **Workspace:** OPUS_100 (lane: OPUS 1, edge #2).
- **Owner instruction (chat, 2026-11-27):** "I need 2 deployable bots today", "take directive… make sure that we have a profitable bot", "different to the bot skills organization".
- **Status:** **not validated.** Edge #2's gate failed earlier; it has only an owner-override locked replay (`edge2/EDGE2_REPLAY_RESULT.md`):
  - **Gold leg:** +$2,617 over 1972–2009 and +$102 over 2010–2024, at $66.67 risk.
  - **Random-twin test:** p_RC 0.0063 for the 3-market version.
  - **Correlation with CVM:** 0.10.
- **What this is:** a demo forward test of mechanics and live behaviour. **It is NOT evidence of profit.**

## Rules (frozen)
- **EA:** `mql5_forward/TRILLZZ_FWD_GOLDTREND.mq5`, magic 61002, demo-only, compiled 0 errors / 0 warnings. Its hash is in `GOLDTREND_SEAL_SHA256.txt`'s sibling file `EA_HASH.txt`.
- **Symbol:** XAUUSD only. The index legs are dropped because all index CFDs are trade-disabled on the MetaQuotes demo.
- **Signal:** sign of ln(C[m−1] / C[m−13]) on completed MT5 monthly (MN1) closes. **Disclosed difference:** the replay used World Bank monthly averages.
- **Stop:** 2σ of the last 36 monthly log returns (at least 24), sent with the order. **No take-profit:** the trade exits at the monthly flip or at the stop.
- **Rebalance:**
  - **First attach:** rebalances at once, by design, because the owner wants a live position today.
  - **After that:** at the first weekday at or after 02:00 server time in each new month. Same direction → keep the position; flip → close and reverse.
- **Risk (ACCOUNT_C v6, shares of the initial balance):** per trade 0.8%, danger 2.8%, daily 2% (close and pause for the day), total 6% (close and halt), notional ≤ 100% of the balance, entries blocked 00:00–02:00. Lots = floor(0.8% / (stop + cost)). **Skip the month if the minimum lot doesn't fit.**
- **Account:** **its own demo account in a separate terminal** (`C:\TRILLZZ_MT5_BOT2`, portable). The reason: the CVM EA's account-wide stops count all positions on its account, so sharing an account would break the sealed CVM test.
- **Demo size:** **USD 100,000.**
  - **Why:** gold's minimum lot is 1 oz (~$4,400). A 2σ monthly stop is about $350–450 per oz, so 1 oz only fits within 0.8% at a balance of about $50k or more.
  - **Disclosed:** this means **bot #2 can't run at proper risk on a FundedNext $5k–$25k account.** It is a strategy test only. Using it on FundedNext would need a larger account (FundedNext EAs are allowed only below $50k) or a different, separately tested configuration.

## Pass / fail (after at least 6 months and 6 rebalances, untouched)
- **Pass needs all of:**
  - zero risk-rule breaches;
  - every logged decision (signal, σ, lots, stop) recomputed from the EA's own logged closes with 0 mismatches;
  - live spread / slippage no worse than the model ($0.10 per side).
- **Fail:** any breach or unexplained mismatch stops the test. **No restarts with tweaks.**
- **Report:** profit is reported, but it is **not** proof of an edge. Six monthly trades are far too few.

## Not changed
- **CVM:** the live EA, its account, its terminal and ACCOUNT_C v5 are untouched.
- **Thresholds:** they are not changed after results are seen.
