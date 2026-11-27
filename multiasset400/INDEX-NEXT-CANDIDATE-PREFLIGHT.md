# Index lane continuation: M01 reconciliation, lot feasibility, and one candidate screen

**Date:** 2026-11-27. **Scope:** read-only audit, published-spec check and preflight arithmetic. No new index-return test, no paid data, and no 2025+ prices opened. All other chats, live systems and account settings remain untouched.

## M01 and trend-family exposure reconciled

I fetched and read the referenced `supermachine/import/true-opus-100` registry and source artifacts. The combined register's M01 label spans several rule variants; the records below make the periods and instruments explicit. `M01` is the broad time-series momentum family. The three S-MT configurations are separately labeled M61 / multi-asset time-series trend in True Opus, but share the trend mechanism.

| Artifact | Rule / market | Dates actually evaluated | Disposition |
|---|---|---|---|
| TOP-S001 | Daily 20-day own-return momentum, EURUSD, GBPUSD, NZDUSD, AUDUSD | 2023–2024 | Rejected; combined registry records 363 trades, −$269.73 base / −$322.66 stress |
| SON-S001 | Daily TSMOM, selected N=10 variant among 52; EURUSD, GBPUSD, AUDUSD, NZDUSD | 2023–2024 | Rejected; 2,076 fills, −$402.28 base / −$845.20 stress |
| SON-S011 | Donchian channel trend, selected N=3 among 89; EURUSD, GBPUSD, AUDUSD, NZDUSD | 2023–2024 | Rejected; 960 fills, −$305.03 base / −$478.36 stress |
| OPUS T15A / M01 | 20-day channel breakout, 2×ATR stop, 10-day/60-day exits; 8 FX pairs | 2010–2024; 1,026 trades | Rejected; −$3,210 with C14 and swap; 3/15 positive years; worse than random |
| M01 monthly gate and S-M01A replay | 12-month FX own-return momentum; 7 pairs: AUDUSD, NZDUSD, EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD | Gate: 2011-01–2024-12; replay shut down 2011-02–2013-09 | Gate failed power (required S=0.227 vs 0.15 ceiling); descriptive replay −$300.10 / 96 trades, stopped by account limit |
| S-MT1 / S-MT2 / S-MT3 (M61) | Weekly, 52-week multi-market time-series trend; 12-market universe | Data used 2011–2024. Index source histories start 2012-08 for US500, US30, DE40; index signals begin only after 52 weeks of their own history | S-MT1 gate/replay failed; S-MT2 failed its locked finish line despite +$1,907.94 over the sample; S-MT3 lost −$1,750.83 and shut down in 2020 |

S-MT1/2/3 index-symbol mapping: the True Opus preregistration explicitly used **US500, US30 and DE40** (MetaQuotes-Demo symbols), alongside seven FX pairs and XAUUSD/XAGUSD. US500/US30/DE40 and all years 2011–2024 are therefore prior-seen for trend rules. The Nasdaq work in this project also includes the router and N2 intraday studies in their recorded periods, and NDX-TREND-VOL-V1 on 2015–2020. These are not fresh trend confirmation data.

The M01 monthly replay and 2010–2024 T15A result are not evidence that a new non-trend mechanism on an index has been tested. They do show that general claims of “trend” must not be used to rebrand the closed variants. The source artifacts and seals are on `supermachine/import/true-opus-100`; M01 gate seal: `72554366…`; replay seal: `5ab97972…`; S-MT1 seal starts `569d322b`; S-MT2 seal starts `f19e62e0`.

## Published FundedNext index contract size check

FundedNext's help article says **indices have contract size 10 on all accounts**. The published CFD symbol list identifies SPX500 (US S&P 500), UK100, GER30 (Germany 30; closest published symbol to the project's DE40), and JP225. The articles do not publish the per-symbol profit currency, tick size/value, minimum lot or lot step. The owner-set 0.01/0.01 lot grid therefore remains an assumption.

| Project instrument | FundedNext published symbol | Contract size | 0.01 lot value per point | Exact USD value? |
|---|---|---:|---:|---|
| US500 | SPX500 | 10 | 0.10 native quote-currency units | $0.10 only if MT5 confirms USD profit currency |
| UK100 | UK100 | 10 | 0.10 native quote-currency units | Not published; requires MT5 conversion/spec |
| DE40 | GER30 (Germany 30) | 10 | 0.10 native quote-currency units | Not published; requires MT5 conversion/spec |
| JP225 | JP225 | 10 | 0.10 native quote-currency units | Not published; requires MT5 conversion/spec |

At the current $25 risk cap, 250 points is the theoretical maximum stop at 0.01 lot before spread, slippage and commission; after costs the allowed stop is smaller. It is not correct to infer that all four symbols have exactly $0.10 per point in USD without their MT5 specifications.

Sources: [FundedNext contract size](https://help.fundednext.com/en/articles/8020350-what-is-the-contract-size-of-the-instruments) and [tradable CFD symbols](https://help.fundednext.com/en/articles/8224087-fundednext-tradable-assets-what-can-i-trade-on-fundednext-cfd-accounts).

## One candidate considered: FOMC rate-surprise repricing in SPX500

**Mechanism:** an unexpected monetary-policy tightening changes expected discount rates and can cause a large, immediate equity-index repricing. The primary literature reports that an unanticipated 25-basis-point cut was associated with about a 1% rise in broad stock indexes, and Federal Reserve high-frequency studies separate target-rate and future-policy-path surprises. This is a materially different economic input from price-only weekly trend, a low-volatility trend gate, and intraday breakout/fade.

**Why it is not advanced:** the published move is measured in the very short event window when the surprise is revealed. A deployable rule must wait to observe the surprise before it can choose long or short. Existing local index history is M15 **bid-only** and does not contain a timestamped 2-year yield or Fed-funds / SOFR-futures surprise series. [FRED DGS2](https://fred.stlouisfed.org/series/DGS2) is **daily**, which cannot establish the causal 30-minute shock. Without synchronized rates and SPX500 quotes, the signal cannot be verified at entry and trade outcomes cannot be scored. A slow M15 entry after the measured market response would no longer be supported by the cited mechanism.

The [official Federal Reserve calendar](https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm) has eight scheduled meetings per year. That gives an optimistic ceiling of 8 opportunities/year = 0.667/month and about 5.7 per 180 weekdays, before non-surprise meetings or execution skips. Under the two required bars:

- Per-strategy hurdle: `$16.50/month ÷ 0.667 fills/month = $24.75 net/fill`.
- $400 pace hurdle: `$400 ÷ 5.7 fills = about $70 net/fill`.

Illustrative SPX500 cost arithmetic only (not a tested strategy): at index 6,000, 0.01 lot and contract size 10 imply about $600 notional if USD-quoted. Stressed spread (2 points/side), slippage (1 point/side) and commission (0.004%/side) cost about $0.65 round trip at 0.01 lot, excluding financing. A 25-point stop at 0.01 lot would risk $2.50 plus costs; lots could be scaled only if the stop width and every other account cap allow it. The exact stop distribution and allowable size cannot be calculated without the actual entry/stop rule and symbol specification.

Evidence for the mechanism: [Bernanke & Kuttner, NBER WP 10402](https://www.nber.org/papers/w10402); [Gürkaynak, Sack & Swanson, Federal Reserve FEDS 2004-66](https://www.federalreserve.gov/pubs/feds/2004/200466/200466abs.html); [Federal Reserve, global equity-index responses to FOMC surprises](https://www.federalreserve.gov/pubs/ifdp/2005/844/ifdp844.htm). The paper results concern event-window repricing; they do not establish a tradable after-entry edge for this EA.

## Verdict

**STOP before scoring.** The candidate fails the data/causality preflight: no synchronized high-frequency rate-surprise input and no verified FundedNext SPX500 tick-value specification. The 8-per-year calendar ceiling is also sparse, demanding $70/fill for the $400/180-weekday hurdle. The per-strategy hurdle is $24.75/fill, but the cited response is contemporaneous and mostly occurs before a surprise-conditioned entry can be placed; there is no evidence here that the move continues afterward. No preregistration was sealed, no top-five-winner test or holding benchmark was computed, and no direction/return data were viewed.

**Exact evidence required to reopen:** a free/owner-authorized, timestamped bid/ask history for the selected Fed Funds or SOFR futures input across an unseen pre-2025 block, synchronized with SPX500 quotes; an exact FundedNext SPX500 MT5 specification export for profit currency, tick value/size, minimum lot and lot step; and a pre-registered entry/exit that occurs after a causally observable signal but before its claimed price movement. If the owner cannot provide a free source or demo export, this candidate stays parked. No paid feed was requested or accessed.
