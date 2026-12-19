# Future platform adapters

Both adapters are read-only input boundaries. They emit the quote timestamp and bid/ask, a hashed symbol specification, account currency, free margin, and reconciled provider-day equity into the offline interfaces. Missing or ambiguous fields block sizing. FX conversion rates must carry direction, timestamps and source evidence. Neither adapter has an order interface.

| Interface | MT4 | MT5 |
|---|---|---|
| Quote | Read the current symbol quote and server time, preserving source precision and event order | Read the native tick record, preserving millisecond time and observed order |
| Symbol specification | Capture contract size, tick size, lot minimum/step/maximum, margin and currency metadata available from the broker export | Capture symbol properties and reconcile account-currency profit and margin against native calculators in a future approved offline tester |
| Account state | Reconcile ticket-level exposure and opening equity at the broker reset | Reconcile position/deal history for the actual netting or hedging mode and broker reset |
| Acceptance | Native MT4 compiler transcript and parity with the Python reference | Native MT5 compiler transcript and parity with the Python reference |

Keep native implementations separate. Preserve open exposure across rollover, reconcile after restart and block new reservations when the provider day or exposure is uncertain. Each future instance has one account boundary. Shared signal broadcasting and account mirroring are excluded.
