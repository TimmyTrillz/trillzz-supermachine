# M36 macro surprise: the cheap route (plan only; nothing downloaded, bought, sealed or tested)

Date 2026-11-27 · model claude-opus-5-5 · the owner chose "Try the cheap option".

## Data: a free route exists, on the owner's own MT5
- **MetaTrader 5 has a built-in economic calendar.** `CalendarValueHistory` returns, per release:
  - `actual_value`, `forecast_value` (the consensus field, x10^6, LONG_MIN if missing), `prev_value`;
  - importance (low, moderate or high);
  - time in **server time**.
  - Docs: https://www.mql5.com/en/docs/calendar/calendarvaluehistory and
    https://www.mql5.com/en/docs/constants/structures/mqlcalendar
- **Cost:** $0. It comes with the MetaQuotes-Demo terminal. No account login or purchase is needed.
- **Unknown until exported:**
  - how far back it goes;
  - whether `forecast_value` is a true pre-release consensus. A third-party guide calls it consensus; the official docs
    just say "forecast".
  - The export must check both before any gate is sealed.
- **The paid fallbacks are not needed unless MT5 fails:**
  - Financial Modeling Prep, from about $100/month, has `estimate`/`actual` fields; its history floor is unconfirmed.
  - Trading Economics, about $149-299/month (third-party figures).
- **Not used:** Myfxbook or ForexFactory scraping (terms of use).

## The MT5 step, and why it is not run yet
- **MT5 is running now** (terminal64 since 02:39 today), most likely with OPUS 1's live CVM bot.
- The standing rule is never to touch MT5 while it is running. The export needs either:
  - the owner to run a read-only script on a spare chart themselves (no trading, no EA changes); or
  - a moment the owner picks when the terminal can be used.
- **The script** (to write next) would be `TRILLZZ_OPUS_CalendarExport.mq5`:
  - read-only, with no trade calls;
  - it exports high-importance releases for USD, EUR, GBP, JPY, AUD, NZD, CAD and CHF, **2015-01-01 to 2024-12-31
    only**. The date range stops at 2024, so no 2025+ rows are read.
  - it writes `MQL5\Files\TRILLZZ_OPUS\calendar\calendar_2015_2024.csv`.

## Draft rules (fixed from first principles, to be sealed after the export passes its checks)
- **Sample:** 2015-2024 only. Time-of-day work needs the verified server clock (trillzz-costs). Training 2015-2019,
  validation 2020-2024.
- **Events:**
  - every **high-importance** release with both an actual and a forecast number (speeches drop out automatically);
  - the importance flag is MetaQuotes', not hand-picked.
- **Surprise:** sign(actual - forecast). A positive surprise means that currency should strengthen. Every nonzero
  surprise is traded. A size filter would cut the trade count below what the power check needs.
- **Trades:**
  - a USD release trades all 7 USD pairs;
  - a foreign release trades its one USD pair.
- **Entry:** close of the M15 bar ending **30 minutes after** the release. This skips the first spike and the spread
  blow-out.
- **Exit:** 24 hours later. No new trade on a pair while one is open there.
- **Costs:** spread, slippage, C14 commission and swaps, plus **1 extra pip** of news slippage per trade (disclosed).

## Power by counting (estimates; the real count needs the export)
- **K** = 3.865 (test #40).
- **1-day cost/RMS:** about 0.067, or about 0.085 with the news pip.
- **N_eff needed:** about **3,500**.

| Source of trades | Per year (estimate) |
|---|---|
| USD high-importance numeric releases ~40 x 7 pairs, counted as 1.75 | ~70 |
| 7 foreign currencies x ~40 releases, 1 pair each | ~280 |
| **Total** | **~350 a year, about 3,500 over 10 years** |

**Verdict by counting: borderline.**
- It passes only if the calendar has about 40+ numeric high-importance releases per currency per year.
- The export settles this before anything is sealed.

## Honest odds
- **Low to medium.** Published work (not read this session) finds most of the price reaction in the first minutes,
  and we deliberately enter 30 minutes later. The bet is on the slower part of the move.
- **Disclosed neighbour:** M15 (post-08:30 US data-shock continuation, rejected twice) used the *price* shock. M36 uses
  the *consensus* surprise, which is a different signal, but the same family (F09).
- **No overlap with OPUS 1.** It uses news-driven 1-day trades; CVM is monthly, and edge #2 is gold and index trend.
