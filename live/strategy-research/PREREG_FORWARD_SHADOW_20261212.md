# Forward shadow test pre-registration (2026-12-12) — NO ORDERS
Purpose: collect genuinely new out-of-sample evidence for the best near-misses, because backtest windows lack power and
the 2025-26 holdout may not be used to judge ideas that already failed validation (CLAUDE.md).
Rules are frozen here; nothing about them may change after the forward start.
Forward start: first daily bar dated 2026-12-14 or later. Signals are evaluated only on bars from that date. Prices from
2025-01-01..2026-12-13 are read ONLY as indicator warm-up; no P&L or statistic over that window is ever computed or viewed.
Data: free daily OHLCV refreshed from the owner's laptop (Binance public klines for crypto; a free daily equity source
for US stocks). These are not FundedNext prices; costs as batch 11 (stocks) and batch 6 (crypto) are applied.
Candidates (exact parameters from the ledgers):
- FWD-A1 (lane A, batch 13 near-miss): US13 long Donchian breakout N=100; initial stop 3 x ATR20; chandelier trail 3 x ATR20;
  max hold 250 days; max 2 open; $37.50 risk; stocks need notional <= $2,500.
- FWD-A2 (lane A, batch 6/11 near-miss): CRYPTO4 (BTC ETH XRP LTC) long Donchian N=100, initial 3 x ATR20, trail 3 x ATR20,
  max 2 open, $37.50, 0.01-coin minimum, notional <= $1,250.
- FWD-B1 (lane B's PEAD lead, tracked here for B): US13 gap > 1.5 x ATR20 with volume > 3 x 50-day median, follow, hold 10
  days, stop 2 x ATR20, max 2 open, $37.50.
Scoring: every hypothetical trade is appended to shared/forward/FORWARD_LEDGER.csv with signal date, entry, exit, R.
Report per candidate: trades, mean R, t, and shared/challenge_sim.py pass/breach odds. Decision gate (fixed now): a candidate
is "forward-confirmed" only after >= 30 forward trades with mean net R > 0 and t >= 1.5, and is still not permission to trade
(demo parity and owner approval required).
