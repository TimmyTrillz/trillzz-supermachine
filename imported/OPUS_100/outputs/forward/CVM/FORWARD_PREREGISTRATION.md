# CVM demo forward test: pre-registration (sealed before the EA ever runs), 2026-11-26

- **Model:** claude-opus-5-5
- **Workspace:** OPUS_100
- **Owner request (in chat):** "Write and seal the demo forward-test plan: start date, 6 months minimum, no changes during the test, what is logged, and pass/fail rules for MECHANICS … not for profit."

## Entry conditions (`trillzz-forward-test`), stated honestly
1. **Sealed gate and sealed backtest:**
   - The **gate failed**: CVM gate `dd3059f4` FAILED on *power* with 14 years of data.
   - The **sealed backtest passed**: the long-history backtest `99d60a5a` (+RA1) is the one that gate pointed to, and it **PASSED** (1976–2024, C14 + today's swap markup, ACCOUNT_C v4).
   - **This is an owner exception to the "gate PASS" condition.** It is recorded here, and it is not hidden.
2. **Spec frozen:**
   - Strategy: the sealed CVM rule; 7 USD pairs; 0.01 lot; stop = the largest whose loss + cost equals the per-trade cap.
   - Exits: no take-profit; the month-end rebalance is the exit; maximum hold is one month (re-selection carries the position over).
   - Policy: ACCOUNT_C v5 (`439ef8e9`), SLOW strategy, `funded = false`.
3. **Owner "yes" to demo orders: NOT yet given.** The EA is compiled only. Before it is attached, the owner must say in chat: *"yes: demo account only, 0.01 lot, it will open and close trades by itself"*.

## What runs
- **EA:** `mql5_forward/TRILLZZ_FWD_CVM.mq5` (sha256 in `CVM_FWD_BUILD_SHA256.txt`).
- **Includes:** `TRILLZZ_CVM_Signal.mqh` and `TRILLZZ_RiskV5.mqh` (which uses `mql5/TRILLZZ_RiskV4.mqh`).
- **Magic number:** 61001.
- **MT5 tests (2026-11-26):** the risk v5 vectors pass **600/600**, and the CVM selection matches the sealed Python on **587/587** historical months. The Python replay port matches on 587/587.

## Start, duration and freeze
- **Attach:** after the owner's yes and the pre-attach checks below.
- **First live rebalance:** the first weekday of **December 2026**, at or after 02:00 server time, using November 2026 month-end closes. If the attach happens later, the first rebalance is the first one after attaching, and the test starts then.
- **Minimum duration: 6 calendar months AND 6 live rebalances.** Judged on or after the 7th rebalance date (≈ 2027-06-01).
- **Expected activity:** about 10.6 trades a year in the backtest, so about **5 new positions in 6 months**.
  - That is far too few to judge profit. **This test checks mechanics only.** The profit evidence is the sealed 49-year test.
- **Frozen during the test:** no change to the EA, its inputs (except appending each new month's row), the policy or any setting. A changed strategy is a new strategy and goes back to stage 1.

## Inputs the owner maintains
- **The file:** `MQL5\Files\TRILLZZ_OPUS\forward\CVM\cvm_inputs.csv` = `outputs/forward/CVM/cvm_inputs_history_to_2024.csv` plus one row per month from 2024-12 onwards.
- **Each row holds:** the 3-month interbank rates and the CPI value available at that month-end, lagged by the sealed rule: monthly CPI = value for month t−2; quarterly AU/NZ = latest quarter ending ≥ 4 months before t.
- **Missing inputs:** if a month's row is missing on the rebalance day, the EA waits. On day 10 it closes its CVM positions and stays flat for that month (logged).
- **This means opening 2025–2026 rates and CPI data.** These are macro inputs for live signals, not prices used to evaluate anything. It is the owner's decision, needs separate approval, and the source and file list are confirmed before any download.

## Logged (`MQL5\Files\TRILLZZ_OPUS\forward\CVM\`; never the account number)
| File | Content |
|---|---|
| `decisions.csv` | each month: every price, rate and CPI input, score and selection |
| `entry_checks.csv` | full v5 account state, stop, cost, pip value, decision and lots |
| `fills.csv` | open, close and refusal: requested vs filled price, bid/ask, SL |
| `deals.csv` | each deal: price, profit, swap, commission, reason (including stop-outs) |
| `events.csv` | init, close-all, inputs missing, order failures |

Plus the risk-engine state log `TRILLZZ_OPUS\riskv4_log_*.csv`.

## Pass rules: ALL required at the judging date
1. **Zero risk breaches:**
   - no FundedNext line crossed (−4% day, −8% total);
   - no v5 rule violated: every entry was allowed by `check_entry_v5` on its logged state;
   - no position without a stop;
   - no lot size other than 0.01.
2. **Replay match** (`outputs/code/cvm_live_replay.py`):
   - selection mismatches = 0;
   - entry-decision mismatches = 0;
   - stop-loss mismatches = 0 (SL within 0.1 pip of requested price ∓ stop_pips).
3. **Costs within the model:**
   - average live spread at fill + slippage per pair ≤ the model's round-trip spread + 0.6 pip;
   - live swap per lot-night no worse than the 2026-11-26 demo export by more than 50% on average.
   - Commission: the demo shows none, so C14 is applied in the evaluation.
4. **"Not broken" check:** net result (C14 added) ≥ the backtest's 5th-percentile path for the same length.

   | Months | Floor (USD) |
   |---|---|
   | 6 | −$101.95 |
   | 9 | −$135.85 |
   | 12 | −$159.99 |

   The floor comes from the unconstrained 2010–2024 monthly series and is converted to the account currency at the EURUSD-derived rate the EA logs at its first rebalance. **This is not proof of profit.**

## Fail rules
Any breach, any unexplained live/replay mismatch, or costs above the limits in rule 3: **stop the test and record FORWARD_FAIL.** No restart with tweaks.

## Known differences from the backtest (disclosed in advance)
- **Entry timing:** live entries happen 1–3 trading days after month-end; the backtest entered at the month-end close. The 1-day-delay diagnostic stayed positive.
- **Stops:** live stops are real SL orders filled intraday; the backtest checked daily closes.
- **Prices:** live uses MT5 broker D1 closes; the backtest used Federal Reserve noon rates.
- **Account currency:** the demo is in GBP, so the per-trade cap is £40, which makes stops about 25% wider in pips than the USD backtest at 0.01 lot.
- **Position count:** under v5, the bot runs about 2 positions on average. In the 2010–2024 account replay it earned about $15–20 a year, against $61 a year unconstrained.

## Pre-attach checklist (none done yet)
1. Owner yes for demo orders.
2. Owner approves and installs `cvm_inputs.csv`, including the 2025–2026 rows.
3. Strategy Tester visual run on **2024 data only** with the history inputs; logs compared with `cvm_live_replay.py`.
4. The owner attaches the EA to one chart and enables Algo Trading. Claude never toggles Algo Trading.

## Judging
- **On the date:** apply these rules exactly, append `FORWARD_PASS` or `FORWARD_FAIL` to the ledger, and close out.
- **A PASS means only:** the owner may now *discuss* whether a challenge purchase makes sense. It is not a recommendation to buy. At 0.01 lot under v5, the sealed results imply the challenge would take many years.
