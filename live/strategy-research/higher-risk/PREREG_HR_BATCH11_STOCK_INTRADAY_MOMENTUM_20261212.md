# Search B batch 11: cross-sectional intraday stock momentum (pre-registered 2026-12-12, before running it)
Motivation (seen data): batch 10 K2 (buy US13 intraday losers / short winners at 1-3 h after the open, exit at the close)
lost heavily in D (t down to -6) and V, and batch 8/9 gap-day breakouts in the gap direction made money. Both say US
stock moves during the day tend to continue, not reverse. Because this hypothesis was formed after seeing US13 2015-24,
US13 is the SELECTION set only; qualification uses the out-of-universe MetaQuotes US stock export (V1, as in batch 9).
Rule K3: at h hours after the cash open (h 1, 2, 3), rank stocks by return since prior cash close in ATR14 units; buy
the n strongest and short the n weakest (n 1, 2), or only the long leg; stop 0.5 ATR; exit at the cash close.
12 variants. Costs: spread 0.05% (stress 0.10%), commission 0.004%/side, slippage 0.03%/side, $5k notional cap,
$37.50 basis. Ranking universe = the symbols in the tested set (US13 for selection; V1 stocks for validation, ranked
among themselves).
Pass on V1 (2015-2024): mean R > 0 under base and stress, t >= 2 after BH q 0.10 over 12, >= 6/10 years positive,
one-bar-late entry positive. Then sealed 2025-26 once, and challenge sim restricted to FundedNext-listed stocks.
