# Literature-first search: 1-3 day FX / gold effects vs our bar (2026-11-27)

Model claude-opus-5-5. Team check: OPUS 1 is idle; it owns CVM and GOLDTREND (monthly gold trend, separate terminal);
next free ID is M66. No data, no sealing, **no M-ID claimed**.

**Bar (1-day hold):** MDE + cost/RMS ~ 0.12 SD per trade. An annual Sharpe S on daily trades is S/sqrt(250) per
trade, so beating the bar needs **annual Sharpe of about 1.9 or more after our retail costs**.

| # | Study | Read | Forced flow named? | Data / owned? | Overlap | Effect vs bar | Verdict |
|---|---|---|---|---|---|---|---|
| 1 | "Forecast-to-Fill", gold futures 2015-2025 (arXiv 2511.08571, preprint, not peer-reviewed) | abstract + first ~40% of the HTML verbatim; the rest via summary | No: a trend/momentum regime with ATR exits, holds up to 30 days | gold daily, owned | **Trend family**; overlaps OPUS 1's GOLDTREND | Headline Sharpe 2.88 after only **0.7 bp** cost. The summary's cost-stress table shows about 0.94 at 1x and **-1.0 at 2x** cost. Our gold cost is several times 0.7 bp | **KILL** (cost-fragile, trend overlap, unverified) |
| 2 | "Bias-corrected feature selection for short-horizon FX trading" (MDPI 2026) | search snippet only (site 403) | No: ML feature selection | FX daily, owned | none | Sharpe about 1.3-1.4 at H=1, but **negative (-0.2 to -0.4) at H=2**, a classic fragility sign. 1.35/sqrt(250) = 0.085 < 0.12 | **KILL** (below bar, no reason) |
| 3 | G10 5-day cross-sectional reversal 2010-2024 (public GitHub, not peer-reviewed) | snippet | liquidity provision | owned | M25/M26/factory B1 closed | net Sharpe **-0.19** | KILL (confirms the closed result) |
| 4 | Filippou, Li, Liu & Taylor, "Short-horizon currency expectations" (SSRN) | snippet | survey expectations | not owned | - | Sharpe 0.3-0.7, but at **3-24 month** horizons | out of scope |
| 5 | Dealer risk limits / dealer balance sheets and currency returns (Banxico conf.; BoE WP 779; Reitz & Umlandt JIE 2021) | snippets | dealer capital constraints | needs dealer data | carry family (CVM); quarter-end is rare | factor-level and monthly or quarter-end; quarter-end effects are in **FX swaps, not spot** | KILL / out of scope |
| 6 | Metal-futures predictability (Heliyon 2019) | snippet | business conditions | partly | - | monthly utility gains, not 1-3 day | out of scope |

## Verdict: nothing to gate
- No credible published 1-3 day FX or gold effect clears about 0.12 SD per trade at retail costs with a named
  forced flow. The only headline above the bar (#1) collapses at realistic costs and overlaps OPUS 1's lane.
- This agrees with the project record: 1-3 day free-data ideas keep failing on cost or power.

## What the literature does support (data we don't own)
- **Customer order flow** (CLS FX flow, registry M37).
  - Published work finds that flows of some participant types predict next-day returns. Examples: Menkhoff,
    Sarno, Schmeling & Schrimpf (2016); Ranaldo & Somogyi (2021). Not read this session.
  - It is the one 1-day mechanism with a named forced flow and peer-reviewed support.
  - **Blocked on price:** the owner must ask CLS for a quote.
