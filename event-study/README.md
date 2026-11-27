# Reproduce the event study

The protocol and inputs were hashed before quote collection. Earlier V1–V4 code and archives are unchanged. This is an event-path study, with no orders, account sizing, stops or EA. The instrument scope and dates are fixed in the collector, which calls only historical reads and contract lookup.

From the project root, with the MetaQuotes-Demo cache available in MT5:

~~~powershell
python -m pip install MetaTrader5 numpy tzdata
python event-study/collect.py
python event-study/analyze.py
~~~

The collector records every eligible event and control candidate and all three quote-based paths in artifacts/candidates.csv. In that file, price fields ending in points are in units of 0.00001, server timestamps are in the terminal's broker-clock epoch convention, and London minute counts from local midnight. The candidate file includes the entry and exit bid/ask, signed midpoint and executable returns, commission, stress costs and excursions. The analyzer produces artifacts/matched-horizons.csv, artifacts/unmatched-events.csv and artifacts/summary.json with all horizons by year and session and the cluster intervals. The collection log records tick counts and missing horizon cases.

The archived package includes the frozen clock adapter and calendar. Read [RESULTS.md](RESULTS.md) for the decision, [PROTOCOL.md](PROTOCOL.md) for the gates and [NEXT-PROMPT.md](NEXT-PROMPT.md) for the next research step.
