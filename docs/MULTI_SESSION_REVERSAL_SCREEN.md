# Multi-session reversal development screen

The [registered multi-session reversal](MULTI_SESSION_REVERSAL_REGISTRATION.md) reproduced all 15 orders after truncating each of the 40 historical decision slots, exceeding the eight-order frequency floor. At the observed rate, 252 slots would yield 94.5 raw signals. The Phase 1 budget is therefore at least $4.23 net per raw signal. The price movement needed per fill is higher if overlap, broker volume or risk filters prevent entries. This is a frequency estimate from the development quarter, with no measured trading returns.

Eight full HistData monthly archives supplied 1,726,255 positive-spread quote records across the 15 planned windows, counting overlapping windows separately. Every window had an entry-window quote and a timed-exit-window quote. The longest observed gap was 48 hours, 12 minutes and 10.378 seconds across the October 22–25 USD/CHF weekend. This is why the normalized decision snapshots cannot price overnight stops and the observed HistData windows cannot substitute for the intended broker's trading permissions, rollover charges or fill records.

The next gated test is one after-cost replay on the earliest admissible continuous USD/CHF, USD/JPY and USD/CAD development data. It requires FundedNext MT5 symbol specifications and server sessions with the verified volume grid, tick size, margin, commission and side/day financing, plus a timestamped bid/ask export spanning complete entry-to-exit windows. The same source needs server-day boundaries and any quote permission metadata necessary to reconcile the account's floating equity and fills. The open terminal in the previous audit was MetaQuotes-Demo. The official free trial has different account terms and prohibits EA use. No scored replay or Phase 2 run was started. [FundedNext Free Trial rules](https://help.fundednext.com/en/articles/8902893-fundednext-free-trial-rules)

## Commands

Use PowerShell 7 and Python 3.11 or later with IANA time-zone data. Point `$data` to the normalized pair CSVs and the original HistData monthly USD/CHF, USD/JPY and USD/CAD ZIP archives. Use the fingerprints in the previous evidence manifest and the development bundle.

```powershell
python reversal_frequency.py "$data" | Set-Content -Encoding utf8NoBOM reversal-development-screen.json
python reversal_frequency.py "$data" --raw-coverage-from reversal-development-screen.json |
    Set-Content -Encoding utf8NoBOM reversal-source-coverage.json
python -m unittest discover -s tests
```

The [compression-release screen](COMPRESSION_RELEASE_SCREEN.md) contains the comparison hypothesis, its rejection and its commands. The next-study evidence archive has SHA-256 `8dbc3953745acaa51016a30a73bfafaf3b940b1a49ad2aa62916d8f8072a8185`. The prior [five-year ledgers](FIVE_YEAR_STUDY.md#frozen-batch-results) remain the recorded baseline and were not rerun.
