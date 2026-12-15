# X3 final verdict: **REJECTED** (frozen S009-AP replication, AUDUSD/NZDUSD 2010–2017)

## Completed checks
- **Ledger** (`closure/ledger_verification.json`): all 4,090 trades pass every spec invariant, checked by independent code (not the Opus engine).
  - Invariants: SELL; signal bar 00:45 and entry 01:00 broker; 32-slot hold with a 09:00 deadline; stop = target = round(0.75 × ATR) using an independently recomputed ATR.
  - Entry and exit prices match the independent path simulation on all 4,090 trades; the maximum P&L difference is 3×10⁻¹⁴ pips.
  - 4,095 eligible signal bars produced 4,090 trades. The 5 missing are stale signal bars (O = H = L = C, 1–2 ticks), refused by v4 rule C5 (`closure/dropped_signal_bars.csv`).
- **Totals confirmed to the cent:**

  | Scenario | Total |
  |---|---:|
  | Gross | −$486.83 |
  | BASE C07 | −$1,388.58 |
  | BASE C14 | −$1,674.88 |
  | STRESS C14 | −$2,143.49 |

  Gross expectancy is −1.1903 pips per trade. All four cost files contain the identical trade set.
- **Timezone** (`closure/TIMEZONE_CONVENTIONS.md`): 2010–2017 is NY local. This differs from Opus v12's EU-DST finding for 2019–24. The V18 2023–24 parity check cannot distinguish those two conventions; this is disclosed.
- **No rescue attempted:** no reversed signal, no changed session times or stops, no 2018–2022 data. 2025–26 is unopened.

## Account-risk replay (items 4–5)
- `closure/account_replay.py` replays the trades through the v16 shared-account simulator with:
  - floating equity marked at bar extremes;
  - gap-through stop fills;
  - slippage;
  - the $1,000 notional cap checked on every entry;
  - one chronological equity series from 2010-02 to 2017-12, with no year resets and a permanent shutdown.
- **Status: COMPLETE** (`closure/account_replay.json`, `closure/replay_*`).
- **AUD-only book (P0):**
  - **$150 shutdown:** C14 on **2014-05-27**, STRESS on 2013-10-23, C07 on 2014-08-20.
  - **Refusals before shutdown:** about 500 entries by the $1,000 notional cap (AUD near or above parity in 2010–13) and 92–103 by the $12.50 risk cap.
  - **After shutdown:** 0 admissions; the stop is permanent. Equity is one chronological series with no year reset.
- **Both legs on a shared cap (P0):** shutdown on 2011-06-01 (C14), 2011-04-08 (STRESS), 2012-08-03 (C07).
- **$50 daily pause: confirmed it never triggers.** The worst intraday floating drawdown from the day start is **−$16.44**, including gaps and slippage. The worst single trade is −$12.24. Gap-through stops occurred 0–4 times, the worst costing −$9.01.
- **Unguarded diagnostic (NOT APPROVED), AUD only:** −$694 (C14) and −$903 (STRESS); minimum worst-case equity $4,097.
- **Correction:** the earlier statement "the $50 pause cannot trigger" was a closed-trade argument (one 0.01 trade risks at most $12.50 nominal). It must be confirmed by this replay, including gap and slippage worst cases.
- **Labelling issue:** the `p0_account.net_usd` figures in `X3_results.json` are unguarded totals. The shutdown dates are correct; the net figures ignore the stop.
- **New issue the replay will expose:** in 2010–13 AUDUSD traded near or above parity, so an AUD 0.01 position was close to or above the $1,000 cap. Many P0 entries will be refused.

## At most three genuinely different future mechanisms (none is an X3 variant)
1. **FX volatility-risk premium / option-implied skew.** Della Corte, Ramadorai & Sarno (2016, JFE) find that currency variance and skew premia predict returns over weeks.
   - Needs FX implied-volatility and risk-reversal history (paid vendor data).
   - Holding periods are multi-day, so retail costs are small relative to the moves.
2. **Signed customer order flow.** Menkhoff, Sarno, Schmeling & Schrimpf (2016, JF) and Evans & Lyons (2002).
   - Needs CLS or bank flow data (paid).
   - Daily or weekly horizon.
3. **Monetary-policy surprise measured from rate futures** (RBA/RBNZ/Fed surprise vs the expected path, with a multi-day FX response).
   - Needs interest-rate futures or OIS history and central-bank calendars (exchange data, likely paid). The FOMC calendar is free.

All three need data purchases, which are not authorised. Under P0, any edge still faces the capacity limit of one 0.01 position.
