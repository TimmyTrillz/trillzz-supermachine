# CURRENT STATUS (read this first) — 2026-12-15 (latest)

- **BOT 1 (CVM) IS BACK ON** since 15 Dec 04:24:44 UK. 3 positions, no unexpected orders, replay 0 mismatches. Background on the outage: `forward/CVM/DEVIATION_D2_OFFLINE_AND_LATE_REBALANCE.md`.
  - **What happened:** MT5 was closed 30 Nov – 11 Dec, so the 1 Dec rebalance was missed. It ran on 11 Dec (server time) and kept the same 3 positions. The EA was then off until 15 Dec. Algo Trading confirmed on at 04:24:59 UK.
  - **Cause of the 04:21 closure (from True Opus, LANES.md):** another chat's tester guard closed MT5. The owner has since reserved the main MT5 for CVM only.
  - **Pass odds:** `dev/PASS_SPEED_VS_CERTAINTY.md` - at today's size a pass takes years; no setting guarantees one.
  - **Rate refresh: APPROVED 15 Dec** (6 FRED files + Bank of England SONIA page), to be done about 28-30 Dec. Nothing downloaded yet.
  - **Owner decision (15 Dec): keep going.** The 6 months and 6 rebalances count from the January 2027 rebalance (judging about 2027-07-01).
  - **January inputs:** December row INSTALLED 15 Dec with the owner's OK (`c0f4868b`).
- **M84 (True Opus, FOMC-day GBPUSD):** research only; not used in the portfolio layer.

---

# Earlier status — 2026-11-27

- **BOT #2 BUILT (2026-11-27, owner override, NOT validated):** `TRILLZZ_FWD_GOLDTREND`.
  - **Strategy:** gold 12-month trend, monthly, with a 2σ stop. Magic 61002, v6 risk, demo-only, compiled 0 errors / 0 warnings. Plan sealed `c2a96d5a` (`forward/GOLDTREND/FORWARD_PLAN_BOT2.md`).
  - **Where it runs:** its **own** demo account in a separate portable terminal, `C:\TRILLZZ_MT5_BOT2`, with a USD 100k demo. The `.ex5` is already installed there.
  - **Owner steps:** open the terminal, open the demo account, attach to an XAUUSD chart, turn on Algo Trading in that terminal only.
  - **Honest limit:** 1 oz of gold needs about $50k or more at 0.8% risk, so this config can't run on FundedNext $5k–$25k.
- **Bot #2 backtest (`forward/GOLDTREND/BOT2_BACKTEST_RESULT.md`): DO NOT switch it on as a money-maker.**
  - **2005–2024:** +$6,792 on $100k, which is **$340 a year (0.34%)**, with a worst drawdown of 5.9% (the halt is at 6%).
  - **2010–2024:** $113 a year, and it **loses under stress**.
  - The EA stays installed but is **not attached**.
- **Framework BUILT (27 Nov, `forward/FRAME/FRAME_BUILD.md`):** the shared fast-strategy bot (v6 engine + FundedNext-safe guards). Compiles 0/0; the replay selftest passes 500/500.
  - **v6 engine MT5 test: PASSED 1,200/1,200** (27 Nov, 14:23).
  - **Fast forex hunt (`dev/FAST_FX_HUNT_RESULT.md`): no candidate passes.**
    - **Best published:** volume-conditioned reversal (Sharpe 1.82 gross). It needs paid CLS volume and is marginal even then.
    - **Owner decision:** CLS data, a lower target, or a wider scope.
- **Stack plan for 1% a month (`dev/STRATEGY_STACK_PLAN.md`):** the live forex strategies can stack to about **0.15–0.2% a month** on $5k (CVM + dollar carry, if it passes).
  - **1% a month needs:** about 4 fast, unrelated edges. None are left on free data; only paid data (CLS volume, consensus forecasts) offers candidates.
  - **M81 (was 'M68') low-tick-volume reversal: sealed run FAIL** (halted May 2010 at −6%; full-period diagnostic: gross +$3.2k vs costs −$16.0k; `dev/M68/M68_RESULT.md`).
  - **M67 dollar carry: GATE FAIL** (one bet a month; even 49 years is too few; `dev/M67_DOLLAR_CARRY_GATE.md`). CVM is the only proven forex strategy.
- **NEW TARGET (owner, 27 Nov):** 1–2% a year, steadily, over decades.
  - **Backtest (`PORTFOLIO_CVM_GOLD_V6.md`, descriptive):** CVM under v6 + gold at 0.4% on one $100k account makes **2.17% a year over 1976–2024 (+106%)**, with every 10-year window positive. Over 2010–2024 it makes 1.23% a year.
  - **CVM under v6 alone:** 1.85% a year.
  - **Next engineering:** a portfolio EA (CVM v6 + gold) for the separate $100k demo terminal.
- **CVM live check (27 Nov):** 3 positions (BUY USDCHF, SELL EURUSD, BUY AUDUSD, 0.01 each, with stops), 0 errors. The next action is the 1 Dec rebalance.

---

# Earlier status — 2026-11-27

- **NEW, 2026-11-27: ACCOUNT_C v6 is sealed** (`313f5d6c`, owner: "V6 do that").
  - **Changes from v5:** position cap 6 and danger total 2.8%; everything else is the same as v5.
  - **Scope:** **future bots only.** The live CVM demo EA stays on v5, untouched.
  - **Code:** `risk_policy.py` v6 passes 8/8 checks.
- **Strategy test under v6** (`cvm_long/CVM_V6_TEST_RESULT.md`, descriptive):
  - CVM earns $61 a year on $5k over 2010–2024, up from $15 under v5.
  - The challenge passes in 25% of attempts, up from 0%, but the median time to pass is about 12 years.
  - Over 1976–2009 it passes 77% of attempts, with a median of 5 years.
  - **Pass within 2 months: 0%.**
  - **Conclusion:** risk settings can't make CVM fast. The goal needs a new, stronger strategy.
- **Development gate (2026-11-27, `dev/DEV_GATE_RESULT.md`): no candidate qualifies; nothing sealed.**
  - **What a ≤ 6-month pass needs:** 20+ trades a month at about +0.2R net each. A 1R–2R exit is required; the 4R default never makes it.
  - **Why nothing fits:**
    - no open, data-ready mechanism trades that often;
    - and the edge needed (0.23–0.26 RMS) is above the realistic ceiling (0.15).
- **Realistic timeline (`dev/REALISTIC_TIMELINE.md`):**
  - **Best realistic recipe:** about 20 trades a month at a net edge of about 0.08–0.10 SD, with **0.4% risk** and a **1R exit**.
  - **Result:** about 72–83% pass within **24 months**, with a 9–14% fail risk.
  - **Small edges with few trades** fail about as often as they pass.
- **Development 2 (`dev/DEV2_RESULT.md`):** M64 (was 'M61'), gold rising in Asian hours, **FAILED the gate** (published effect 0.10 RMS < 0.084 MDE + costs). Nothing sealed; M = 127 (K = 4.20).
- **Development 3 (`dev/DEV3_M62_RESULT.md`):** M65 (was 'M62'), the US data-release-day premium, **FAILED the gate.** I read the full Krohn & Mueller 2024 paper.
  - **The effect is real but small:** 0.10 SD per event.
  - **Too rare:** about 3.3 events a month gives only about 600 events in 2010–2024, and MDE + cost = 0.24.
  - Nothing downloaded or sealed.
- **Overall:** published FX/gold anomalies keep failing for the same reason: too small or too rare to pass a challenge in months.
  - **True Opus's lane:** its shortlist of 1–3 day mechanisms, and combining several weak independent edges.
  - **OPUS 1:** keeps running CVM.

---

# Earlier status — 2026-11-26

- **Stage:** 2 of 4. **CVM (carry + value + momentum, monthly) PASSED its sealed long-history test on 2026-11-26**, the first pass in any TRILLZZ project.
  - **Results:** +$3,483 over 1976–2009 and +$917 over 2010–2024 at 0.01 lot; beats random direction (p_RC 0.0051).
  - **The edge is small:** about $60–100 a year. The post-2010 CI includes zero.
  - **Not a challenge strategy at 0.01 lot:** under v4 the FundedNext scorecard shows 0% passing over 2010–2024.
  - **What the PASS allows:** only an untouched demo forward test. See `cvm_long/CVM_LONG_RESULT.md`.
- **Risk policy:** **ACCOUNT_C v5** (sealed `439ef8e9`, owner decision 2026-11-26). It is v4, except that realised losses count toward the 120 danger total **only on a funded account**.
  - **All amounts are in the account's currency:** 120 danger total, up to 40 per trade, 3 positions, daily 100, total 300, 5,000 notional.
  - **Brakes:** fast strategies halve risk; slow strategies cut positions.
  - **Code:** `outputs/code/risk_policy.py` (v5 9/9, v4 15/15, v3 20/20, v2 20/20, v1 8/8).
- **Target:** FundedNext Stellar Lite $5,000.
  - Phase 1: +$400. Phase 2: +$200.
  - Limits: 4% daily ($200), 8% total ($400).
  - No time limit.
  - Funded stage: 3% risk rule ($150, which includes realised losses).
- **Best open idea:** CVM (carry + value + momentum, monthly). It still fits ACCOUNT_C v3 at 40 per trade: all 8 pairs, with the stop touched in a median 12.5% of months (it was 6% at 50). Under v4 the brakes cut positions instead of stop width, so the 12.5% holds (`audit_20261126/CVM_FIT_UNDER_V3.json`). Costs are about 2% of a monthly move. It needs a longer history to prove; the free official monthly data route is pending owner approval.
- **S030 is closed (2026-11-26).** In its sealed out-of-time test on 2015–2022 it lost $97 over 217 trades. Only 2 of 8 years were positive, it lost 1.2 pips per trade before costs, and it did no better than random (`s030_oot/`). This agrees with True Opus S013. **No strategy in this workspace survives.**
- **Demo bot risk engine is built (not run):**
  - `mql5/TRILLZZ_RiskV4.mqh` implements ACCOUNT_C v4.
  - `TRILLZZ_RiskV4_Tests.mq5` holds 590 test vectors generated from `risk_policy.py`; they have **not yet been run in MT5**.
  - `TRILLZZ_OPUS100_RiskEA.mq5` is the EA skeleton. It has **no strategy logic**, refuses non-demo accounts, and runs the total/daily stops, target lock and max-hold exits. It has not been attached to a chart or run.
  - Everything compiles with 0 errors and 0 warnings.
- **Audit 2026-11-26:**
  - All tests, data hashes, seals and the ledger (207 rows) pass.
  - Problems found: the risk rule (A), the cost level (B, no verdict changed) and the registry sync (G).
- **Demo bot for CVM: built, NOT attached or run.**
  - **Files:** `mql5_forward/TRILLZZ_FWD_CVM.mq5`, magic 61001. It compiles with 0 errors and 0 warnings.
  - **MT5 tests:** risk v5 600/600, and CVM selection 587/587 months identical to the sealed Python. The replay tool matches 587/587.
- **Forward-test plan sealed** (`forward/CVM/FORWARD_PREREGISTRATION.md`, `31f796ed`): mechanics only, 6 months and 6 rebalances minimum, first rebalance December 2026.
- **Scorecard under v5:** passes both phases in 64% of 1976–2009 attempts, after a median of 106 months. Over 2010–2024, 0% pass within 15 years (the account replay earned +$219).
- **Live inputs (2026-11-26):** the 2025–26 rates and CPI are downloaded and `cvm_inputs.csv` is built and checked. **Problem:** several FRED/OECD series have stopped updating, so live the bot would run a weaker version of the strategy (GBP not tradable; value missing or stale). **The owner chose A (2026-11-27).** D1–D4 downloaded (2026-11-27). StatCan CPI and BoE SONIA passed the overlap check and are used (FA2: UK rate → SONIA). ONS and ABS were then accepted under owner decision FA3 (overlap judged on 2000+). **All 7 currencies are eligible, and AUD, NZD, GBP and CAD have all three signals.** Still missing: JPY and CHF value, and EUR carry (the ECB site keeps failing). NZD CPI is stale.
- **Strategy Tester 2024 check: MECHANICS PASS** (2026-11-27, after amendment FB1, which adds `tester_file`; new EA hash `ab139ef8…`; vectors 600/600 and 587/587). The replay shows 0 mismatches (12 selections, 19 entry decisions, 8 stops), 8 trades, −£75 (not evidence). The tester had no 5-year history, so value was missing; live needs a read-only history check. See `forward/CVM/tester_2024/run_FB1/RESULT_FB1.md`.
- **Owner actions before attaching:**
  1. Approve 2025–26 rates and CPI for the inputs file.
  2. Say yes to demo orders.
  3. Enable Algo Trading yourself.
  4. Ask FundedNext support about the realised-loss window.
- **Go-live prep (2026-11-27):** the read-only history check passed 7/7 pairs (about 5,260 D1 bars), and `forward/CVM/GO_LIVE_CHECKLIST.md` is written. **Owner decision:** the current demo account is shared with other projects' bots, so the bot's account-wide stops would close their trades. A dedicated demo account (and terminal) is recommended.
- **Go-live (2026-11-27):** the owner's yes for demo orders is recorded, on a dedicated new demo account in the same terminal. The EA was **attached 2026-11-27 ~05:00 server** (INIT inputs_loaded=1, funded=0, GBP limits). **It rebalanced at once** (deviation D1): BUY USDCHF, SELL EURUSD, BUY AUDUSD at 0.01 with stops, danger £119.78, replay 0 mismatches. **Owner chose A (keep). FORWARD_STARTED 2026-11-27** (`forward/CVM/FORWARD_START.md`). One chart only: confirmed.
- **Edge #2 live prep (2026-11-27):** the read-only history check is installed for the owner to run. The draft rules show **edge #2 cannot fit a $5k account** (minimum lot sizes), so a $5k start means CVM only. v6: no change.
- **Next:** see `PLAN_TWO_EDGE_BOT.md`. 2 Dec weekly check #1 → owner v6 decision (future bots) → edge #2 live re-spec on MT5 closes (read-only history check run by the owner on a spare chart) → edge #2 demo (Feb–Aug 2027) → judge CVM (~Jun 2027) and edge #2 (~Aug 2027) → owner decides on a challenge.


## Descriptive platform and account-size check (2026-11-27)

**No account size clears a two-edge deployment case.** CVM's sealed verdict and demo schedule stand. Edge #2 remains gate-failed. No new return test ran.

Published mappings are US500 → SPX500, US100/USTEC → NDX100, US30 → US30, DE40 → GER30 (FundedNext label), UK100 → UK100, JPN225 → JP225, and gold → XAUUSD. FundedNext publishes contract size 10 for indices and 100 oz per XAUUSD lot. Stellar Lite lists metals commission of 0.0018% per side in its general table. The public Lite table does not explicitly give an index commission rate. Minimum lot, lot step, signed swap rates and units, exact quote/trade sessions and broker stops are unverified. The published rollover schedule is typically Wednesday for metals and Friday for indices. Published index/commodity leverage is 1:25 in challenge and 1:15 funded. [Symbols and conditions](https://fundednext.com/general-rules/cfds/symbols-and-conditions) · [Contract sizes](https://help.fundednext.com/en/articles/8020350-what-is-the-contract-size-of-the-instruments) · [Tradable assets](https://help.fundednext.com/en/articles/8224087-fundednext-tradable-assets-what-can-i-trade-on-fundednext-cfd-accounts) · [Stellar Lite](https://fundednext.com/cfds/stellar-lite)

The True Opus rule record itemizes the $5k standard model. The $10k, $25k and $50k rows extend those same recorded percentages to the advertised sizes and are conditional on the same standard terms. At the sealed stop, 0.01 lot consumes $40 including modeled entry costs, so nominal lots are rounded down in assumed 0.01 steps. Remaining limits can reduce size or block entry. The position cap stays at three and the slow brakes can reduce it. Annual P&L and peak-to-trough drawdown are proportional descriptions of the existing continuous challenge-mode tape. They do not model reward withdrawals or the funded realised-loss brake. [Archived scenarios](cvm_long/account_size_scenarios.json) · [Archived scorecard](cvm_long/cvm_scorecard.json)

| Initial USD | Nominal CVM lots | v5 per trade / danger | Gross notional cap | CVM USD/year, 1976–2009 / 2010–2024 | Drawdown, same eras | EA eligibility |
|---:|---:|---:|---:|---:|---:|---|
| $5,000 | 0.01 | $40 / $120 | $5,000 | $84.76 / $14.61 | $464.86 / $366.78 | MT4/MT5 + entitlement |
| $10,000 | 0.02 | $80 / $240 | $10,000 | $169.52 / $29.22 | $929.72 / $733.56 | MT4/MT5 + entitlement |
| $25,000 | 0.05 | $200 / $600 | $25,000 | $423.80 / $73.05 | $2,324.30 / $1,833.90 | MT4/MT5 + entitlement |
| $50,000 | 0.10 | $400 / $1,200 | $50,000 | $847.60 / $146.10 | $4,648.60 / $3,667.80 | Manual only |

For every scaled row, the 1976–2009 scorecard had 262/407 passes (64.4%), median 106 months for finishers, 2/407 internal halts (0.5%), zero observed firm failures and 143/407 unresolved. In 2010–2024 it had 0/179 passes, 12/179 internal halts (6.7%), zero observed firm failures and 167/179 unresolved. Drawdown is peak-to-trough, while v5 and the firm maximum-loss floor reference the initial balance. Starts overlap and are end-censored. Daily-close marks can miss intraday breaches, and the scorecard does not implement the published 30-day inactivity rule. [Inactivity](https://help.fundednext.com/en/articles/8019664-is-there-an-inactivity-period-for-my-accounts-in-fundednext-cfd)

A third slot can hold another edge only when CVM and pending orders occupy at most two slots and the slow brake allows it. With two fully sized CVM positions, the remaining danger is at most $40/$80/$200/$400 respectively before floating losses, pending risk and funded-cycle realised losses. Required notional is price × contract × lots converted to USD. Gold's archived illustrative $230 monthly stop at one oz excludes carry and already exceeds the cap at $5k, $10k and $25k. $50k can fit that one-oz example on stop risk with an empty slot, sufficient other headroom and a verified 0.01 minimum, but its EA is prohibited. Each index is conditional on actual lot minimum/step, stop and notional. The earlier research gate also failed on after-cost power. [EA availability](https://help.fundednext.com/en/articles/8020763-is-ea-allowed-in-fundednext) · [Edge #2 gate](premia_gate/EDGE2_GATE_RESULT.md)
