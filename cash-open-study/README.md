# Reproduce the EUR/USD cash-open study

Read [PROTOCOL.md](PROTOCOL.md) for the exact predeclared event, control, cost, frequency and match-coverage rules and [RESULTS.md](RESULTS.md) for the decision. Earlier EA and event-study archives remain separate.

Run these commands from the project root with the EUR/USD MetaQuotes-Demo cache available to MT5.

~~~powershell
python -m pip install MetaTrader5 numpy tzdata
python cash-open-study/collect.py preflight
python cash-open-study/collect.py outcomes
python cash-open-study/summarize.py
~~~

The preflight reads formation and entry quotes only. It writes statuses, matches and their SHA-256 hashes. The outcome pass verifies those hashes before requesting the forward quote windows. Missing exits can break a pair, and the analyzer retains that record in paired-outcomes.csv. Each script uses development dates only. The research code submits no orders.

The calendar-opportunities and NYSE closure files contain the exchange schedule population. Data files use broker-clock epoch milliseconds in MT5 and integer EUR/USD quote points of 0.00001. The formation movement field move_points2 is in half-points, with 20 units per pip. Net P&L in the study is measured in pips with the project's per-standard-lot fee. The summary records quarter clusters, preflight versus intact matching rates, returns, excursions and the advancement decision.

The archive includes the pinned clock adapter, calendar and quarter bootstrap code. [NYSE trading hours](https://www.nyse.com/trade/hours-calendars) · [Historical MT5 ticks](https://www.mql5.com/en/docs/python_metatrader5/mt5copyticksrange_py)
