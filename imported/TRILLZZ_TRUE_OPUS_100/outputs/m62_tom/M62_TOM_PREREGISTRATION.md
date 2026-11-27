# M62: equity-index turn-of-month (TOM) flow. Gate + replay rules, power-first

Date: 2026-11-27. Model: claude-opus-5-5. Sealed in `M62_TOM_SEAL_SHA256.txt` before any number in this file is
computed. The owner's request in chat, verbatim: "Use trillzz-gate on a NEW mechanism: equity-index turn-of-month
flow ... Do the registry lookup and power check FIRST using only unconditional numbers (no returns) ... Seal the rules
and win criteria before anything is computed, then show me the gate result and ask me before running any backtest."

## Registry position
- No equity-index calendar or flow mechanism exists in the shared registry. This mechanism gets the **new master ID
  M62**.
- Nearest neighbours, both distinct:
  - **M96** is FX day-of-week seasonality (closed). It covers a different market and a different calendar effect.
  - **M06** is month-end *FX* moves from equity-hedge rebalancing (blocked). It covers a different instrument and a
    different flow.
- This is test **#34** for multiple-testing purposes.

## Mechanism (plain English)
- Around the end and start of each month, salaries are paid and pension and retirement-plan contributions are
  invested. That creates predictable buying of stock indices in a short window, roughly the last trading day of the
  month through the first three trading days of the next.
- Index funds and fund managers must invest those inflows, and also tend to "window-dress" around month-end.
- **References, not read this session:**
  - Lakonishok and Smidt (1988), "Are seasonal anomalies real?";
  - Ogden (1990), on payment-date timing;
  - McConnell and Xu (2008), "Equity returns at the turn of the month", who report that most of the US equity
    premium arose in this window.
- Post-publication decay is widely reported. **Literature effect assumed: a per-window Sharpe of at most 0.25**
  (a generous upper bound).

## Data and window (frozen)
- **Data:** MetaQuotes-Demo M15 bid bars for US500, US30 and DE40, 2012-08-06 to 2024-12-31 (hashes in
  `hist_multi5_SHA256SUMS.txt`). Nothing after 2024 is read.
- **Trading days:** server dates on which the index has bars.
- **Window:**
  - **Entry:** the open of the first bar at or after **10:00 server time on the last trading day of month m**.
  - **Exit:** the open of the first bar at or after **10:00 server time on the 3rd trading day of month m+1**.
  - This is roughly the Lakonishok-Smidt [-1, +3] window, shifted to tradable times.
- **Windows counted:** months whose entry falls in 2012-09 through 2024-11. The 2024-12 window would exit in 2025, so
  it is excluded.
- **Direction:** always BUY. This is a premium, not a forecast.

## Gate (unconditional only: no window mean, no signal x return)
**Per index:**
- the number of windows N and the window **RMS** of the log return;
- the **round-trip cost** in return units, at each window's own entry price:
  - spread: US500 0.8, US30 3.0, DE40 2.0;
  - slippage: 0.25 x spread per side;
  - commission: $0;
  - **real demo swap debits** for longs, per lot per night: US500 0.31 USD, US30 2.21 USD, DE40 0.70 EUR. These are
    charged on each weekday night crossed, Friday x3, contract size 1. The cost is converted to a return fraction at
    the entry price.

**Across indices:** mean |corr| of window returns gives rho_bar; breadth = 3 / (1 + 2 x rho_bar); N_eff = N x
breadth.

**Formulas:**
- K = z(1 - 0.05/34) + 0.8416.
- MDE (Sharpe units) = K / sqrt(N_eff).
- **S_req = MDE + mean(cost / RMS).**

**Pass, all of these:**
- **P1:** S_req <= 0.15, the project per-trade ceiling.
- **P2:** S_req <= 0.25, the literature upper bound.
- **P3:** the minimum lot fits the FN25_RESEARCH risk cap with a stop of 3 x window RMS:
  - min lot 0.1 for US500 and US30, 1.0 for DE40;
  - planned risk <= $187.50.

**Decision:**
- **PASS:** a replay may be run, but **only after the owner says so in chat**.
- **FAIL:** M62 is closed on this data. A replay would then be an owner override, labelled as such.

## Replay rules (frozen now; run only on owner approval)
**Account:** FN25_RESEARCH:
- $25,000 start; $187.50 per trade; at most 4 positions; $750 total risk;
- internal stops of 3% daily and 7% overall;
- equity marked every M15 bar at the worst extreme; when a bar hits both, the stop is taken first.

**Trades:**
- Each month, BUY all 3 indices at the window entry and exit at the window exit.
- **Stop** = 3 x the trailing 24-window RMS of that index's TOM window. It uses only windows that have already ended,
  and needs at least 12. Before 12 windows exist, the index is skipped.
- **Target** = 4R. The time exit closes most trades.
- **Size** = the largest lot on the grid whose planned risk is <= $187.50, at no less than the minimum lot. If the
  minimum lot does not fit, the index is skipped.

**Costs:** as in the gate, with swaps charged nightly while each trade is held.

**Win criteria (same goalposts as S-MT2/S-MT3, scaled to the 12 full years 2013-2024). All must hold:**
- **W1:** the 7% overall stop is never hit.
- **W2:** net profit after all costs > $0.
- **W3:** at least 8 of the 12 full years (2013-2024) are net positive (two-thirds, the same proportion as 9 of 14).
- **W4:** average net profit >= 4% a year on $25,000.

**Also reported:**
- trades, win rate, carry paid, by index, by year;
- a matched "random 4-day window" benchmark: the same rules, entering on the 10th trading day of each month instead.
  This is reported but is not a pass rule.

## What a result can and cannot mean
- A replay WIN on 2012-2024 makes M62 a **candidate only**. It then needs a 6-month demo forward test or the
  one-time 2025 final exam, chosen by the owner beforehand.
- Thresholds and windows are not changed after any number is seen. A changed rule is a new test.
