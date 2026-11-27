# M68 preregistration: low-tick-volume daily cross-sectional FX reversal (2026-11-27)

- **Model:** claude-opus-5-5. **Workspace:** OPUS_100 (OPUS 1).
- **Owner request:** "Test volume idea". The ID was claimed in `trillzz-team/LANES.md` before use.
- **Sealed before any return that combines the signal with future prices is computed.**
- **Rule:** thresholds are **not changed after the numbers are seen**. Any change becomes a disclosed amendment.

## Mechanism (read in full this session)
- **Source:** Gargano, Riddiough & Sarno (2017), *The Value of Volume in Foreign Exchange*, using CLS settlement volume (Nov 2011 – Dec 2016, 31 pairs).
- **The finding:** a daily cross-sectional reversal works only among **low-volume** pairs (RevL: Sharpe 1.82 gross; the high-volume version RevH: 0.46).
- **Why (Campbell–Grossman–Wang logic):** low-volume price moves are liquidity or non-information shocks, and they reverse as dealers unwind. High-volume moves carry information and persist.
- **This test:** whether the same holds with **MT5 tick volume** as the volume proxy.

## Disclosed against-evidence (before testing)
- **Sonnet H4 (M52, closed):** "volume adds nothing vs range-matched control". MT5 tick volume may just measure volatility.
- **Different setup from the paper:** the published effect uses true CLS volume, 31 pairs and interbank costs. Our 8 MT5 pairs, tick volume and retail C14 costs will likely shrink it.
- **Plain reversals are closed:** M25/M26. Only the low-volume condition is new.

## Gate numbers (unconditional; `outputs/code/m68_power.py`, `outputs/dev/m68_power.json`)
- **Inputs:** M = 130, K = 4.204. 8 pairs; daily RMS 40–77 pips; C14 cost 3.0–4.0 pips per leg; cost/RMS 0.061 per leg; average |correlation| 0.38.
- **Design with 4 legs a day:** N_eff = 7,248, MDE = 0.049, **MDE + cost = 0.110 ≤ 0.15** (power PASS).
- **Literature check:** published 0.115 SD/day gross ≥ 0.110 (PASS, marginally).

## Data and sample
- **Data:** `DATA_EXT/mt5_demo_2010_2024/*_M15_*.csv` for EURUSD, GBPUSD, AUDUSD, NZDUSD, USDJPY, USDCAD, USDCHF, EURGBP.
  - **Sample:** 2010-01 to 2024-12, run ONCE.
  - **Signal needs 20 days of history**, so trading starts after the first 21 days.
- **Excluded:** no 2025–2026 data.

## Rules (frozen)
- **Clock:** each trading weekday at the **02:00 server bar** (the first time v6 allows an entry). Monday to Friday.
- **Signal inputs per pair**, using only bars before 02:00:
  - **24-hour return:** close of the last 96 M15 bars, i.e. the 02:00 bar's open minus the open 96 bars earlier, in pips.
  - **Standardised:** divided by the RMS of that pair's previous 20 such 24-hour returns.
  - **Relative volume:** sum of `tick_volume` over the same 96 bars, divided by the mean of the previous 20 such sums.
- **Selection:**
  - take the **4 pairs with the lowest relative volume**;
  - among them, **buy the 2 with the lowest standardised return** and **sell the 2 with the highest**.
  - Ties are broken by symbol name.
- **Entry:** at the open of the 02:00 bar.
- **Stop:** 2 × the pair's 20-day RMS of 24-hour returns (pips), checked on every M15 bar's high/low. If hit, the exit is at the stop price.
- **Exit:** the open of the next trading day's 02:00 bar (24 h). **Friday entries** exit at the open of the Friday **21:00** bar (Friday flat). No take-profit.
- **Size:** risk 0.6% = $30 per leg, so 4 legs = $120 ≤ v6 danger total $140.
  - **Formula:** lots = floor(30 / ((stop + cost) × pip value per 0.01)) × 0.01. Skip the leg if 0.01 lot already exceeds $40.
- **Account rules (v6, $5k, simulated on M15 bars):**
  - day P&L ≤ −$100 → close all and stop for that day;
  - equity ≤ $4,700 → close all and **halt for good**. The result counts as it stands.

## Costs (frozen, C14)
- **Spread:** EURUSD 1.0, USDJPY 1.0, AUDUSD 1.2, GBPUSD 1.4, NZDUSD 1.6, USDCAD 1.4, USDCHF 1.4, EURGBP 1.4.
- **Plus:** slippage 0.3 per side + $0.14 per 0.01-lot round trip, converted at the pip value.
- **Swap:** −0.5 pip per night held; Wednesday night counts ×3.

## Pass rule (all must hold)
1. **Primary:** a one-sided t-test of daily net portfolio P&L over 2010–2024 gives **t ≥ 3.36**, i.e. z(0.05/130).
2. **Both halves positive:** net P&L > 0 in 2010–2017 **and** 2018–2024.
3. **No halt:** the 6% total halt is never hit.

## Reported either way
- monthly growth % on $5k, worst drawdown, months with a loss, trades per month;
- FundedNext pass odds from `trillzz-challenge-math`, using the measured per-trade Sharpe, against the luck baseline.

## Deliberately NOT done
- no parameter search;
- no alternative windows, volume definitions or pair sets;
- no rescue variants if it fails.
