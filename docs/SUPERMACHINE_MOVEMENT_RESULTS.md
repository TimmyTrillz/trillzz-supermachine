# SUPERMACHINE movement and cross-rate findings

**NO-GO for the tested signal.** The [movement screen](SUPERMACHINE_MOVEMENT_CEILING.md) used 43 weekdays in October–November 2021 and 12,997,749 positive-spread quotes. It certified 774 pair-windows across six eligible pairs. At the modeled minimum lot, the largest entry-notional envelope was $1,000 and the most conservative planned risk bound was $4.48 with the specified 40-basis-point stop. The source is HistData, so the lot grid, execution costs, and account settings remain unverified for FundedNext.

| Non-overlapping UTC window | Optimistic stressed ceiling/week | Optimistic ceiling over 252 weekdays |
| --- | ---: | ---: |
| 07:10–10:10 | $19.52 | $983.87 |
| 10:10–15:10 | $37.62 | $1,896.01 |
| 15:10–19:10 | $28.29 | $1,425.58 |

Each row grants one pair and one position per window, a hindsight-best ordered price move, round-trip modeled spread, slippage and commission, favorable USD conversion, and no adverse stop-out or latency. All three ceilings exceed the $7.94 weekly hurdle under those deliberately favorable assumptions. These are bounds on the observed opportunity, not trading returns.

## Separate causal development

The [direct cross-rate registration](SUPERMACHINE_TRIANGLE_REGISTRATION.md) was committed before acquiring the separate CAD/JPY quotes. The strategy compares a direct FX leg's executable bid/ask with its two-leg synthetic bid/ask. The decision uses quotes available strictly before the cutoff. It excludes simultaneous hedging and uses the existing one-position account only for any eligible USD leg.

In March–April 2022 the router received zero qualifying orders on 44 scheduled weekdays. Only 76 of 220 decision slots had all required quotes within two seconds, including the comparison marks two minutes earlier. Even then, the best separation was negative at −0.372 basis points, so the synthetic and direct executable sides never separated. The rule required +2 basis points. Coverage reduced the opportunity count, and the required executable separation failed on every synchronized snapshot.

| Actual fills/week | Gross move | Stressed execution costs | Stressed net | Floating drawdown | Gap losses | Progress toward $400 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.00 | $0.00 | $0.00 | $0.00 | $0.00 | $0.00 | $0.00 |

The $5,000 ledger stayed flat. There was no time-to-profit peak or realized gross edge to estimate. The prior pullback and weekday inventory ledgers remain separate. January–February 2022 was not accessed, and no blend, Phase 2, merge, or live order was run.

## Exact commands

Use Python 3.11 or later with IANA time zone data. Point `$work` to the archive tree with `five-year/base.json` and the original HistData archives. Put the March and April CAD/JPY Generic ASCII tick ZIPs under `$work/triangle`, named `histdata-cadjpy-202203.zip` and `histdata-cadjpy-202204.zip`. Keep the output and raw archives private. The evidence manifest records the source archive hashes.

```powershell
python supermachine_ceiling.py "$work" > supermachine-movement-ceiling.json
python supermachine_triangle.py "$work" > supermachine-triangle-ledger.json
python -m unittest discover -s tests
```
