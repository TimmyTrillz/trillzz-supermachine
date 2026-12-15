# B31 result: same-day reversion on scheduled-news-free days (prereg sha e5b9382e, code fx31.py). NO-GO.
FX7, 2010-01..2023-03 (ForexFactory High events), fade the first 08:00-15:45 UTC close >= k x ATR from the 07:00 open,
target the 07:00 open, stop 0.4 ATR, exit 19:45 UTC. fx_costs v3 via rp.py, $37.50.
| variant | D n | D R | D t | V n | V R | V t | V yrs+ | stress V R |
|---|---|---|---|---|---|---|---|---|
| quiet k0.5 | 1196 | -0.059 | -2.86 | 1997 | -0.112 | -6.74 | 0/7 | -0.147 |
| quiet k0.8 | 344 | +0.009 | +0.22 | 653 | -0.147 | -4.87 | 1/7 | -0.181 |
| news k0.5 (control) | 4515 | -0.099 | -8.47 | 3210 | -0.093 | -6.47 | 1/7 | -0.126 |
| news k0.8 (control) | 1705 | -0.082 | -4.08 | 1256 | -0.123 | -5.12 | 1/7 | -0.161 |
Quiet days are not better than news days in V. Intraday extensions do not revert on either kind of day; the fade loses after cost.
Bug caught before the verdict: Ctx.days in families2 starts at its import-time T0 (2015), so the first run silently dropped
2010-14; fixed by an explicit 2010-2023 business-day range (no rule change). Other B FX scripts (fx16-fx30, ml21) use their
own day ranges or event lists, so they are not affected.
