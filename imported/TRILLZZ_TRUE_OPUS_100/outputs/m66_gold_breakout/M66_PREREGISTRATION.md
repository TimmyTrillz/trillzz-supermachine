# M66: gold multi-day breakout with ATR stop and target (the owner's video pick), one sealed backtest

Date: 2026-11-27. Model: claude-opus-5-5. Sealed in `M66_SEAL_SHA256.txt` before any number is computed.

**Owner, in chat (abridged):** "From OPUS 1's video triage ... pick the ONE clearest strategy that trades gold or
EURUSD about 2-3 times a week with exact rules ... check the registry (say honestly if it's a closed idea), then seal
those exact rules and backtest them ONCE on MT5 2010-2024 with real costs ... plus my challenge pass odds ... build the
FundedNext-safe bot body (0.5% risk, daily loss stop, max 3 trades/week, no big-news trades, flat on Fridays)".

## Source and honesty notes
- **Video:** OPUS 1's triage (`OPUS_100/outputs/VIDEO_TRIAGE.md`, 48 videos) has exactly one TEST verdict.
  - It is #23, DaviddTech, "Best AI Trading Bots of 2027?" (https://youtu.be/-bGy0X4uVww): "trend-following and
    breakout rules with ATR stops and fixed targets".
  - The videos could not be watched (no transcripts), so **the exact numbers below are ours**. They are fixed from
    the description and first principles, **not from any data**.
- **Registry:**
  - Daily trend/breakout on **FX** is closed (factory F1, sealed 8f6427d3: Donchian/MA/TSMOM lost in 2010-2024), so
    **EURUSD is excluded**.
  - Multi-week multi-asset trend (S-MT1/2/3, which included gold) failed.
  - OPUS 1's GOLDTREND is a monthly 12-month trend.
  - Gold **multi-day (1-4 day) breakout** has not been tested anywhere, so it gets new ID **M66** (claimed in
    LANES.md). It belongs to the trend family, which has 0 successes after 2009. That is stated in advance.
- **K:** 4.199, using OPUS 1's project-wide count M = 127, the conservative choice (True Opus's own count would give
  about 3.87).

## Data
- MT5 MetaQuotes-Demo XAUUSD M15 bid bars, 2010-01-01 to 2024-12-31 (`external_data/mt5_demo/hist/`). Any 2025+ row
  makes the script refuse.
- **Daily bars** = M15 bars grouped by server date (server = New York 17:00 rollover convention).
- The script uses daily bars plus M15 bars for exits. No time-of-day rule other than the Friday exit, so the
  2010-2014 clock caveat does not matter.

## Rules (frozen)
**Signal, at a daily close on day d (Monday-Thursday signal days only):**
- `ATR` = 14-day average true range up to and including d.
- **Long** if close(d) > highest high of days d-10..d-1.
- **Short** if close(d) < lowest low of days d-10..d-1.

**Entry:**
- At the open of the first M15 bar of the next trading day.
- **No entries on Fridays.**
- At most **3 entries per week** (Monday-Sunday); one position at a time; a signal while a position is open is
  ignored.

**Exits:**
- **Stop** = entry ∓ 2 x ATR; **target** = entry ± 2 x ATR (1R, per OPUS 1's REALISTIC_TIMELINE finding that 1R
  maximises pass odds at realistic edges).
- Checked on M15 bars:
  - if a bar's open gaps beyond the stop or target, the fill is at the open;
  - if a bar touches both, the stop counts first.
- **Friday flat:** close at the last M15 bar of Friday with time <= 21:45 server.

**Size (bot body):**
- Account $25,000, fixed (no compounding). Risk **0.5% = $125** per trade, including round-trip cost.
- `lots` = floor(125 / ((2 x ATR + cost per oz) x 100) / 0.01) x 0.01. If below 0.01, skip and count it.

**Daily loss stop (bot body):**
- Close and stop for the day if the closed-plus-floating loss reaches 2% ($500).
- With one $125-risk position this only matters for gaps. Applied anyway.

**News:**
- The backtest has **no full news filter**. The MT5 calendar has USD forecasts only for 2018-2023, so a filter would
  treat periods differently. Disclosed.
- The EA applies a live MQL5-calendar filter: no entry within 120 minutes before a high-importance USD event.

## Costs (project precedent, S-MT2/S-MT3 sealed; the larger of the conservative and demo values)
- **Spread:** XAUUSD **2.92** price units (round trip, charged once).
- **Slippage:** 0.25 x spread per side.
- **Commission:** $7 per lot per side.
- **Swap debits:** long -12.6, short -4.6 points per lot per night (point 0.01, contract 100, so $12.60 and $4.60
  per lot per night); Wednesday x3; credits count as 0.
- **Information only:** the same backtest at a spread of **0.35** (MT1 conservative assumption). It is not used for
  the verdict.

## Gate (counted before returns; reported, not a stop)
- `N` = trades.
- `RMS` of per-trade P&L in R, unconditional over both directions.
- `cost/RMS` and `S_req = K / sqrt(N) + cost/RMS`.
- P1: `S_req <= 0.150`; P2: `N >= 300`.
- **The owner ordered the backtest regardless.** If the gate fails, the replay is labelled
  **OWNER_OVERRIDE_DESCRIPTIVE**: it cannot be called validated or go to the demo on its own.

## Win rules (all must hold)
- **W1:** 2010-2024 net after costs > $0.
- **W2:** beats 1,000 random-direction twins (same entry times, sizes, mirrored stop/target), one-sided p <= 0.05.
  Seed 20261127.
- **W3:** 2018-2024 (the second half) net > $0.
- **W4:** at least 9 of 15 calendar years net positive.

## Challenge odds (information)
- Run `trillzz-challenge-math --sharpe S --risk 0.5 --tpm T` for 6 and 24 months.
  - `S` = the 2018-2024 annualised Sharpe (mean/sd of per-trade $ x sqrt(trades/yr)).
  - `T` = the observed trades/month.
- Shown next to the luck baseline (Sharpe 0) at the same settings.

Thresholds are not changed after any number is seen.
