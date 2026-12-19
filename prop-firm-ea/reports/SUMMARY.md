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
