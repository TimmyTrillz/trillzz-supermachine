# SUPERMACHINE portfolio research results

This work follows the four repaired replay findings in `1ecba02`. The [single-slot registration](SUPERMACHINE_PORTFOLIO_REGISTRATION.md) and the [follow-up channel registration](SUPERMACHINE_CHANNEL_REGISTRATION.md) were committed before their respective screens. The tests use original HistData bid/ask archives, not FundedNext data. Pricing uses the existing illustrative USD lot grid and the frozen transaction-cost schedule.

| Development screen | Signals | Idealized 252-weekday movement at modeled size | Advance |
| --- | ---: | ---: | --- |
| Broad USD continuation | 5 | $60.24 | No |
| Isolated USD dislocation | 5 | $38.98 | No |
| Standing multi-session reversal | 15 | $302.43 | No |
| Multi-session channel extension | 21 | $1,425.02 | Yes |

The screen grants the most favorable recorded entry and opposing quote, permits adverse opportunities to be skipped, charges stressed spreads, commission and slippage, and ignores financing for the extended holds. The 252-weekday figures describe favorable scaling of the development samples. They are not forecasts or measured strategy returns. The standing reversal failed on the illustrative 0.01-lot grid. The corresponding FundedNext lot grid and financing were unavailable.

## Retrospective comparison and disposition

**NO-GO.** The next distinct test, multi-session channel extension, produced 36 signals in 66 weekdays in July–September 2026. Both cost profiles closed 21 trades. Only one candidate cleared screening, so no blend was scored.

| Stress rank | Strategy | Closed trades | Stressed net | Worst observed floating drawdown | Observed risk breaches | Peak realized progress toward $400 |
| ---: | --- | ---: | ---: | ---: | --- | ---: |
| 1 | Flat benchmark | 0 | $0.00 | $0.00 | 0 | $0.00 |
| 2 | Multi-session channel extension | 21 | −$48.46 | $78.97 | 0 | $0.00 |

The channel strategy lost $42.83 at baseline and closed with $4,951.54 under stress. It lost $79.37 under stress after removing the three best exit sessions. Neither daily pause nor equity shutdown fired in the modeled account. Quote-prefix checks reproduced the chronological marks, and 42 fill records were independently repriced from the ledger for quote-side price, modeled commissions and rollover, USD conversion, and exposure. The full offline suite passed 82 tests. The study provides retrospective evidence on marked equity and costs and does not establish FundedNext execution parity.

The July–September 2026 prices were excluded from design and screening for these candidates. They were available to earlier, unrelated historical studies. No result qualified for a new Phase 2 account or for an MT5 demo build.

## Commands

Use Python 3.11 or later with IANA time-zone data. Pass the local work directory containing the normalized `five-year/base.json` settings and original HistData monthly ZIPs. The prior reversal frequency screen supplies the private `reversal-development-screen.json` artifact.

```powershell
python supermachine_portfolio.py "$work" > supermachine-development.json
python supermachine_portfolio.py "$work" --reversal reversal-development-screen.json > supermachine-reversal-capacity.json
python supermachine_portfolio.py "$work" --channel > supermachine-channel-development.json
python supermachine_portfolio.py "$work" --channel-replay supermachine-channel-development.json > supermachine-channel-comparison.json
python -m unittest discover -s tests
```

Original quotes, ledger files, and account information stay in the local evidence directory.
