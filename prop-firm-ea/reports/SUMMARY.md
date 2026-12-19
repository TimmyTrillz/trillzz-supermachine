# PropFirmChallengeEA — backtest summary (2026-12-19)

**Verdict: FAIL. Do not buy a challenge for this EA.** On 10 years of MetaQuotes-Demo M15 data it loses money on
EURUSD, GBPUSD, USDJPY and XAUUSD, before and after costs, with default inputs and across a 216-setting grid.
Its rule guards work: no run broke the 5% daily or 10% overall limit.

## How it was tested

- **Compile:** `PropFirmChallengeEA.mq5` compiled in the portable copy `C:\Users\joshp\MT5_TESTER` with MetaEditor:
  0 errors, 0 warnings. The source is unchanged.
- **MT5 Strategy Tester: not run.**
  - The portable copy has no trading account, so the tester refuses to start.
  - The main terminal (`C:\Program Files\MetaTrader 5`) hosts the live CVM demo forward test, so I did not start,
    close or reconfigure it.
- **Instead: a Python replica of the EA** (`backtest/pfc_backtest.py`).
  - It follows the EA's logic for signals, stop/target, partial close and breakeven, trailing, risk sizing,
    the daily, overall and target guards, session and Friday rules, and trades and losses per day.
  - Data: MetaQuotes-Demo M15 bars, 2010–2024 (`data/mt5_hist_copy_20261212`, server time).
    That export stops at 2024-12-31, so there is no 2025–2026 data here.
  - Price path inside each bar: up bar O→L→H→C, down bar O→H→L→C. This is coarser than the MT5 tester's 1-minute
    OHLC or real-tick modes.
  - Costs:
    - The bar spreads in the export are minimum spreads (often 0), so they are floored at EURUSD 0.6, GBPUSD 0.9,
      USDJPY 0.8 pip and XAUUSD $0.20.
    - Slippage: 0.3 pip on forex, $0.05 on gold.
    - Commission: $7 per lot per side on forex (C14), 0.0016% of notional per side on gold.
    - No swaps.
- **Split:** in-sample 2015–2021 for the grid; out-of-sample 2022–2024, looked at once.

## 1. The underlying edge (Funded mode, no target stop, loss guards relaxed)

| Symbol | 2015–2021 PF | 2022–2024 PF | Trades IS / OOS | Win % IS / OOS |
|---|---|---|---|---|
| EURUSD | 0.75 | 0.62 | 857 / 700 | 45.5 / 44.1 |
| GBPUSD | 0.75 | 0.67 | 1014 / 724 | 44.7 / 42.3 |
| USDJPY | 0.71 | 0.78 | 899 / 970 | 46.4 / 46.8 |
| XAUUSD | 0.84 | 0.86 | 1665 / 1016 | 45.6 / 47.0 |

- **With zero spread, slippage and commission, PF is still below 1:**
  - 0.87 (EURUSD) and 0.90 (XAUUSD) with default exits, 2019–2024;
  - 0.91–0.97 on all 4 symbols without the partial close, 2015–2024.
  - The entry signal itself has no edge; costs only make it worse.
- **With only the 8% overall stop removed** (daily guard and half-risk-in-drawdown kept), a 2015–2024 run on each
  symbol ends at about −50%. At that point the EA's minimum-risk floor stops it trading.

## 2. Small optimisation (2015–2021 only)

- **Grid:** RR 1.5/2/3; entry/trend timeframe M15/H1, M30/H1, H1/H4; ATR trail 0/1.5/2.5; session 08–19 or
  10–18 server time.
- That is 54 settings × 4 symbols = 216 runs at 0.5% risk. Full results: `grid_is_2015_2021.json`.

**Result:** median PF 0.82; **best PF 1.01** (XAUUSD, H1 entry, H4 trend, RR 3, 10–18). Every forex setting was
below 0.93.

**Out-of-sample check (2022–2024) of that best setting:**

| Symbol | 2015–2021 PF | 2022–2024 PF | 2022–2024 net |
|---|---|---|---|
| XAUUSD | 1.01 (t = −0.02) | 1.12 (t = 0.78, 269 trades) | +7.6%, max equity DD 10.0% |
| EURUSD | – | 0.73 | – |
| GBPUSD | – | 0.83 | – |
| USDJPY | – | 0.92 | – |

The gold gain is not an edge:
- it is the best of 216 tries;
- it is not statistically significant;
- all of it comes from long trades during the 2022–2024 gold rally: longs +0.20 R per trade, shorts −0.14 R.

**No `.set` file was saved, because no setting passed.**

## 3. Challenge simulations (Phase 1, default inputs, fresh $10k, 180 days per attempt)

115 attempts per row, one starting on the 1st of each month from 2015-01 to 2024-07. Full results:
`challenge_windows.json`.

| Setup | Pass (+8%) | EA locked at −8% | Neither after 180 days (median P&L) | Pass % 2015–21 / 2022–24 |
|---|---|---|---|---|
| EURUSD | 0 | 13 | 102 (−7.9%) | 0 / 0 |
| GBPUSD | 1 | 3 | 111 (−7.9%) | 1.2 / 0 |
| USDJPY | 1 | 8 | 106 (−7.9%) | 1.2 / 0 |
| XAUUSD | 10 | 0 | 105 (−7.8%) | 4.8 / 19.4 |
| All 4 on one account | 3 | 61 | 51 (−7.9%) | 3.6 / 0 |
| XAUUSD, best grid setting | 8 | 0 | 107 (−1.1%) | 3.6 / 16.1 |

- **"Neither" is in practice a failed attempt.**
  - The EA shrinks its risk as it nears its −8% stop.
  - It then sits just above that stop and almost never recovers.
- **Rule limits held in every run.**
  - 0 breaches of the firm's 5% daily limit and 0 of its 10% overall limit.
  - Worst single day: −3.6% of initial balance, inside the EA's own 3.5% guard plus slippage.
- **Passes when they happened:**
  - the 4-symbol account passed in 5–10 days;
  - gold alone took a median of 56 days.

## Notes on the EA code (no changes made)

1. **The defaults are looser than the owner's risk policy** (`risk/RISK_POLICY.md`, `OWNER_2026_11_27`, scaled
   to $10k).
   - The EA uses 0.75% risk per trade, a 3.5% daily stop and an 8% overall stop.
   - The policy allows 0.5%, $200 (2%) per day and a $9,400 floor (6%).
2. **`g_targetHit` is not saved across restarts.** If the EA is reloaded after the target is reached, it starts
   trading again.
3. **The minimum-days "ping" trades** (0.01 lot, held 2 minutes) could be read as a prohibited challenge-passing
   tactic. Check this with FundedNext before relying on it.
4. **The news filter is off in the tester by design**, so backtests include news spikes the live EA would skip.
   That cannot rescue an entry signal whose PF is below 1 before any costs.

## What would be needed next

- **An entry rule with a measured edge**, put through `trillzz-gate` before anyone builds it. More tuning of this
  trend-pullback signal is not worth it.
- **An MT5-native check**, if you still want one: a demo account logged in to the portable tester copy (your OK
  and your login), or a time when the main terminal can be closed.

Files: `backtest/pfc_backtest.py` (replica), `backtest/optimize.py`, `backtest/windows.py`,
`backtest/quick.py`, `reports/*.json`.

---

# Round 2 (2026-12-19): EA fixes and a screen of 5 new entry ideas

**Verdict: FAIL.**
- None of the 5 ideas gives an edge that can pass a Phase 1 challenge (+8%) inside a year at the owner's 0.5% risk.
- One idea, daily RSI(2) mean reversion, held up out-of-sample on 3 of 4 symbols. Its gain per trade is too small:
  0% of simulated challenges passed. So I did not add it to the EA.

## EA code fixes (v1.10, compiles 0 errors / 0 warnings)
- **Risk defaults now match `OWNER_2026_11_27`:**
  - `InpRiskPct` 0.75 → 0.5;
  - `InpDailyStopPct` 3.5 → 2.0;
  - `InpMaxStopPct` 8.0 → 6.0.
- **Target state survives a restart.** `g_targetHit` is saved to a GlobalVariable when the target is hit and
  restored in `OnInit`. The key now includes the phase: `PFC_<login>_<magic>_P<phase>_`.
- **Ping trades are off by default** (`InpAutoMinDays = false`). Before turning them on, check with FundedNext
  that they are not a banned challenge-passing tactic.

## The screen
- **Setup:** same data (MetaQuotes-Demo M15), same costs and the same split as round 1: settings judged on
  2015–2021, out-of-sample 2022–2024.
- **Symbols:** EURUSD, GBPUSD, USDJPY, XAUUSD, US30, US500. The export has no NAS100.
- **Measure:** each trade is scored in R (net P&L divided by the initial stop distance).
- **p-value:** a one-sided bootstrap of the mean R (5,000 resamples).
- **Files:** script `backtest/concepts.py`; every row in `concepts_stats.csv`; every trade in `concepts_trades.json`.

| Idea | Rules (fixed in advance) | Variants | Median PF IS → OOS | Best IS PF |
|---|---|---|---|---|
| London breakout (LBO) | Asian range 00–08 server; stop orders 08–12; stop at the other side; TP 1R, 2R or 20:00 | 3 | 0.88 → 0.94 | 1.08 |
| NY opening range (NYORB) | 16:30–17:00 server range; entries 17–20; TP 1R, 2R or 22:45 | 3 | 0.79 → 0.93 | 1.03 |
| Donchian (DON) | close beyond N-bar channel, N = 20/55 on H4/D1; 2×ATR stop; exit on N/2 opposite channel | 4 | 0.96 → 1.15 | 1.60 |
| Daily bias + PDH/PDL break (PDH) | D1 close vs EMA50 sets the side; break of previous day's high/low 08–20; stop 0.5×ATR(D1); TP 1.5R, 3R or 22:45 | 3 | 0.86 → 0.79 | 1.01 |
| RSI(2) mean reversion (RSI2) | close vs SMA200 trend filter; RSI(2) < 10 (or 5) to buy, mirror to sell; exit on close beyond SMA5; 3×ATR stop; D1/H4 | 4 | 0.98 → 1.11 | 1.80 |

- Every London, NY and PDH variant lost in-sample on every forex pair.
- Out-of-sample, the only forex PFs above 1 were USDJPY London breakout: 1.16 (exit at 20:00) and 1.09 (2R).

**Selected in-sample only** (IS PF ≥ 1.2 and ≥ 30 trades): 9 of 102 symbol-variants. Out-of-sample:

| Symbol | Variant | IS n / PF / p | OOS n / PF / p |
|---|---|---|---|
| GBPUSD | RSI2_D1_10 | 86 / 1.23 / 0.24 | 36 / 2.38 / 0.02 |
| GBPUSD | RSI2_D1_5 | 46 / 1.80 / 0.09 | 16 / 8.06 / 0.00 |
| USDJPY | RSI2_D1_10 | 88 / 1.25 / 0.22 | 37 / 0.66 / 0.84 |
| USDJPY | RSI2_D1_5 | 44 / 1.63 / 0.13 | 18 / 0.60 / 0.80 |
| US30 | RSI2_D1_10 | 73 / 1.69 / 0.05 | 43 / 1.35 / 0.22 |
| US30 | RSI2_D1_5 | 44 / 1.44 / 0.17 | 28 / 1.54 / 0.20 |
| US500 | RSI2_D1_10 | 80 / 1.43 / 0.11 | 37 / 2.16 / 0.04 |
| US500 | RSI2_D1_5 | 39 / 1.79 / 0.07 | 23 / 4.47 / 0.01 |
| XAUUSD | DON_H4_20 | 307 / 1.29 / 0.09 | 136 / 1.30 / 0.17 |

**Pooled OOS for the in-sample picks:**
- RSI2_D1_10: 153 trades, PF 1.27, mean +0.043 R, p = 0.13.
- RSI2_D1_5: 85 trades, PF 1.74, mean +0.105 R, p = 0.03.
- DON_H4_20 on gold: 136 trades, PF 1.30, p = 0.17.

With 102 symbol-variants tested, p = 0.03 is not strong evidence. It is only suggestive, and it fits the published
evidence that short-term index pullbacks revert.

## Challenge pass rates from these trade streams
- **Setup:** fixed risk per trade; EA stop at −6%; target +8%; one attempt starting each month from 2015-01 to
  2024-07 (115 attempts). File: `stream_challenge.csv`.
- **Approximation:** P&L is booked in entry order, and floating losses during the day are not tracked.

| Strategy | Risk | Pass ≤ 6 mo | Pass ≤ 12 mo | Fail (−6%) ≤ 12 mo | Median P&L if neither after 12 mo |
|---|---|---|---|---|---|
| RSI2_D1_10, 4 symbols | 0.5% | 0% | 0% | 0% | +1.2% |
| RSI2_D1_5, 4 symbols | 0.5% | 0% | 0% | 0% | +1.0% |
| DON_H4_20, XAUUSD | 0.5% | 7.8% | 25.2% | 2.6% | +1.5% |
| DON_H4_20, XAUUSD (above policy) | 1.0% | 32.2% | 46.1% | 41.7% | +2.6% |

- **RSI2 is low-risk but far too slow.**
  - With a 3×ATR stop, a +0.05–0.10 R average is only +0.03–0.05% per trade at 0.5% risk.
  - At about 12 trades per symbol per year, that is roughly +1% a year.
- **The gold Donchian rule passes a quarter of attempts within a year at 0.5%.** But it is one symbol, and its
  in-sample p-value is 0.09. At 1% risk (above policy), failures nearly equal passes.

## Decision
- **Not implemented in the EA.**
  - RSI2 meets the "PF ≥ 1.2 OOS on more than one symbol" bar.
  - But it has too few trades and 0% challenge passes, so coding it would not change the answer.
- **Possible next step, needing a new preregistration through `trillzz-gate`:** RSI(2) on US500/US30/GBPUSD with
  risk set from a tighter, preregistered stop. That would make each R worth more. Don't tune it on 2022–2024: that
  data has now been seen.
