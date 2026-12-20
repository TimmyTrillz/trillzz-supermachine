# FundedNext five-pair read-only pilot

The required pairs are AUD/USD, NZD/USD, USD/JPY, USD/CHF and USD/CAD. USD/MXN is an optional separate diagnostic and its availability does not enter the gate. Use an existing authorized FundedNext MT5 session. The session observed at this checkpoint was MetaQuotes-Demo. The private intake was empty, so the broker check stopped there.

## Export checklist

1. Choose one complete ordinary weekday with all five symbols available, outside January–February and July–August 2022. Exclude this pilot day from both subsequent blocks. Confirm the exact FundedNext server, account product/type and USD deposit currency. Record the server’s local clock, UTC offset and applicable DST on that date and separately confirm whether the CSV displays UTC or server-local time. Save that evidence and the symbol names shown in the export dialog, with account identifiers redacted, as `account-and-clock.pdf`.
2. In **Market Watch → Symbols → Ticks**, choose each exact symbol, including suffix, then choose **All ticks**, **Request**, and **Export**. Request the same **05:08–15:35 UTC** interval for all five, translated using the verified clock basis. That interval includes all five-minute warm-up marks and exit grace for **07:10–09:10**, **10:20–12:20** and **13:30–15:30 UTC**. Keep the original date and millisecond time, bid, ask, flags, and row order, including blank cells and equal timestamps. Record any truncation or missing history. Save the original CSVs as `AUDUSD.csv`, `NZDUSD.csv`, `USDJPY.csv`, `USDCHF.csv` and `USDCAD.csv`. [MT5 tick history export](https://www.metatrader5.com/en/terminal/help/trading/market_watch#history)
3. Capture the complete Specification for all five exact symbols in `contract-specifications.pdf`. Include contract size and currencies, minimum/maximum lot and step, tick size/value, trade access for both sides, stop distance, initial margin terms, and quote and trade sessions effective on the pilot day. Record UTC session intervals in the manifest and split any interval crossing UTC midnight at the day boundary. Supply the broker-derived conservative USD margin per lot for the pilot range under the existing account terms. [MT5 symbol specifications](https://www.metatrader5.com/en/terminal/help/trading/market_watch#specification)
4. Put the dated account commission schedule, long/short swap or swap-free fees, cutoff and multipliers in `cost-schedule.pdf`. Existing redacted deal records can supply account-specific evidence. Convert charges conservatively to USD per lot using timestamped terms. Transcribe the larger per-side commission as a nonnegative USD charge. Record any rollover debit applicable on the pilot UTC date, with the larger nonnegative debit when terms vary. Carry credits as zero for the planned reserve. An empty rollover list is appropriate only when the source confirms no financing debit in the exported period.
5. Save a private `pilot.json` as described below. Use `Get-FileHash -Algorithm SHA256 -LiteralPath <file>` to record each CSV digest. Attach no passwords or account numbers. Keep the intake and resulting JSON outside the public repository.

The manifest has `pilot_date_utc` as YYYY-MM-DD, `server` and `account_type` copied exactly, `currency` set to `USD`, `csv_timestamp_basis` set to `UTC` or `server`, and `server_utc_offset_minutes` as a signed integer for that date. The `symbols` object has exactly the keys `AUDUSD`, `NZDUSD`, `USDJPY`, `USDCHF` and `USDCAD`. For each symbol use these fields.

| Field | Transcription |
| --- | --- |
| `exact_symbol`, `export_server`, `csv_sha256` | Exact export symbol, matching server, original CSV digest |
| `contract_size`, `min_lot`, `max_lot`, `lot_step`, `tick_size` | Broker values as decimal strings |
| `minimum_stop_distance_price` | Stop distance in price units, multiplying points by point size |
| `allowed_sides` | Broker permissions as `["buy","sell"]`, one side, or an empty list when new trades are prohibited |
| `margin_usd_per_lot_upper_bound` | Conservative broker-based margin in USD per lot |
| `commission_usd_per_lot_per_side` | Documented USD debit per lot per side |
| `quote_sessions_utc`, `trade_sessions_utc` | UTC intervals as arrays of `["HH:MM:SS","HH:MM:SS"]`; use `23:59:59.999` for the end of the UTC pilot day |
| `financing_debits` | Array of objects with `utc` as `HH:MM:SS`, `buy_debit_usd_per_lot` and `sell_debit_usd_per_lot` as decimal strings |

## Offline validation command

```powershell
python supermachine_broker_pilot.py "$intake" > "$intake/pilot-validation.json"
```

Run from the repository root with the private intake directory in `$intake`. Exit code 2 means missing evidence, invalid input, or a schedule with no admissible pair in at least one window. The validator checks CSV linkage, whole-date UTC conversion, millisecond order including ties, fresh bid/ask updates, warm-up marks, sessions, scheduled entry/exit, and gaps over 60 seconds. It reports both stressed minimum-lot sides at the permissible quote, including adverse USD conversion and stop, commission, financing and margin reserves. It uses the existing $1,000 notional, $12.50 planned-loss, $100 modeled free-margin and gap-reserve settings. Unsupported positions are reported per pair and window. A successful command makes the pilot ready for source review. Review the PDFs against the transcribed values, including the exact broker and trade permissions, before treating any pair/window as verified. The command does not authenticate broker evidence or test execution.

After source verification, lock two fresh non-overlapping blocks of 44 scheduled broker weekdays using metadata before looking at price outcomes. Exclude the pilot, earlier research dates and both sealed periods. Recompute timely one-position capacity with the documented grid, quote-side conversion, fees and financing, and the registered joint stress, using only the five pairs above. The $400 capacity hurdle and 30 executable-opportunity gate must both clear in both blocks. Any opportunity pass before P&L is an admission-only evaluation with frozen priority and the existing pending-exit rules. Only then implement the scored replay of the frozen sign-transition rule and run it once against its registered matched controls, subject to its first-block gate. No strategy P&L is generated by the pilot. The account’s $50 daily pause, $4,850 floor and one-position limit remain in force for subsequent research.
