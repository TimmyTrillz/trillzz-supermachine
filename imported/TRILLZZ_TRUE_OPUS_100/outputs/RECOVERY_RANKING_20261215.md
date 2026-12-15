> **SUPERSEDED IN PART (cycle 2, same day).** M84 failed a placebo audit and is RESEARCH ONLY. Do not paper-trade its EA,
> combine it with CVM, or spend the 2025+ exam on it. Capital preservation and sustainable performance now have **no**
> M84 entry: CVM is the only live candidate in any row. See M84_RESULT.md and RECOVERY_CYCLE2_20261215.md.

# TB-EXEC-006 recovery cycle 1: results and ranking (2026-12-15, True Opus)

## Executed and recovered results
- **M84 (recovered S011): PASS W1-W4** on 103 never-used FOMC days, 2010-2022.
  - Net +$79 per 0.01 lot; MC p 0.042; 8 of 13 years positive.
  - See `outputs/m84_fomc_recovery/M84_RESULT.md`.
- **R21 (SUPERMACHINE): NOT recovered.**
  - It failed its own preregistered bootstrap gate.
  - Its mechanism (fading crowded COT positioning) was closed by M30-LONG (1992-2024).
  - Its 2014-16 holdout was not run.
- **Others re-read from the central register:**
  - TRZ092: +$52 over 15 years, 2020-dependent;
  - USDCHF ML: 62 trades, negative lower bound;
  - M59 fix window (T15B1): decayed 2019-22;
  - S010 gap fade: 176 trades, underpowered.
  - None worth recovering.
- **Also today:** M82 and M83 failed; 2025+ was not opened.

## Ranking by objective (evidence as of today)

| Objective | Best candidate | Why / honesty note |
|---|---|---|
| Long-term profitability | CVM (OPUS 1, live demo) > M84 | Both slow and small; M84's evidence is weak (p 0.042) |
| Challenge completion | **none** | Nothing reaches 2x the luck pass odds; M84 trades about 8 times a year |
| Capital preservation | **M84** | 1 trade per ~6 weeks, 1 x ATR stop, flat before every statement |
| First payout within 14 days | **none** | No evidence-backed strategy can do this; pretending would be gambling |
| Sustainable funded performance | CVM + M84 combined (OPUS 1 portfolio layer) | Independent drivers; combined value not yet measured |

## Research-only EA: `mql5_ea/TRILLZZ_M84_FOMC_GBPUSD.mq5`
- Compiled 0 errors, 0 warnings. **Not installed or attached.**
- Refuses non-demo accounts.

**Paper-test instructions (owner, demo only):**
1. Attach the EA to a **GBPUSD** chart in a demo terminal that stays running. Use a separate demo account from CVM.
2. Leave the default dates (2027 statement days, **tentative**: check the Fed calendar before each) and risk 1%.
3. On each event day it buys at 02:15 server time and closes by 11:45 New York time.
4. Log: `MQL5\Files\TRILLZZ_OPUS\m84\events.csv`.
5. Judge after 8 or more events against the backtest (mean about $0.77 per 0.01 lot after costs), using
   trillzz-forward-test.

## Next authorised avenues
1. M84 one-time 2025+ exam: needs a new owner yes.
2. OPUS 1: CVM + M84 combined pass odds and drawdown (portfolio lane).
3. Continue the recovery pass over the QS10 and Arena zips (not yet opened).
