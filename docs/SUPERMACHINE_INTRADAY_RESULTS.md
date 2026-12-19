# SUPERMACHINE intraday opportunity results

**NO-GO.** The [two intraday strategies](SUPERMACHINE_INTRADAY_REGISTRATION.md) and the [quote-pressure fallback](SUPERMACHINE_QUOTE_PRESSURE_REGISTRATION.md) were registered before evaluation. All results below use the same October–November 2021 interval on original HistData bid/ask and the same modeled stress costs. The weekend benchmark comes from the saved frozen ledger. It was not rerun or tuned. January–February 2022 remains unopened for this batch.

| Strategy | Fills | Fills/week | Stressed net/fill | Stressed net/week | Median favorable net/fill | Favorable capacity over 252 weekdays |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| US cash-open persistence | 8 | 0.93 | −$2.31 | −$2.15 | $0.79 | $36.86 |
| Session anchor reversion | 14 | 1.63 | −$1.90 | −$3.09 | $0.94 | $77.49 |
| Quote-side pressure | 59 | 6.86 | −$0.27 | −$1.85 | $0.23 | $79.30 |

Frequency counts filled, completed positions after the existing router and risk checks. For comparison, $400 over 252 weekdays is $7.94/week. At $2.64 net per fill, that requires 3.01 fills/week. Quote-side pressure had more than that many fills, but with its observed frequency it needed $1.16 net per fill. Its measured net per fill was negative and its median favorable liquidation mark was only $0.23. The other two candidates fell short on both paid-off movement and frequency.

| Rank | Strategy | Stressed net | Worst floating drawdown | Stop gaps | Worst net on a gapped stop | Peak realized progress | Time to peak from first fill |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | Frozen weekend premium | +$23.76 | $16.32 | 2 | −$6.24 | $26.73 | 52.0 days |
| 2 | Cash | $0.00 | $0.00 | 0 | — | $0.00 | — |
| 3 | Quote-side pressure | −$15.91 | $25.16 | 1 | −$2.71 | $5.66 | 13.2 days |
| 4 | US cash-open persistence | −$18.46 | $20.88 | 2 | −$5.08 | $0.00 | Never above start |
| 5 | Session anchor reversion | −$26.56 | $26.56 | 9 | −$3.30 | $0.00 | Never above start |

There were no observed daily guard or equity floor breaches. A repeat of the first two screens using the final executable-notional guard reproduced trade counts, stress net, peak and floating drawdown. An independent arithmetic check repriced the 81 new filled trades and nine saved weekend trades and verified the $1,000 cap, including quote-time USD conversion and adverse entry slippage for AUD/USD and NZD/USD. All 90 offline tests passed.

No new candidate beat cash. No blend or full comparison was admitted, and the CLI refused both attempts to advance a failing screen. FundedNext grid, execution and financing remain unverified. No Phase 2 was run. Original market data and full ledgers stay local.

## Commands

Use Python 3.11 or later with IANA time-zone data. `$work` is the local directory with the original HistData ZIPs and the existing `five-year/base.json` replay settings. The development comparison uses the already saved `supermachine-weekend-screen.json` without replaying it.

```powershell
python supermachine_intraday.py "$work" > supermachine-intraday-final.json
python supermachine_intraday.py "$work" --pressure > supermachine-pressure-screen.json
python -m unittest discover -s tests
```

A post-screen comparison requires a qualifying saved result passed via `--screen-file`. Use the matching `--pressure` flag for the quote-side screen. Both measured screens failed before loading comparison dates.
