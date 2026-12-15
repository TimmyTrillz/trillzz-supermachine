# X3 frozen specification: powered out-of-sample replication of S009-AP (home-hours weakness, AUD/NZD)

Frozen 2026-11-24, before any 2010–2017 AUDUSD/NZDUSD return was computed. Only unsigned spread and activity statistics from 4 sample months had been inspected.

## Why this experiment (and not a new mechanism)
- **Literature:** this is the best-documented intraday mechanism for the two approved pairs. Ranaldo (2009, JBF) shows home currencies weaken during domestic hours; Breedon & Ranaldo (2013, JMCB) find the same pattern in order flow.
- **Prior test:** S009 was rejected only on 2 years (2023–24), all legs, which is underpowered for a 1–3 pip effect.
- **Independence:** 2010–2017 is independent of that test and entirely post-publication.
- **What it decides:** it measures, with adequate power, whether the strongest documented intraday AUD/NZD effect is larger than retail costs. That directly decides whether intraday discovery on these pairs is worth pursuing under P0.
- **No parameter is changed.** This is a replication. It is registered as **X3 = REPLICATION of S009-AP (M10)**, not a new mechanism.

## Rule (unchanged from `fxlab/strategies/s009_home_hours_segmentation.py`, VARIANTS[1], AP leg)
- **Entry:** SELL AUDUSD and SELL NZDUSD on the completed 00:45 broker bar, filling at the next bar's open.
- **Exit:** a time exit after 32 market slots (broker 01:00–09:00). Stop and target are each 0.75 × the previous-day ATR (20 completed days, from Opus `indicators.prev_day_atr_pips`).
- **Global filters:** Opus `common.allowed`. Its evaluation start is set at runtime to **2010-02-01**, the only change; it replaces the 2023 start and leaves a warm-up for the ATR. No strategy file is edited.
- **Engine:** Opus `engine_v4` (clock-based time exits, causal fills, stop-first, stale-bar rejection), used unmodified.

## Data
- **Source:** HistData Generic ASCII ticks, AUDUSD and NZDUSD, 2010-01..2017-12 (V18 approval).
- **Clock:** stamps are converted to UTC using the empirically verified convention for each year (`outputs/clock_by_year.json`). They are then converted to the project's EU-DST broker clock (UTC+2 / UTC+3 on EU dates, `Europe/Athens`).
- **Bars:** M15 bid OHLC from bid ticks. `spread_points` is set to 0, so the cost model's assumed spreads apply. HistData's 2010–2013 spreads are synthetic and unusable.
- **Off limits:** no 2018–2022 or 2025+ data exists in the pipeline; the downloader refuses those months.

## Cost scenarios (all reported)
- **ZERO:** gross predictability. No spread, slippage or commission.
- **BASE_C07:** Opus BASE (AUD 1.2 / NZD 1.6 pips; ×2 at broker 23:00–00:59; slippage 0.1 / 0.3) plus $0.07 per round trip.
- **BASE_C14:** the same with $0.14 per round trip.
- **STRESS_C14:** Opus STRESS spreads (2.0 / 2.6; rollover ×3; slippage 0.3 / 1.0) plus $0.14 per round trip.
- **Observed-spread sensitivity:** for years where HistData spreads float, the median spread per pair at broker 01:00 and 09:00, plus C14.

## Primary metric and decision (fixed now)
- **Daily P&L:** sum both legs per entry date (USD at 0.01 lot each). Newey-West t with lag 5 on the daily series.
- **Gross predictability:** the ZERO-cost mean per trade in pips (positive = home currency weakened) and its NW t.
- **PASS** requires all of:
  - BASE_C14 daily mean > 0 with NW t ≥ 3.0;
  - STRESS_C14 mean > 0;
  - BASE_C14 positive in at least 6 of 8 calendar years;
  - both pairs individually positive under BASE_C14.
- **REJECT** if any of:
  - BASE_C14 mean ≤ 0;
  - ZERO-cost gross mean ≤ 0;
  - ZERO-cost gross mean < BASE_C14 round-trip cost, meaning gross predictability exists but is smaller than costs. This is reported as **"gross < cost"**.
- **INCONCLUSIVE:** anything else.
- **Multiple testing:** this is 1 pre-registered test. The project-wide threshold t ≥ 3.0 is applied.

## Feasibility (reported whatever the decision)
- P0 allows **one** of the two legs at a time ($1,000 gross notional). The AUD leg is pre-declared as the P0 leg.
- Nominal risk = 0.75 × ATR stop + costs ≤ $12.50 is checked per trade.
- Earnings are reported as $ per year under P0, with no extrapolation beyond the measured sample.
