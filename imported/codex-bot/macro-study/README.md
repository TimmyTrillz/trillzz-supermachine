# Reproduce the Employment Situation study

The earlier EA and event-study archives remain separate. The protocol, official dated fixture, existing news fixture and MT5 clock adapter are pinned. The collector never queries outside the development window and only reads native historical ticks and the EUR/USD contract.

From the repository root with the MetaQuotes-Demo history available:

~~~powershell
python -m pip install MetaTrader5 numpy tzdata
python macro-study/collect.py
python macro-study/summarize.py
~~~

- bls-releases.csv contains the publication dates and linked primary-source calendars. All times use New York civil time, including US daylight-saving transitions.
- artifacts/observations.csv contains one row per cost scenario and development weekday. It records reasons for exclusions or the early move, entry and exit quote, costs and excursions. Quote prices are integer points of 0.00001. Entry and exit milliseconds use the broker wall-clock epoch convention.
- artifacts/matched-pairs.csv and unmatched-releases.csv identify matches and unmatched eligible releases. The summary records all eligible and matched estimates, calendar-year breakdowns, quarter bootstrap intervals and decisions.
- The package contains the original proxy calendar, clock adapter and quarter bootstrap dependency. It does not need the earlier compiled EAs to reproduce this event study.

[Results](RESULTS.md) · [Frozen rules](PROTOCOL.md) · [Next prompt](NEXT-PROMPT.md)
