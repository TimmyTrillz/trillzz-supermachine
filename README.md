# StellarLiteORB v1

MT5 research implementation of the original EUR/USD London opening-range brief. The strategy rules were fixed before examining the results. See [RESULTS.md](RESULTS.md) for the backtest verdict. Use the Strategy Tester first. The supplied preset keeps account orders disabled.

## Frozen brief

- EUR/USD only, one entry per London trading day. Build the 08:00–08:30 London opening range from the two completed M15 bid bars. Accept a range from 8 to 30 pips.
- Evaluate M15 closes from 08:45 through 10:30 London time. The prior close must be at or inside the relevant range boundary. The new close must cross the boundary by at least 0.5 pip. Enter on a qualifying quote in the first 30 seconds with at most 1.2 pips of spread and at most 1.5 pips of distance from the signal close.
- Place a stop one pip beyond the opposite side of the signal candle. Accept 6 to 25 pips of stop distance. Set the take-profit at twice the fill-to-stop distance. Exit at noon London time, a scheduled news embargo, or an internal emergency stop if protection has not already closed the trade.
- Use 0.25% of approved allocation per trade, a 0.75% internal daily stop and a 5% internal account floor. Account-day accounting uses broker server time. Require one position at a time and a broker-side stop on entry.
- Use a 15-minute embargo either side of high-impact EUR and USD news. The historical proxy fixture is restricted to its declared coverage. A missing or stale calendar blocks terminal entries.
- Apply the $400 Phase 1 and $200 Phase 2 targets on separate $5,000 balances. Count distinct server dates with actual fills. Pause for dashboard confirmation once target and compliance checks appear to be met.

## Files and reproduction

- 'StellarLiteORB.mq5' is the source. 'StellarLiteORB.ex5' is the compiled build. 'StellarLiteORB.set' is the default safe preset.
- Copy the compiled EA to the MT5 data folder's MQL5/Experts and the research fixture 'artifacts/stellar-news.csv' to MQL5/Files. Use EURUSD, M15 and **Every tick based on real ticks**. The historical run used MetaQuotes-Demo and USD 5,000. Use the matching test INI from this workspace.
- 'native-filtered.ini' emits the full trade opportunity stream in Study mode. 'native-stress.ini' uses a 50% wider assumed spread for entry eligibility and a larger sizing reserve. 'native-phase1.ini' and 'native-phase2.ini' verify the separate EA account modes on a fixed start date. The optional unfiltered comparison used the earlier $7 round-trip assumption.
- Before repeating a test, choose a new AuditFile input. The EA appends to files in MetaTrader's Common/Files directory. Direct tests apply a tester-only $14 per-lot debit to the modeled risk ledger. Use this override only when the terminal group itself charges EUR/USD zero commission. The native HTML balance is the tester account balance before the EA's virtual experiment fee. The JSON and replay audit are the cost-adjusted evidence.
- To regenerate results from the audit, run the commands below with Python 3.10 or later. The current artifact files include the existing outputs and the original audit streams.

~~~powershell
python analyze_replay.py artifacts/stellar-filtered-audit.csv --start 2025-01-01 --end 2026-11-01 --output artifacts/filtered-2025-2026.json
python analyze_replay.py artifacts/stellar-filtered-audit.csv --start 2023-01-02 --end 2026-11-01 --output artifacts/filtered-2023-2026.json
python analyze_replay.py artifacts/stellar-stress-audit.csv --start 2025-01-01 --end 2026-11-01 --stress --output artifacts/stress-2025-2026.json
python analyze_replay.py artifacts/stellar-stress-audit.csv --start 2025-01-01 --end 2026-11-01 --stress --fill-outages --output artifacts/stress-outages-2025-2026.json
python analyze_replay.py artifacts/stellar-filtered-7usd-audit.csv --start 2025-01-01 --end 2026-11-01 --commission 7 --output artifacts/filtered-7usd-2025-2026.json
~~~

## Early target screen for new offline research

Feed the new candidate's frozen development fills into `artifacts/phase1_target_gate.py` before running stressed scoring or the matched benchmark. Measure each booked trade's signed entry-to-exit midpoint move at the frozen fill timestamps, using its booked size and a causal USD conversion if needed. Use the original weekday count in each development block, including weekdays without trades.

Run `python -B artifacts/phase1_target_gate.py path/to/midpoint-ledger.json` with a `development_blocks` object keyed by block name. Each block supplies `weekdays` and a `midpoint_pnl_usd` array with one amount per booked trade. The command reports the slower block, projected trades in 180 weekdays, the $400 hurdle per trade, and both blocks' midpoint expectancy. Exit status `0` permits stressed scoring and `2` blocks it. In Python, use `run_screened_research` with a callback that runs the stressed and matched-benchmark stage only after the gate passes. Supply development data only.

## Model and limits

The baseline uses historical bid and ask fills and models $14 per lot round trip, based on FundedNext's published $7 per-side rate. The $7 round-trip sensitivity gives a lower-cost comparison. The data reflects MetaQuotes-Demo spreads and fills. The economic calendar uses retrospective TradingView high-impact timestamps as a proxy. It has not been reconciled to the FundedNext event list or to the calendar as it appeared on each historical day. The stress scenario adds an estimated spread cost and 0.5 pip adverse slippage per side to a separate native run with the tighter effective spread gate. It does not recalculate the actual quote path or stop crossings under widened spreads.

Challenge simulations replay up to 180 successive weekdays including market holidays. Historical starts overlap and should not be treated as independent probability estimates. The block bootstrap is a sensitivity check. The standalone Phase 2 screen starts Phase 2 independently at each date. Conditional Phase 2 starts only after an observed Phase 1 completion, with a fresh ledger and the remaining time window. Runs exceeding the horizon are unfinished. The challenge simulator also recognizes the published 30-calendar-day inactivity rule.

The funded model starts independently with $5,000 and uses 130 successive weekdays, an 80% share and an assumed 10-weekday standard payout cycle. It models withdrawals of eligible profit with no transfer fee or minimum payment amount and leaves the firm floor static. Actual eligibility, deductions, calendar treatment and approval come from FundedNext. The scale-up screen is an approximation of the first review. It requires $500 in accumulated trading growth after four calendar months, at least two modeled payouts and a profitable final cycle. The EA does not request payouts or scale-ups.

## Operator notes

The bundled calendar is historical. To test an active demo, first supply and validate a forward event file. The first CSV line contains UTC coverage start and end in YYYY.MM.DD HH:MM:SS format, separated by a comma. Each later line is one event timestamp in UTC. The verified live schedule needs FundedNext's relevant EUR and USD events. Use a fresh file covering the full trading session and confirm the broker's GMT offset and daylight-saving transition convention.

An account must be explicitly authorized in EA inputs with its exact login, dashboard loss floor, and phase activation timestamp in server time before any terminal orders can be enabled. When FundedNext issues a separate account or approves a scale-up, verify the new allocation and loss floor directly on the dashboard. Current EA rules prohibit this mode at allocations of $50,000 and above. FundedNext also prohibits challenge-specific pass bots and can review automated strategies. Confirm eligibility before any deployment.

The trading inputs, costs, and original acceptance gates are recorded here for the next iteration. The gates were at least 100 held-out trades, positive baseline and stress expectancy, baseline profit factor of at least 1.20, at least 60% joint completion and no more than 5% firm breaches in 180 trading days. Demo requirements were at least 30 trading days and 20 entries with reconciled risk and order handling. No funded deployment or forward-demo validation took place.

- [FundedNext Stellar Lite rules](https://help.fundednext.com/en/articles/17253939-stellar-lite-account)
- [FundedNext instruments and charges](https://fundednext.com/general-rules/cfds/symbols-and-conditions)
- [FundedNext EA rules](https://help.fundednext.com/en/articles/8020763-is-ea-allowed-in-fundednext)
- [FundedNext Scale-Up plan](https://help.fundednext.com/en/articles/8019659-does-fundednext-offer-a-scale-up-plan)
- [TradingView economic calendar](https://www.tradingview.com/economic-calendar/)
