# Search B batch 12: US stock pairs, mean reversion of the spread (pre-registered 2026-12-12, before any result)
Pairs fixed by economic linkage (same industry), all FundedNext-listed: AMD/NVDA, AMD/INTC, NVDA/INTC, MSFT/AAPL,
GOOG/MSFT, AMZN/GOOG, AAPL/GOOG, KO/NKE. Plus a pooled unit of all 8 (one strategy).
Method = batch 5 (pairs5.py): hourly log-price spread a - beta*b, rolling beta/mean/sd over L trading days (L 5, 20;
~7 cash hours per day), enter at |z| >= z0 (2.0, 2.5, 3.0), exit at z crossing zx (0, 0.5) or after hold days (1, 5) or
stop at |z| >= z0 + 1.5. Decisions only on hourly bars 15:00-19:00 UTC (inside the NY cash session all year); fills at
the next M15 open. Leg notionals matched with integer share ratios; both legs costed: spread 0.05% (stress 0.10%),
commission 0.004%/side, slippage 0.03%/side, swaps -8% long / -3% short per year. $37.50 basis.
24 variants per pair x 9 units = 216. D 2015-2021, V 2022-2024; selection rules as batch 8 (BH q 0.10 over D-passers,
>= 2 of 3 V years, stress positive, neighbours >= 60%). Out-of-universe V1 stocks are not used here.

## Amendment 1 (12:20 UTC, after seeing trade counts and feasibility only, before using it to select)
The rolling hourly beta is unstable for stocks (beta near 0 makes the share ratio explode): 70% of signals were
size-infeasible. Re-run with beta fixed at 1 (dollar-neutral log spread, the textbook stock-pairs hedge); everything else
unchanged. Both runs are reported; only the amended run can select.
