# TRZ paper EA shell (thread A, 2026-12-12)
Paper-only multi-strategy shell for FundedNext Stellar Lite $5K research. Places NO orders (grep for OrderSend/CTrade is
empty by design) and refuses to start if Algo Trading is on.
- Include/TRZ/RiskEngine.mqh: port of shared/risk_engine/risk_engine.py (tested in Python: test_risk_engine.py).
  Server-midnight reset uses TimeTradeServer(); daily loss is net from the day's starting balance, incl. floating.
- Include/TRZ/Strategy.mqh: plug-in interface (Name, Timeframe, Symbols, OnBar -> signals). CTRZWiringTest is a
  disabled-by-default SMA cross used only to test the plumbing; it is not a strategy.
- Include/TRZ/PaperBroker.mqh: simulated fills at bid/ask (+slippage), commission $7/lot/side, stop/target per tick,
  time exits per bar, CSV log in MQL5\Files\TRZ_PAPER\paper_log.csv.
- Experts/TRZ_PaperShell.mq5: wires modules -> risk engine -> paper broker; keep-alive paper trade when 50 days pass
  without a trade; state saved to TRZ_PAPER\state.csv so restarts keep balance/day/positions.
Limits default to $25/trade, 2 open, $75 open risk, $40 daily buffer, $50 floor buffer, kill at $180 day loss.
Search D supplies the allocation/sizing spec; all values are inputs.
Status: NOT yet compiled. Next: compile with MetaEditor on the laptop (no terminal start), then a Strategy Tester run.
