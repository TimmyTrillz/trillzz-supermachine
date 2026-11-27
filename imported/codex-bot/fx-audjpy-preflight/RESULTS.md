# AUD/JPY after the prior US500 session

**27 November 2026. Stop at the coverage gate.** A free source returned example archives for both direct currency pairs. The full date-level join remains unverified because the historical US500 session cutoff and cross-feed clock are unresolved. No returns were scored.

The [dated clock and direct quote follow-up](CLOCK-AND-QUOTES.md) decoded the FX samples and measured the join sensitivity. It also established why the US500 CFD clock remains unresolved.

## Clock and opportunity count

The M80 archive labels US500 observations in MetaQuotes-Demo server time. Its implementation used the close of the last stored M15 bar on the previous FX trading date. The first-column audit confirms that this bar would be complete at least 60 server-clock minutes before the proposed 01:00 entry on every counted date. Of 1,808 index dates, 1,589 last bars began at 23:45 and 219 began earlier. Of those 219, 147 began at 22:45, all in 2022–2024. An earlier last record could be the trading schedule, an early close or a feed gap. The archived rows cannot establish which it was on each date or confirm a dated UTC/DST mapping for this index. Earlier archived clock checks focused on FX. They do not settle the CFD’s historical close.

| Year | Both FX legs have M15 bars | Prior index date and preceding index date exist | Both FX legs show 01:00 and 22:45 bars |
|---|---:|---:|---:|
| 2018 | 259 | 256 | 254 |
| 2019 | 259 | 258 | 255 |
| 2020 | 260 | 259 | 257 |
| 2021 | 260 | 259 | 257 |
| 2022 | 260 | 258 | 257 |
| 2023 | 260 | 257 | 254 |
| 2024 | 261 | 259 | 257 |
| Total | 1,819 | 1,806 | 1,791 |

The final column is a schedule diagnostic using the two USD legs at the proposed clocks. It is neither a direct AUD/JPY fill count nor proof of a tradable signal. Zero dates were verified end to end. Actual synchronized coverage is unknown. The script reads only the timestamp column of exactly three symbols’ 2018–2024 annual files, rejects out-of-year rows, and never calculates a price move. [Timestamp audit](count_clock.py) · [Count output](clock-counts.json)

## Direct quotes and conversion

- HistData documents direct AUD/JPY and USD/JPY Generic ASCII ticks with two-sided quotes. Its stated time zone is fixed EST (UTC−5). All four probes returned the ZIP signature for the two symbols in June 2018 and June 2024. The probes read only the archive signature. No archive rows were verified or retained. The related project’s time-zone study reported different empirical clocks for other HistData instruments in some years, so validate timestamps before trusting the published convention for these files. Any bulk retrieval must keep 2025+ quarantined, including December 2024 files that could cross the UTC boundary. [HistData format](https://www.histdata.com/f-a-q/data-files-detailed-specification/) · [Prior HistData clock audit](<C:/Users/joshp/Downloads/TRILLZZ_TRUE_OPUS_CLEAN_START_20261120/TRILLZZ_TRUE_OPUS_100/outputs/HISTDATA_2018_2024_TIMEZONE_AUDIT.md>)
- The six legacy Dukascopy hourly probes returned HTTP 503. Its documented archive uses Requester Pays. The six FXCM weekly probes returned HTML instead of gzip. Neither path yielded a usable quote sample. [Dukascopy archive](https://wiki.dukascopy.com/en/development/data-export) · [FXCM sample archive documentation](https://github.com/fxcm/MarketData/blob/master/TickData/README.md)
- A USD account requires a contemporaneous USD/JPY quote. Positive JPY converts to USD at the USD/JPY ask. A JPY loss is funded using the bid. Use an as-of quote at or before sizing and settlement, with a predefined freshness limit. Conversion coverage remains unverified. FundedNext lists AUD/JPY, and its published Stellar Lite FX schedule lists $7 per lot per side. [Tradable assets](https://help.fundednext.com/en/articles/8224087-fundednext-tradable-assets-what-can-i-trade-on-fundednext-cfd-accounts) · [Symbols and conditions](https://fundednext.com/general-rules/cfds/symbols-and-conditions)

## Portfolio engineering

Use one EA with separate strategy modules. Each module should propose a trade with a signal time, symbol, direction, stop and requested risk. One account-wide ledger must reserve the risk before submitting, reconcile broker events, and restore the reservation or lock after restart. It must count existing positions, pending requests, and overlapping currency exposure together. When two strategies have separately qualified, replay each alone and both together from the same challenge start dates with the same account-level risk limits. Compare joint two-phase pass, breach and inactivity rates. The combination must show an improvement under the same budget.

No candidate was frozen, no stress or randomized test was run, and no portfolio was scored. Both holdouts stayed sealed. No live systems or outside project files were changed.
