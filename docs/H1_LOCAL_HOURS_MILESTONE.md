# H1 local-hours development milestone

**Verdict: blocked before market replay.** Neither historical profitability nor a path to the $400 target was measured.

## Acquisition

The Issue #7 API returned 403 and the issue web route returned 404. The milestone followed the requirements supplied in chat. The EV Trading Labs root, data page and www data route all failed at the network proxy with CONNECT 403. The private workspace contains the original October 2026 MetaTrader ticks and an EV archive with exactly four AUDUSD D1 files for 2017–2020. There is no EV H1 archive covering those years. No alternate market prices, aggregated D1 placeholders or reserved data were used. [Access transcript](../evidence/h1-source-access.txt)

## Frozen hypothesis

The [preregistration](../research/h1_local_hours_preregistration.json) was committed at `296f173` before any H1 outcomes. It tests weekday local-currency depreciation during the first three hours from 09:00 local time in Sydney, Tokyo and Zurich. This is a time-of-day order-flow hypothesis, based on the literature's local-session effect. The exact three-hour adaptation, direction versus USD and attainable subsequent performance are unverified. Rules use a forecast fixed by geography and clock, with no price breakout, shock trigger, or calendar-month selection. [Breedon and Ranaldo, Intraday Patterns in FX Returns and Order Flow](https://ideas.repec.org/a/wly/jmoncb/v45y2013i5p953-965.html)

The runner pins the archive, clock/currency terms files and preregistration by hash. It checks all 12 H1 source members against separately supplied expected UTC opens and refuses a missing held bar. It schedules from completed source-calendar information and uses bid/ask opening, closing, and sampled adverse extrema. Hourly data cannot establish an exact stop or order-time quote sequence. Filled stop times are recorded as the end of the stop hour, and same-hour reuse of risk is prohibited. Costs consist of observed Bid/Ask plus the scenario's fixed adverse price slippage and documented commission. Windows crossing the documented risk reset are excluded. A venue with financing outside that boundary requires additional evidence before interpreting these as complete costs.

The approved $1,000 notional cap, $12.50 and 0.25% per-trade caps, $50 daily protection and $4,850 equity floor remain in force. USD-base positions use a 1,000 USD notional and side-specific conversion from quote currency. AUDUSD uses opening USD notional. One position is permitted across the three pairs. The simulation uses the existing durable loss account to book actual modeled losses and halt after a breach. Hourly extremes and a modeled gap can lead to losses greater than the reserve. Output would include trade ledgers, expectancy, profit factor, win rate, USD closed-equity drawdown, annual results, exposure rejections and target-before-floor order. Separate adverse/stress and sign-reversed scenarios use the same frozen rule.

## Inputs needed to run

1. Supply an authorized EV Trading Labs ZIP containing AUDUSD, USDJPY and USDCHF H1 Bid/Ask for each of 2017–2020. Preserve the original file and give its SHA-256 and attribution terms. The loader expects the same ZIP/JSON-gzip convention as the previous EV export, with `SYMBOL/H1/YYYY.json.gz` paths, a vendor manifest, epoch-hour timestamps and separate Bid/Ask OHLC fields. Actual H1 schema is still unobserved.
2. Supply documented source timestamp semantics and coverage. The runner's clock adapter expects JSON with `source` set to `EV Trading Labs`, `timestamp_convention` set to `UTC hour open`, a `provenance` reference and `expected_hours`, a map from symbol to chronological epoch-second opening times. Derive those hours from independently supported source calendar and clock evidence. Do not assume timestamps mean UTC opens from epoch encoding alone.
3. Supply archived venue terms for the USD account, including commissions, AUD/JPY/CHF lot eligibility, margin and broker risk-day reset. The normalized terms JSON has `account_currency`, `provenance`, `risk_timezone`, `reset_local` and per-symbol maps `minimum_base_units`, `margin_usd_per_1000`, and `round_trip_commission_usd_per_1000`. Hash and review the normalized files. Their hashes identify the inputs; they do not authenticate their provenance. Demo evidence remains provisional for funded conditions.

```bash
python -B -m research.h1_local_hours "$H1_ZIP" "$ZIP_SHA" "$CALENDAR" "$CALENDAR_SHA" "$TERMS" "$TERMS_SHA"
TRILLZZ_EV_D1="$EV_ZIP" TRILLZZ_AUDUSD_ORIGINAL="$ORIGINAL" python -B -m unittest discover -s tests -v
sha256sum -c evidence/h1-local-hours-sha256.txt
```

Clock selection, sizing conversion, stop-through scenarios, and refusal to accept a D1 archive were exercised in software tests. No H1 trades, P/L, drawdown, expectancy, profit factor, win rates or annual stability metrics exist for this hypothesis. The $400 target cannot be evaluated from these tests. Existing historical reports and sealed evaluation years were preserved. No account activity, purchases, deployment or merge occurred.
