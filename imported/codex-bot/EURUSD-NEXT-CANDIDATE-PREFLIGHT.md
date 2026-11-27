# EUR/USD next-candidate preflight

**Decision on 27 November 2026: stop before scoring.** The one distinct mechanism reviewed needs a synchronized rate input that the available archive does not establish. No new candidate advanced to the Phase 1 screen.

## One mechanism considered

Test whether a late-London change in the **US minus euro-area two-year market rate differential** leads a delayed move in EUR/USD. Observe both rates during a fixed interval ending before 15:00 London. A widening differential would forecast a lower EUR/USD, and a narrowing differential would forecast a higher EUR/USD. Compare same-clock sessions with similar signed EUR/USD formation moves but materially smaller changes in the rates differential. Relative policy repricing is a distinct input from the prior clock-only short, quote-count imbalance, equities proxy and peer-FX movement. This is a candidate explanation. The Federal Reserve research establishes a relationship around policy news; it does not establish a delayed intraday edge after executable costs. [Federal Reserve study](https://www.federalreserve.gov/econres/notes/ifdp-notes/the-sensitivity-of-the-us-dollar-exchange-rate-to-changes-in-monetary-policy-expectations-20170922.htm)

Reviewed the project audit, the 200-rule register and its protocols, the earlier relative-move work, and the latest GBP lead results. Archived peer-FX and price-only variants already cover closely related inputs. The brief also records a previous Treasury-bill test on AUD/USD. This proposal needs synchronized intraday market-rate changes on both sides of EUR/USD, with the observation timestamp known by entry. [Project audit](EURUSD-PROJECT-AUDIT.md) · [Candidate register](distinct200/CATALOG.txt) · [GBP lead preflight](gbp-lead-study/RESULTS.md)

## Prerequisites

| Check | Finding |
|---|---|
| EUR/USD execution tape | The archived 15:00 broker audit supplies substantial executable endpoint coverage through October 2026. |
| Causal directional input | The available MT5 history inventory showed FX, equity CFDs and metals. It did not establish timestamped US and euro-area two-year rate series for ordinary 14:45–15:00 London intervals. FRED's Treasury series is daily. The reviewed Fed and ECB public high-frequency databases cover policy communication windows. These cannot produce the specified ordinary-session input. |
| Signal frequency and comparison quality | Unverified. Without the two rates there are zero verified event/control pairs for this design. No threshold, stop or return comparison was fitted around the missing input. |
| Phase 1 feasibility | No eligible sized-trade ledger exists for this candidate. The midpoint screen, stressed scoring and largest-winner exclusion were gated off. |

[Daily Treasury series](https://fred.stlouisfed.org/series/dgs2) · [San Francisco Fed event database](https://www.frbsf.org/research-and-insights/data-and-indicators/us-monetary-policy-event-study-database/) · [ECB event database](https://www.ecb.europa.eu/press/research-publications/resbull/2020/html/ecb.rb200722~528ea64f0d.pt.html)

## What the $400 hurdle means

As an optimistic frequency reference, give a hypothetical one-position strategy **every** stressed executable 15:00 window already counted in the feasibility audit. The existing target screen projects trades from the slower block and rounds down. These are counts, with no simulated candidate P&L.

| Development block | All weekdays | Stress-usable 15:00 windows | Projected windows per 180 weekdays |
|---|---:|---:|---:|
| 3 January 2023 to 31 December 2024 | 521 | 389 | 134 |
| 1 January 2025 to 30 October 2026 | 478 | 313 | 117 |

Even at that frequency, the slower-block hurdle is **$3.42 net per booked trade**, or **0.27R** at $12.50 planned risk. The rate filter, stop-based sizing and minimum executable volume can reduce the traded sample and raise the required net per trade. At 60 booked trades the hurdle is **$6.67 (0.53R)**. This is an arithmetic feasibility screen. It does not predict a pass rate. [Execution audit](execution-feasibility-audit/RESULTS.md) · [Phase 1 target screen](artifacts/phase1_target_gate.py)

No new forward EUR/USD quotes were read or signed returns computed. November 2026 onward remains sealed, and the $12.50 planned risk and original Stellar Lite gates still apply.

## Source verification follow-up

**Decision on 27 November 2026: stop at the source gate.** The documentation establishes potential availability of both two-year swap instruments, but project access and synchronized point-in-time coverage before 15:00 Europe/London were unverified for 2023–2024 and January 2025–October 2026. This was a documentation and local archive check. No historical provider payload was validated.

| Input | Evidence and blocker |
|---|---|
| US two-year rate | FRED DGS2 is daily. The archived SOFR research input is a daily overnight fixing. BlueGamma lists USD SOFR swaps with history starting in March 2023, leaving the beginning of block one outside the published history. Historical intraday API calls require a key with historical access. No timestamped two-year sample was verified for either block. |
| Euro-area two-year rate | BlueGamma lists EUR €STR swaps with history starting in October 2019. This published start date does not verify ordinary-day coverage at the two decision-window endpoints. The same historical-access dependency prevents checking timestamped samples. The ECB policy-event database covers policy-window observations, and the €STR fixing itself is overnight. |
| Public swap transaction reports | DTCC publishes reported trades with UTC dissemination timing. Its guide describes a 366-day cumulative report window and a 365-day historical search window. These documents do not establish two synchronized ordinary-day rate series across both blocks. A trade tape would also need a frozen reconstruction rule and verification that each print was disseminated before the relevant cutoff. |

[BlueGamma catalogue](https://www.bluegamma.io/swap-rates) · [BlueGamma historical API guide](https://www.bluegamma.io/documentation/integrations/api/how-to-guides/building-a-historical-time-series) · [DTCC reporting guide](https://kgc0418-tdw-data-0.s3.amazonaws.com/gtr/static/gtr/docs/RT_PPD_quick_ref_guide.pdf)

The rates rule, matched controls and sizing were left unfrozen. Signal frequency, matched coverage and the $400 Phase 1 screen under stressed costs and with the three largest winners removed were not run. To reopen the source gate, obtain entitled exports for the same instruments on ordinary development dates in both blocks. Each row needs the instrument and tenor, rate, capture or availability time in UTC, and the time of the underlying quote so stale values can be detected.

## Next copy-paste prompt

> Read EURUSD-NEXT-CANDIDATE-PREFLIGHT.md. Verify provenance and ordinary-session coverage of one timestamped series for US two-year rates and one for euro-area two-year rates before any EUR/USD returns. Use development dates only and check the two blocks from the preflight. If the feature is available by the 15:00 decision, register one differential-change rule, a matched same-clock control on signed EUR/USD formation moves, and an exact stop and $12.50 lot-sizing rule. Verify event frequency and match coverage. Then use the existing Phase 1 target screen on both blocks, including stressed costs and the largest-three-winner exclusion. Stop if any prerequisite fails. Keep November 2026 onward sealed and preserve the original Stellar Lite gates.
