# FX mechanism feasibility and selection verdict

**Decision: no candidate selected or preregistered.** The H1 local-hours rule is permanently rejected at `308c02038cf073d8d22dad18feee14934c780224`. The branch and frozen results are preserved. No hypothesis performance was measured in this milestone.

The newest Issue #7 comment could not be read. The comments API returned HTTP 403 and the issue page returned 404 from this environment. The attached independent H1 handoff remains the latest review available in the workspace. This assessment does not attribute any findings to the unavailable comment. [Access transcript](../evidence/fx-mechanism-source-access.txt)

## Forward-implied carry

The workspace has EV Trading Labs 2017–2020 H1 spot Bid/Ask for AUDUSD, USDJPY and USDCHF, plus AUDUSD daily development bars. October 2026 ticks are previously inspected and outside this assessment. No point-in-time forwards or swap valuation history was supplied. The prior H1 handoff contains provisional commission and margin and no actual broker financing. The LSEG FX-data route, MetaTrader documentation, FundedNext help and FRED were blocked by the proxy. LSEG is a route to investigate for entitled historical forward points. Availability, vintage retention, instrument coverage, timestamps and free access could not be verified. Public policy rates are insufficient for executable forward pricing.

There are two independent evidence needs.

1. **Signal:** timestamped, tenor-specific forward quotes or points and synchronized spot sides, with quote convention, value-date and holiday handling, point-in-time availability and lawful access. An end-of-day snapshot cannot be used at an earlier H1 signal.
2. **Financing:** authenticated historical long and short broker swap records for each instrument and date, converted to USD using the actual contract, rollover schedule, weekend/holiday multipliers and account stage. A current symbol screen can describe current terms. Historical statements or archived daily schedules are needed for historical costs. A spot CFD forecast based on forwards and its actual broker financing are distinct inputs.

Carry can earn a risk premium while spot losses more than offset financing credits, particularly during reversals. Interest differential, forward discount, broker financing credit and realized total return must be tracked separately. [Lustig, Roussanov and Verdelhan, Common Risk Factors in Currency Markets](https://www.nber.org/papers/w14082)

### Cash capacity under existing limits

The following is a one-year, noncompounded sensitivity. Utilization is the fraction of the year invested at the full $1,000 nominal cap. The 1–5% rates are illustrative gross financing yields before spot P/L and execution costs. The horizon makes the returns comparable and does not assume a challenge deadline.

| Utilization | Gross cash at 1% / 3% / 5% | Gross cash yield needed for $400 | Yield with 12 illustrative $1 round trips |
|---|---:|---:|---:|
| 100% | $10 / $30 / $50 | 40% | 41.2% |
| 50% | $5 / $15 / $25 | 80% | 82.4% |
| 25% | $2.50 / $7.50 / $12.50 | 160% | 164.8% |

At the illustrative AUDUSD price of 0.70, 0.01 lot occupies about $700 under the earlier 100,000-unit assumption. A 5% yield for a full year would contribute $35 before spreads, costs and spot movements. A carry-only $400 at that exposure would require about 57.1% over a year. The $12.50 per-trade cap, $50 daily protection and $4,850 floor further limit held exposure, especially across gaps. Positive net spot P/L could provide separate capacity. No evidence supports assuming it here. [Reproducible arithmetic](../evidence/fx-return-capacity.json)

## Evidence-ranked shortlist

Rank reflects the evidence for a distinct mechanism, whether the supplied archives can instantiate the signal, and whether the resulting exposure could fit the account. It does not rank expected returns.

| Rank | Mechanism | What can be investigated with 2017–2020 spot H1 | Selection blocker |
|---|---|---|---|
| 1 | Cross-sectional currency momentum at H4 decision times | Compare completed H4 currency returns after normalizing USD quote direction. Spot history can supply a preliminary ranking, subject to known interval timing. | Published evidence covers broader currency baskets and lower-frequency horizons. Three USD pairs give only three non-USD currencies. A matched long/short relative-value portfolio cannot generally fit the minimum lots and $1,000 gross cap. A single-leg winner is a different hypothesis with USD directional exposure. Verified clock and costs are still missing. |
| 2 | Post-announcement price discovery | H1 bars can serve as a coarse outcome series around known events. | Timestamped release actuals, pre-release consensus vintages and matched event-time Bid/Ask are absent. Hourly extrema cannot establish executable post-release entry or spread recovery. News rules and the remaining independent opportunity count must also be checked. |
| 3 | Forward-implied carry with hourly or four-hour execution | Spot quotes could supply subsequent price moves, sizing and spread diagnostics. | The signal and broker financing series are both missing. Even a 5% annual financing credit at full utilization supplies only $50 before trading costs and spot P/L. |

The first mechanism is closest to a price-only study, but the available portfolio and lot constraints cannot represent the documented relative-value construction. Two USD-base minimum lots would use $2,000 gross under the earlier assumptions. An AUDUSD minimum lot near $700 plus either USD-base minimum lot near $1,000 would use about $1,700. The macro mechanism has documented rapid price discovery around releases; that evidence alone does not establish tradable delayed follow-through at H1. [Menkhoff et al., Currency Momentum Strategies](https://doi.org/10.1016/j.jfineco.2012.06.009) · [Andersen et al., Micro Effects of Macro Announcements](https://doi.org/10.1257/000282803321455151)

## Gate for the next decision

Record the source, rights, timestamp convention and terms before comparing returns. Check executable lot sizes, quoted entry/exit spreads, stressed stops and counts of nonoverlapping eligible trades before selecting one candidate. For the existing conditional AUDUSD minimum lot, $400 requires 4,000 net pips. At 100 eligible opportunities that is 40 net pips each, or 20 at 200. Other pairs require point-in-time USD conversion. These are capacity checks, with no prediction of target-before-floor probability.

The workspace lacks enough evidence to select one rule under the current cap. No candidate was preregistered or backtested. The named broker inputs and a sufficiently broad matched quote universe are the blockers for carry and cross-sectional research respectively. The approved limits, archives, sealed periods and rejected results were preserved.

```bash
python -B -m research.fx_return_capacity | cmp - evidence/fx-return-capacity.json
sha256sum -c evidence/fx-mechanism-sha256.txt
```
