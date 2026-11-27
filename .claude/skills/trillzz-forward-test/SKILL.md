---
name: trillzz-forward-test
description: Plan, build and judge a TRILLZZ demo forward test - turning ONE frozen strategy that already passed a sealed trillzz-gate and sealed backtest into an MQL5 Expert Advisor that trades the owner's MT5 DEMO at 0.01 lot under a named risk policy (OWNER_2026_11_27 from risk/RISK_POLICY.md; P0/SLEEVE_C are historical), logs every decision, and is judged against preregistered pass/fail rules after a fixed period. Use when a strategy has passed its backtest, or the owner asks to "run it on demo", "forward test", "paper trade" or "build the EA".
---

# TRILLZZ demo forward test (roadmap stage 3)

## Entry conditions (refuse if any is missing)
1. The strategy passed a **sealed `trillzz-gate`** and a **sealed one-shot backtest** (2010-2024, C14 costs, named
   risk policy). Cite both seal SHAs.
2. The strategy spec is frozen: entry, stop, target (>= 3R under SLEEVE_C, default 4R), max hold, symbols, policy.
3. The owner says yes in chat to **this EA placing demo orders**. Earlier scripts were read-only; this one is not.
   Ask once and state plainly: "demo account only, 0.01 lot, it will open and close trades by itself".

## 1. Preregister the forward test (before the EA runs)
Write `outputs/forward/<SID>/FORWARD_PREREGISTRATION.md` and seal it with
`python -I ~/.claude/skills/trillzz-gate/scripts/seal.py <file>`. It must fix:
- **Duration:** at least **6 calendar months** AND at least the number of trades the backtest predicts for 6 months.
  For slow strategies with few trades, say honestly that 6 months only checks the mechanics, not the edge.
- **Pass rules (all required):**
  - zero risk-policy breaches;
  - every live trade matches the Python replay of the same bars: same direction, same entry bar, stop and target
    within 0.1 pip;
  - live all-in cost per trade (spread + slippage + swap; commission at C14 if the demo shows none) <= the cost the
    backtest assumed;
  - net result >= the backtest's 5th-percentile path for the same number of trades. This is a "not broken" check,
    not proof of profit.
- **Fail rules:** any breach, any unexplained live/replay mismatch, or costs above the model mean **stop** the test
  and record a FAIL. No restarting with tweaks: a changed strategy is a new strategy and goes back to stage 1.

## 2. Build the EA
- Put it in `mql5_forward/TRILLZZ_FWD_<SID>.mq5`, kept separate from `mql5/`. `tests/test_mql5_readonly.py` must
  keep `mql5/` read-only; never weaken that test.
- Required features:
  - **demo check:** refuse unless `ACCOUNT_TRADE_MODE_DEMO`;
  - **magic number** = strategy ID;
  - 0.01 lot fixed;
  - every order passes the MQL5 risk controller for the named policy;
  - before SLEEVE_C is used live, add a SLEEVE_C twin of `src/fxlab/risk_policies.py` to
    `TRILLZZ_RiskController.mqh` and regenerate the shared test vectors with `src/make_mql5_test_vectors.py`;
  - stop and target are sent with the order (never "virtual");
  - decisions only on completed bars, so nothing repaints.
- **Logs** go to `MQL5\Files\TRILLZZ_OPUS\forward\<SID>\`: one CSV row per bar decision (signal or no signal,
  reason) and one per fill, modify and close (requested vs filled price, spread at fill, swap, commission).
  Never log the account number.
- Compile with 0 errors and 0 warnings (see `trillzz-mt5`). Run the Strategy Tester visual check on 2024 data
  only, then attach to a demo chart. The **owner** enables Algo Trading in the terminal: never toggle it yourself.

## 3. Monitor (weekly, read-only)
Copy the logs into `outputs/forward/<SID>/logs/`, then run the replay comparison and the cost comparison. Report in
plain English with `trillzz-status`: trades so far, any mismatch, cost vs model, and days left. Never adjust the EA
mid-test.

## 4. Judge
At the preregistered end date, apply the sealed rules exactly. Append a ledger row (`FORWARD_PASS` /
`FORWARD_FAIL`) and run `trillzz-closeout`.

A PASS means **only** "stage 4: the owner may now discuss whether a challenge purchase makes sense". Never
recommend buying; state the evidence and its limits, including that 6 months of slow trades is a small sample.
