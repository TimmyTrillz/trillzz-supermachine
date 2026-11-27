# FX strategy factory (F1): 177 settings, train 1985-2009, validate 2010-2024. Preregistration, NOT RUN

Date: 2026-11-27. Model: claude-opus-5-5. Sealed in `FX_FACTORY_SEAL_SHA256.txt`. Nothing has been computed.

**The owner's request, verbatim:** "Build a FOREX STRATEGY FACTORY with trillzz-gate rules on the Federal Reserve
H.10 daily data I already have ... Before testing anything, seal: the full list of every setting to be tried,
training period 1985-2009, validation 2010-2024, and the selection rule ... Then show me the sealed plan and how many
settings will be tested, and ASK before running."

## Honesty block
- **Registry:** trend/breakout and mean-reversion families are CLOSED in the shared registry on 2-15 year samples (M01,
  M42, M45, M47, M50, M26 and others). This factory runs as an **OWNER_OVERRIDE**.
  - **New inputs:** 40 years of daily data, and a validation period that no factory setting has seen.
- **Validation is untouched by these settings,** but not by the project: 2010-2024 FX has been looked at in other
  tests. That is disclosed. The cleanest final proof would still be a demo forward test or the 2025+ exam.
- **Counted as one test (#37)** at project level. Within the factory, 177 settings are corrected for explicitly
  (Bonferroni, below).

## Settings: the full list is sealed by hash
- **File:** `FACTORY_SETTINGS.csv`, sha256 **c288fe2cef2202798098fff340858f40a4a040ff9f0970ca716018030c419df9**.
- **177 settings in total.** Each runs on all 7 pairs at once, at 0.01 lot per pair.

| Family | Rule | Settings | Count |
|---|---|---|---|
| A1 MA crossover | position = sign(MA_fast - MA_slow); re-evaluated daily or each Monday | (fast, slow) in (5,50) (5,100) (5,200) (10,50) (10,100) (10,200) (20,50) (20,100) (20,200) (50,100) (50,200); rebalance daily or weekly; stop none, 3 or 5 | 66 |
| A2 Donchian | long when close > highest close of the last N days; short when close < lowest of N; exit on the opposite M-day extreme | (N, M) in (20,10) (55,10) (55,20) (100,10) (100,20); stop none, 3 or 5 | 15 |
| A3 TSMOM | every H days, position = sign(close / close L days ago - 1) | L in 20, 60, 120, 250; H in 5, 20; stop none, 3 or 5 | 24 |
| B1 Z-score mean reversion | z = (close - MA_n) / sd_n; SELL if z >= e, BUY if z <= -e; exit when z crosses 0, at max hold h days, or at the stop | n in 5, 10, 20, 50; e in 1.5, 2.0, 2.5; h in 5, 10, 20; stop none or 3 | 72 |

**Stop:**
- stop_mult x D20 from the entry price, where D20 = mean absolute daily close change over the previous 20 days.
- It is checked on daily closes only: H.10 has no highs or lows. The exit happens at the next day's price.
- "none" means exits come only from the rule.

## Data and execution
- **Prices:** H.10 daily noon rates, 1985-01-02 to 2024-12-31 (`external_data/raw/fred_h10_long/`, manifest
  hashed).
  - Pairs: AUDUSD, NZDUSD, GBPUSD, USDJPY, USDCHF, USDCAD, and EURUSD from 1999 (DEXGEUS is unavailable, see M30-LONG
    RA1).
  - Missing days are skipped. Indicators use only past and current closes.
- **No look-ahead:** a signal computed on day t's rate is **filled at day t+1's rate**. Exits work the same way.
- **Warm-up:** each setting needs its longest window of history before its first trade (up to 250 days). The warm-up
  comes out of each period's own data.
  - Training trades: 1985-2009.
  - Validation trades: 2010-2024, with indicators warmed up on late-2009 data. That uses prices only, never results.

**Costs per round trip (today's retail):**
- spread from the E table: EURUSD 1.0, AUDUSD 1.2, GBPUSD 1.4, NZDUSD 1.6, USDJPY 1.0, USDCHF 1.5, USDCAD 1.5 pips;
- slippage 0.3 pip per side;
- C14 commission ($0.14 per 0.01 lot round trip);
- **swap for every night held**, using the demo's direction-specific rates in points. Debits are charged and credits
  count as 0. Wednesday counts x3, and weekend nights are covered by the Wednesday triple.
- **P&L** in USD at 0.01 lot: USD-quote pairs at $0.10 per pip; USD-base pairs converted at the exit rate.

## Selection rule (training 1985-2009)
**Random twin:** for each setting, keep exactly the same trades (same entries, exits and holds) but flip each
direction at random.
- The twin's expected net = -(average cost), with the sd of the summed gross moves.
- **Analytic twin z** = (actual net + sum of expected twin costs) / sqrt(sum of squared trade gross P&L). This is the
  sign-randomisation test with the normal approximation.
- One-sided p = 1 - Phi(z).

**A setting SURVIVES training only if all of these hold:**
- **T1:** training net after costs > $0.
- **T2:** twin p <= **0.05 / 177 = 0.000282** (Bonferroni; z >= 3.45). This is the "beats 95% of twins after
  multiple-testing correction" rule.
- **T3:** at least 100 trades in training.
- **T4:** at least 60% of training years with trades are net positive.

**If more than 5 survive,** keep the **5 with the highest training z**. Ties go to the lower setting ID.

## Validation (2010-2024, run ONCE, only for survivors)
**A survivor is a CANDIDATE only if all of these hold:**
- **V1:** net after costs > $0 over 2010-2024.
- **V2:** twin p <= 0.05 / (number of survivors).
- **V3:** at least 9 of 15 years net positive.
- **V4:** 2018-2024 net > $0, so it still works in the most recent years.

**If nothing survives training, or no survivor passes validation:** the factory is closed, and nothing is re-run with
other settings.

## Outputs (all published, losers included)
- `factory_training.csv`: all 177 settings, with net, trades, z, p, years positive and survival.
- `factory_validation.csv`: the survivors' validation results.
- A Backtest Lab section:
  - all 177 settings as a training chart, with the survival line drawn;
  - the survivors' validation equity curves, by year and by pair;
  - their trade lists and random-twin comparisons.

## Account fit (reported, not a rule)
- **FN25_RESEARCH:** largest lot such that the planned risk (stop, or 3 x D20 if no stop, x pip value) <= $187.50;
  scaled results reported.
- **Sleeve C** (0.01 lot) is the base case above.

The thresholds, settings list and periods are not changed after any number is seen.
