# M22-OIL-CAD: last week's oil move sets next week's USDCAD direction (gate + replay rules, power-first)

Date: 2026-11-27. Model: claude-opus-5-5. Sealed in `M22_OIL_CAD_SEAL_SHA256.txt` before any number is computed from
these data.

**Owner, in chat (verbatim, abridged):** "I approve downloading the free FRED series DCOILWTICO (daily WTI oil,
1986-2024 only via cosd/coed; do not open 2025+) ... Use the trillzz-gate skill on registry mechanism M22 ... weekly
horizon: last week's oil change sets next week's USDCAD direction, H.10 daily FX, train 1986-2009, validate once on
2010-2024 ... ASK before running any backtest."

## Data
- **Oil:** FRED blocked automated downloads from this machine (connection reset, 3 tries). The owner downloaded the
  file in their own browser from the approved URL. It was moved, unmodified, into `external_data/raw/fred_DCOILWTICO/`.
  - sha256 01371ed8...4c0e, 10,174 rows, 1986-01-02 to 2024-12-31, 0 rows after 2024.
  - Only dates and missing-value counts were inspected.
- **FX:** H.10 DEXCAUS (USDCAD) already on disk, `external_data/raw/fred_h10_long` (manifest hashed 2026-11-27).
- **Hard cutoff:** any row after 2024-12-31 makes the scripts refuse.

## Registry and disclosure
- **M22** "Commodity price change -> commodity-currency move", family F11. Not on DO_NOT_RETEST.
- **Earlier executions,** both REJECT_DEV:
  - **ARN-D2-07** (Arena) copper terms-of-trade shock: 100 trades, -$58.52 base / -$72.75 stress (C07 costs).
  - **ARN-D2-16** (Arena) crude-oil import-cost shock: 46 trades, +$2.71 base / -$17.67 stress.
  - Both were short-horizon event designs on small samples.
- **What is different here:** a weekly, always-in rule on 38 years of data (about 2,000 weekly decisions). This is a
  different horizon and sample of the same mechanism, not a rescue of either rejected design.
- **If it fails, M22 is closed** at the weekly horizon too, and should be added to DO_NOT_RETEST.
- **No overlap with OPUS 1:**
  - CVM is monthly carry, value and momentum. Edge #2 is monthly gold, Nasdaq and Nikkei trend.
  - This test uses oil as the signal, a weekly hold, and USDCAD only.
  - Overlap in positions (both may hold USDCAD) is measured only in a replay.
- Counted as project test **#39**.

## Mechanism (plain English)
- Canada is a large oil exporter. When oil rises, foreign buyers of Canadian oil, and investors in Canadian energy
  companies, need more Canadian dollars. Expected Canadian income also rises.
- If some of that currency buying is slow (corporate hedging programmes, monthly budget flows, slow-moving funds), part
  of last week's oil move shows up in next week's USDCAD.
- Reference, **not read this session:** Ferraro, Rogoff and Rossi (2015), "Can oil prices forecast exchange rates?".
  From memory, it finds the link is mainly **same-day**, with weak or no predictive power at a lag. That works against
  this test, and is stated in advance.
- No literature effect size is claimed. The gate rests on the power rules only.

## Rules fixed from first principles (before any data is seen)
**Weekly clock:**
- Decision day = each **Tuesday t**.
- `oil(t)` = WTI on the last available day on or before Tuesday t, at most 6 days back, otherwise the week is skipped.
- **Signal** = sign(oil(t) - oil(t - 7 days)), as a price *difference*, not a log. The April 2020 negative print
  cannot break it.
  - Oil up: **sell USDCAD** (buy Canadian dollars).
  - Oil down: **buy USDCAD**.
  - Exactly unchanged: no trade.

**Entry and exit:**
- **Entry:** H.10 noon rate on **Wednesday t+1**, or the next available day up to 4 days later.
  - WTI settles in the New York afternoon of Tuesday, after Tuesday's noon FX rate, so Wednesday is the earliest
    honest fill.
- **Exit:** H.10 noon rate on the Wednesday one week later, with the same fallback. That is 5 trading days, so it
  meets the Sleeve C minimum hold.
- Trades never overlap. There is at most one position (0.01 lot USDCAD).

**Stop:**
- Sleeve C $50 stop, checked on daily noon rates.
- At 0.01 lot USDCAD, $50 is about 650 pips, so it will almost never be hit. The 4R take-profit ($200) will not be
  hit either.
- This is disclosed: the exit is effectively time-based.

## Costs (`trillzz-costs`, frozen)
- **Spread:** USDCAD 1.5 pips (E table).
- **Slippage:** 0.3 pip per side.
- **Commission:** C14, $0.14 per 0.01-lot round trip.
- **Swaps:**
  - demo points: long -0.8, short -0.4;
  - charged per weeknight with Wednesday x3, debits only;
  - the gate uses the **average of the long and short debits**, because direction is not used in the gate.
- **P&L in USD at 0.01 lot:** 1000 x (exit - entry) / exit for a long, with the sign flipped for a short.

## Gate (unconditional only: no signal is combined with a future return)
**Computed:**
- `n`: weeks with a nonzero oil signal and both fills available, 1986-2024, also split into training and validation.
  This uses only oil and the calendar.
- **RMS** of the weekly (Wednesday-to-Wednesday) USD P&L at 0.01 lot over all weeks, direction-free.
- **cost:** mean cost per trade in USD; and `cost/RMS`.
- **rho1:** lag-1 autocorrelation of the weekly USDCAD returns (unconditional).
  `N_eff = n x (1 - |rho1|) / (1 + |rho1|)`.
- `K = z(1 - 0.05/39) + 0.8416`.
- `S_req = K / sqrt(N_eff) + cost/RMS`.
- `P(stop)`: share of weeks, both directions, in which any daily noon rate shows a loss of at least $50 at 0.01 lot.

**PASS requires all of these:**
- **P1:** `S_req <= 0.150`.
- **P2:** `N_eff >= 300`.
- **P3:** `P(stop) <= 25%`.

**Deliberately NOT computed:**
- any mean return;
- any return split by the signal;
- the correlation between oil changes and later USDCAD changes;
- any P&L.

## Dollars per week on a $25k account (information only)
- Net edge at the detection limit, per trade: `MDE = K / sqrt(N_eff)` (in RMS units).
- Converted to % of notional: `MDE x RMS%`.
- `$/week` = `MDE x RMS%` x position notional, with one trade a week.
- Shown for notional = 1x, 3x and 5x a $25k account.
- **Not a forecast.** It is the smallest net edge the test could prove, in money.

## Decision
- **FAIL:** M22 is closed at the weekly horizon for good. No variants (other commodities, thresholds, holds or pairs).
- **PASS:** the replay below is allowed **only after the owner says so in chat**.

## Replay rules (frozen now; run only on owner approval after a PASS)
**Trades:**
- Every signal week: 0.01 lot USDCAD in the signal direction, entry and exit as above, with the daily-close $50 stop.
- Costs use the actual direction's swap.

**Random twin:**
- 1,000 replays with the same weeks and random directions.
- Seed 20261127.

**Win criteria, all must hold:**
- **W1:** training 1986-2009 net after costs > $0.
- **W2:** training beats the random twin (one-sided p <= 0.05).
- **W3:** validation 2010-2024, run once, net after costs > $0.
- **W4:** at least 8 of the 15 validation years are net positive.

**Also reported:**
- the monthly-P&L correlation with sealed CVM, if OPUS 1's CVM P&L file is readable read-only;
- otherwise, marked as pending.

**A WIN means:**
- Candidate only. Next comes a demo forward test or the one-time 2025+ exam, chosen by the owner beforehand.

Thresholds are not changed after any number is seen.
