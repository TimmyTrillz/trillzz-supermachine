# RESEARCH EVIDENCE AUDIT (S001-S020)

**Principle:** reading an abstract (or a search-engine summary of one) shows that a *claim exists*. It does not validate a trading strategy, and it does not transfer across asset, horizon, cost level or era. Most of my sources were read only at abstract / search-summary level (see `verification_status` in RESEARCH_LOG.csv). Three seed sources (R02, R04, R12) were not re-read at all.

**Honest summary:** zero of the 20 implemented strategies rest on evidence that a retail-cost M15 spot-FX rule of that form earns money. The best-supported (S003) rests on institutional-scale, fix-specific literature; the rest are generic indicators or hypotheses I originated. Citing a source in STRATEGY_CATALOG.csv overstated the support in several cases (corrected below).

Evidence classes: **A** peer-reviewed mechanism in FX at comparable horizon (none) · **B** FX-literature mechanism, different scale/horizon · **C** other asset class or horizon (analogy) · **D** volatility-only evidence, direction is my assumption · **E** generic technical indicator · **F** hypothesis with no source.

| ID | Hypothesis (economic / behavioural) | Source(s) | Class | What the source actually says | Limitations / mismatch | Confidence | Catalog-citation correction |
|---|---|---|---|---|---|---|---|
| S001 | Past N-day return predicts next day | R02, R05 | C | TSMOM in futures incl. currencies (seed; abstract not re-read). R05: simple FX trend rules lost profitability by early 1990s | Monthly lookbacks, futures, decades; I test 3-20 day, 2 yrs, retail costs. R05 is a *contradiction* | LOW | none |
| S002 | Thin-hours stretches revert (liquidity) | R11 (analogy) | C | US stocks: bid-ask bounce / liquidity-driven short-run reversal | Equities, 30-min bars, not FX Asian hours | LOW | R01 listed in catalog does not support reversion; weak |
| S003 | Dealers reverse inventory after 4pm London fix | R03, R15, (R14) | B | R03: reversals around fixes in 9 USD pairs over 21 yrs, dealer-inventory explanation. R15: extraordinary volatility and negative serial correlation around WMR fix | Institutional flows; reversal may be shorter than 15 min; broker clock inferred; effect size vs 1+ pip retail cost unknown; post-2015 regulatory change | LOW-MEDIUM (best-supported, still unvalidated) | R14/R15 added |
| S004 | Compression precedes expansion; trade the break | R08 | D | Volatility clusters (predictable volatility) | Says nothing about direction; range-breakout is a generic retail rule | LOW | none |
| S005 | London open releases Asian range | R01, R09 | D/E | Intraday volatility patterns by session; announcement effects | Volatility pattern, not breakout direction; broker-time mapping inferred | LOW | R01/R09 support volatility timing only |
| S006 | AUD/NZD adjust at different speeds | none | F | — | Hypothesis I originated | LOW | none |
| S007 | Shock bars continue (info) or revert (overshoot) | R08, R09 | D | Volatility persistence | Direction unsupported (hence both logged) | LOW | none |
| S008 | Same-slot return sign persists | R11 | C | Half-hour persistence at daily multiples in US stocks (institutional scheduling) | Equities; no evidence FX has schedule-driven flows at 15-min slots; R01 listed in catalog does not support it | LOW | R01 should not be cited |
| S009 | Move > ~1 ADR exhausts | none | F | — | Hypothesis; ADR scaling is a heuristic | LOW | none |
| S010 | Weekend gaps partly fill | none | F | — | Hypothesis; tiny sample (<100/yr) | LOW | none |
| S011 | Multi-day channel breakout trends | R05 | E | R05 says well-known rules decayed | Generic Donchian | LOW | R05 contradicts |
| S012 | High efficiency ratio persists | R05 | E | — | Generic Kaufman ER | LOW | R05 contradicts |
| S013 | USD-wide factor momentum | R02, R06 | C | Currency momentum is mostly cross-sectional/monthly | 4 pairs share one USD factor | LOW | none |
| S014 | Rank-based currency momentum | R06 | C | ~10%/yr winner-loser spread across many currencies | Profits may be in costly currencies; 4 majors only | LOW | none |
| S015 | H4 EMA slope trend | R05 | E | — | Generic MA | LOW | R05 contradicts |
| S016 | First hours of week set direction | none | F | — | Hypothesis | LOW | none |
| S017 | Consecutive hourly closes continue | R11 | E | R11 shows short-run REVERSAL, which *contradicts* continuation | Generic runs rule | LOW | **R11 cited in catalog for S017 is a contradiction, not support** |
| S018 | Dips in H4 trend are buyable | R05 | E | — | Generic pullback | LOW | none |
| S019 | Prior-day break works when vol is elevated | R08 | D/E | Vol clustering | Direction unsupported | LOW | none |
| S020 | Prior-week extreme breakout | R05 | E | — | Generic | LOW | none |

## What is *not* supported (do not claim)
- That any of the 20 strategies "has an edge".
- That volatility clustering (R08) justifies directional breakout trades (S004, S005, S007, S019).
- That a US-equity intraday finding (R11) transfers to FX (S002, S008).
- That FX fixing papers (R03, R15) imply a retail-profitable post-fix fade (S003) at 15-minute resolution after costs.

## Genuinely evidence-motivated vs generic
Evidence-motivated (class B only): **S003**. Analogy-based (C): S001, S002, S008, S013, S014. Volatility-only (D): S004, S005, S007, S019. Generic indicators (E): S011, S012, S015, S017, S018, S020. Own hypotheses (F): S006, S009, S010, S016.

## Results consistency with the research
Results (DEVELOPMENT_REPORT.md) are consistent with R05 (decay of simple technical rules) and the competitive-market prior: 0 of 20 survived. S003 failed clearly (t about -5 pre-adjustment) at M15 with modelled costs, which does not refute R03/R15 (institutional scale; faster horizon) but means the retail M15 translation has no edge in this sample.
