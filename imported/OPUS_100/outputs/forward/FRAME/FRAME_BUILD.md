# Shared fast-strategy bot framework: BUILT, not attached (2026-11-27)

- **Owner instruction:** "build towards the 2% a month", **forex only**, safe, separate from True Opus.
- **Status:** infrastructure only. **There is no strategy inside yet.** A strategy is plugged in only after it passes its gate and its backtest, and after the owner's yes.

| Piece | File | Check |
|---|---|---|
| v6 risk engine in MQL5: one danger total for all strategies, cap 6 | `mql5_forward/TRILLZZ_RiskV6.mqh` | compiles; **1,200 test cases from `risk_policy.check_entry_v6`** in `TRILLZZ_V6_Tests.mq5` **PASSED 1,200/1,200 in MT5** (owner ran it on a GBPUSD spare chart, 2026-11-27 14:23) |
| Fast-strategy framework EA, magic 61010–61109 | `mql5_forward/TRILLZZ_FWD_FRAME.mq5` | **0 errors, 0 warnings**; installed only in `C:\TRILLZZ_MT5_BOT2\MQL5\Experts\TRILLZZ_OPUS\` |
| Python replay harness | `outputs/code/frame_replay.py` | selftest **500/500** |

## What the framework does
- **Demo only.** It runs on its own account and refuses real accounts.
- **Risk:** ACCOUNT_C v6 at $5k:
  - $40 per trade, $140 total open risk, at most 6 positions;
  - daily −2% → close and pause for the day;
  - total −6% → close and halt for good;
  - no entries 00:00–02:00.
- **FundedNext-safe extras** (inputs):
  - weekly cap on new trades (default 10);
  - **Friday flat** from 21:00 server time;
  - **no entries within ±30 minutes of high-impact news** for either currency (MT5's built-in calendar; inactive in the Strategy Tester);
  - a maximum hold time for every trade.
- **Exits:** every trade has a stop and a take-profit in R (fixed per strategy), plus its maximum hold.
- **Logs:** every decision is logged with its full risk state (`decisions.csv`), together with `fills`, `deals` and `events`. `frame_replay.py --logdir` re-derives each decision; 0 mismatches is required.
- **Plug-in modules:** `CModule` (symbol, timeframe, signal → direction, stop in pips, take-profit R, maximum hold).
  - **Only module so far:** `CMechTest`, a **mechanics test, not a strategy**. It is off by default and meant for the Strategy Tester only.

## Hashes (sha256, first 12)
| File | Hash |
|---|---|
| `TRILLZZ_FWD_FRAME.mq5` | 54f064a234dc |
| `.ex5` | 72c0e996e61e |
| `TRILLZZ_RiskV6.mqh` | c6cc7a9be702 |
| `TRILLZZ_V6_Tests.ex5` | 277443bf84c2 |

## What it does NOT do
- **It does not make money by itself.** 2% a month needs a strong, frequent forex strategy module: about 20 trades a month at about +0.13 SD net each, or 10 a month at about +0.18 SD.
- **Next step:** find that module.
