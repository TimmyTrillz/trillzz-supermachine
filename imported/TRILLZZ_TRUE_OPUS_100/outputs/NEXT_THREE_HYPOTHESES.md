# Next three hypotheses (proposals only; none registered, tested or implemented)

> **v12 update:** H1 (weekend reopen) went through a preregistered power gate and **FAILED** (WEEKEND_REOPEN_POWER_GATE.md). It is not implemented, and no coverage extension was downloaded.

Date: 2026-11-20. Model: claude-opus-5-5.

**How the numbers were made:** power inputs from `src/next_hypotheses_power.py` → `outputs/v11/next_hypotheses_power.json`.
They use **unconditional magnitudes only** (event counts, gap sizes, volatility, observed spreads). No signed
post-event return was computed, so none of these hypotheses has been peeked at.

**Literature:** the citations below are from memory and **not yet read this session**. Each must be read and logged
before any registration, as was done for batches 2-5.

**Bottom line:** none of the three is strong enough to register now without further work. H1 is the most testable with
the improved bid/ask data.

## H1: Weekend-reopen liquidity reversal (most testable)
| Item | Detail |
|---|---|
| Mechanism | At the Sunday reopen, liquidity is thin, quotes are wide and the opening price absorbs two days of news through few dealers. Liquidity-provision theory (e.g. Grossman-Miller 1988 on inventory and immediacy; unverified) predicts that price moves made during illiquid periods partly reverse as liquidity returns |
| Difference from rejected work | S017 measured *proxy* liquidity stress from daily ranges on arbitrary days. H1 uses a mechanically defined, recurring liquidity event (the weekly reopen) and **real bid/ask quotes** to measure the gap and its cost. It is not a price-pattern variant of S005/S006 (Asian session) |
| Observations | About 52 weekends a year per pair. 2023-24 development data: 105 per pair (420 pair-weekends, ~105 independent weekend clusters). The HistData sample adds pre-2023 weekends only in sampled months |
| Effect size and MDE | Median absolute gap 4-7 pips; 90th percentile 12-23 pips; 20-34% of gaps ≥ 10 pips. The unconditional standard deviation of the first 4 hours' return is 12-18 pips. MDE at t = 2.5, 80% power, across all weekends ≈ **4-6 pips per trade** |
| Practical costs | **Sunday-open spreads are the problem.** The rollover-hour p90 is 2.8-5.8 pips and p99 5-13 pips, so a reversal trade entered at the open pays the widest spreads of the week. A credible design must enter after spreads normalise (e.g. 1-2 hours in), which shrinks the remaining reversal |
| Data availability | Project M15 bars (2023-24) plus HistData bid/ask for spreads in the sampled months. Full weekend coverage would need HistData's other months, downloaded with the same terms and embargo guard |
| Account-risk feasibility | Short hold (hours); stops of 15-25 pips fit $12.50 at 0.01-0.05 lot. Weekend gaps happen *before* entry, so there is no gap-through-stop risk at entry. Fits P0 for AUD/NZD at 0.01 lot |
| Verdict | **Candidate for registration after:** (a) reading the literature on FX weekend/opening effects; (b) completing HistData coverage of all 2023-24 weekends for real reopen spreads; (c) power check: the MDE of 4-6 pips is close to the ≈ 2-3 pip round-trip cost after normalisation, so a real effect could still be untradeable |

## H2: Intraday reaction to non-US central-bank announcements at verified times
| Item | Detail |
|---|---|
| Mechanism | Announcements cause an immediate price jump. Liquidity-provider inventory or overreaction could make the first-hour move partly reverse or continue (e.g. Andersen-Bollerslev-Diebold-Vega 2003 on FX price discovery; not retrieved earlier: HTTP 403) |
| Difference from rejected work | S018 used the **in-force date and daily drift** (rejected). S011 is FOMC-only and pre-announcement. H2 is **intraday, at the verified release minute**, for the RBA (2.30 pm Sydney verified), and is about the immediate reaction |
| Observations | RBA: **19 decisions in 2023-24** (verified list). ECB and BoE release times were not verified, and their hold meetings are missing |
| MDE | With event-hour volatility about 3× the unconditional 1-hour sd (8.3 pips for AUDUSD), the MDE for 19 events ≈ **19 pips**. Only an enormous effect would be detectable |
| Practical costs | Spreads widen around releases (not measured yet). FundedNext's funded-stage **news rule** counts only 40% of the profit of trades opened or closed within ±5 minutes of high-impact news |
| Account-risk feasibility | Gap and slippage risk at release; P0 fits a single AUD leg |
| Verdict | **Not registrable now.** Far too few events; times verified only for the RBA. It would need verified historical announcement minutes for several banks and intraday data before 2022, which is not authorised |

## H3: Volatility-managed exposure (risk-timing overlay)
| Item | Detail |
|---|---|
| Mechanism | Volatility is persistent but expected returns do not rise proportionally, so scaling exposure inversely to recent realised volatility can raise risk-adjusted returns (Moreira-Muir 2017, "Volatility-Managed Portfolios", JF; unverified). It also matches the account's loss-limit structure |
| Difference from rejected work | It is a sizing rule, not a signal. It must **not** be used to rescue S019 (RESEARCH ONLY) or any rejected strategy. It could only be tested on a pre-specified *passive* exposure, and is honest only as a risk-control study |
| Observations | Monthly; 273 months of H.10 daily data (2000-2022). Development data adds 24 months |
| MDE | Detecting a Sharpe improvement of about 0.2-0.3 needs decades of data; 23 years gives low power. The benefit is more convincingly measured as **lower drawdowns and daily-limit breaches** than as higher returns |
| Practical costs | Monthly rebalancing; cost is negligible relative to volatility |
| Account-risk feasibility | Directly relevant: it lowers exposure ahead of crash-like regimes (2008, 2020) |
| Verdict | **Useful as a risk-management study, not as a profit hypothesis.** The underlying passive exposure has no demonstrated premium (equal-weight foreign basket +1.16%/yr, not significant) |

## Recommended next milestone
1. **Owner action:** read the actual Stellar Lite symbol specification on the intended platform. That gives contract
   size, volume step, swap long/short and the commission lot basis, and resolves the largest cost uncertainty ($0.07 vs
   $0.14).
2. **Data:** extend HistData coverage to every 2023-24 month (same guard and terms; raw kept locally) so that all
   weekend reopens have real spreads.
3. **Then:** read the weekend/opening-effect literature and, if it supports a distinct mechanism, preregister H1 with
   an entry-after-normalisation rule and an MDE-versus-cost gate.
