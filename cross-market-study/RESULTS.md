# EUR/USD and US500 cash-open confirmation preflight

**Verdict: stop at preflight.** The frozen study failed the annual synchronized-coverage and opportunity-frequency gates. EUR/USD forward outcomes were kept unread. All earlier archives and the November 2026 onward validation interval remain sealed.

## Instrument and clock

The selected instrument was MetaQuotes-Demo **US500**, described as **US SPX 500 Index** under the terminal's Indexes group. It is a broker-supplied, non-expiring index quote proxy. The terminal provides no exchange, ISIN or expiration and disables trading on that symbol. Its calculation field is mode 2, the futures-style margin/profit calculation. That field describes calculation behavior and does not establish listed futures provenance. Treat this as a broker index/CFD-style feed for research. The exact CFD contract and index pricing source are unverified. [MetaTrader US500 listing](https://www.metatrader.com/en/symbols/us500) · [MQL5 symbol properties](https://www.mql5.com/en/docs/constants/environment_state/marketinfoconstants)

The two streams use the same terminal broker timestamps. The expected 09:30 New York anchor maps to 14:30 UTC in US standard time and 13:30 UTC in US daylight time, with 16:30 in the historical broker clock map in both cases. On the 907 dates with both quote endpoints, median EUR/USD-to-US500 skew was 127 ms at the open and 432 ms at the signal cutoff. Maximum skews were 9.025 and 9.884 seconds respectively. The native M1 anchor check confirmed both streams on the two sampled 2026 dates. The terminal returned out-of-request M1 timestamps for the six older spot checks. Those responses provide no independent M1 confirmation for the older dates. The per-date quote timestamp audit shows the relative alignment on the covered days. [MT5 history API](https://www.mql5.com/en/docs/python_metatrader5/mt5copyticksrange_py)

## Frozen gates

| Coverage | Paired endpoints / scheduled opens | Rate |
|---|---:|---:|
| 2023 | 248 / 250 | 99.2% |
| 2024 | 244 / 252 | 96.8% |
| 2025 | **208 / 250** | **83.2%** |
| 2026 through October | 207 / 209 | 99.0% |
| All dates | 907 / 961 | 94.4% |

The frozen floors were 90% overall and 85% in each year. EUR/USD alone had valid endpoints on 955 dates. US500 alone had them on 911. All 42 paired failures in 2025 lacked a usable US500 endpoint, including 39 dates with zero valid US500 ticks in the queried window. The 42 gaps fell in June through September, concentrated in August and July.

| Preflight-only counts | Baseline | Stress |
|---|---:|---:|
| Event entries | 171 | 163 |
| Eligible neutral-index controls | 235 | 230 |
| Same-clock matches | 114 | 112 |
| Match rate, floor 60% | 66.7% | 68.7% |
| Annualized events, stressed floor 50 | 44.64 | **42.56** |
| Stress-qualified 2023 / 2024 / 2025 / 2026 through Oct | — | 70 / 27 / 25 / 41 |

At the measured stress preflight pace, 100 eligible dates would take **about 2.35 years** before outcome availability. The event definition required at least two pips of EUR/USD movement and at least 0.10% aligned US500 movement. Controls had neutral US500 movement below 0.10% in absolute terms, with same-clock quarterly and directional matching on EUR/USD formation magnitude. A date contributes one event or control slot. Full definitions and cost assumptions are in [PROTOCOL.md](PROTOCOL.md).

## Decision

Matching passed. Annual coverage and stressed frequency failed. The runner blocked the outcome stage before connecting for forward prices. Gross and net return, paired increment, excursions and clustered uncertainty therefore have **no estimate**. This is a data and feasibility stop. The original $12.50 planned risk and Stellar Lite gates remain the reference for any later EA.

[Reproduction notes](README.md) · [Next copy-paste prompt](NEXT-PROMPT.md)
