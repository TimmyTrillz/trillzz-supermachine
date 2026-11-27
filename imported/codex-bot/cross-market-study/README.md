# Reproduce this preflight

From the project root with EUR/USD and US500 history available in MetaQuotes-Demo:

~~~powershell
python -m pip install MetaTrader5 numpy tzdata
python cross-market-study/collect.py preflight
~~~

The preflight uses the archived NYSE calendar and clock adapter, and checks pinned protocol and dependency hashes. It scans formation and entry data only and preserves the November 2026 boundary. It restores the prior Market Watch selection if it had to select US500. It never sends orders.

- Coverage audit contains independently measured quote endpoints, broker epoch timestamps, timestamp skew, tick counts and the median quoted index spread.
- Native clock audit stores bar timestamps for the fixed target dates, including out-of-request rows where they occurred, so the reader can distinguish a successful anchor check from an ambiguous terminal response.
- The preflight file records the classified event/control rows and their eligibility status. The frozen match file and manifest store the precise pairs and their hashes.
- The outcome command and analyzer are included for reproducibility. This preflight's failed gates cause them to return before reading any outcome quotes or computing returns.

See [Results](RESULTS.md) and [Frozen protocol](PROTOCOL.md).
