# POWER SCREEN REPORT (phase 4)

> **Research feasibility is not demonstrated profitability.** Classes A-E are research priorities. No hypothesis here has been shown to make money; nothing was back-tested in this phase.

## 1. What was done
- Audited all **80** remaining ideas (S021-S100: 69 planned + 11 data-blocked) and collapsed them into **30 mechanisms**; only **9** of those are genuinely distinct *and* backed by a source with substantive evidence (evidence score >= 3.5 of 5). The "69 independent hypotheses" claim would be false: most are variants of generic indicators, repeats of tested clusters, or unsupported guesses.
- Additional credibly sourced hypotheses beyond the registry: none that are testable. Sources newly verified (abstract level): Osler 2003 (round numbers), Evans-Lyons 2002 (order flow), Andersen-Bollerslev-Diebold-Vega 2003 (announcements), Menkhoff et al 2012 (carry); all but Osler are blocked by missing data and Osler gives probabilities not pips.
- Full methods were inspected only for Krohn et al., Breedon-Ranaldo and Evans (see `research_downloads/`); everything else is abstract/summary level and is marked so in POWER_SCREEN.csv (`methods_inspected`).
- Power: 2023-2024 bars only; cluster-robust (calendar-week) standard errors; Bonferroni alpha over the K distinct testable mechanisms; MDE at 80% and 90% power; planted-effect simulations; 11/11 verification checks (POWER_ANALYSIS_TESTS.md).

## 2. Classification results
Alpha: 0.05 unadjusted; **alpha_adj = 0.05/10 = 0.0050** (K = M01, M02, M03, M04, M05, M06, M17, M18, M19, M20).

| Class | Meaning | Ideas | Mechanisms |
|---|---|---|---|
| **A** | plausible, testable, sufficiently powered | 0 | 0 |
| **B** | plausible but needs more/different development data or effect calibration | 10 | 3 |
| **C** | interesting but blocked by missing research inputs | 17 | 10 |
| **D** | implausible under modelled costs | 5 | 2 |
| **E** | unsupported, duplicated or unsuitable | 48 | 15 |

**There is no Class A hypothesis.** The two reasons: (1) only the fixing literature gives effect sizes convertible to pips, and those (about 2-4 pips gross) sit at or below the minimum detectable effect of a 2-year, 4-pair sample; (2) every other supported idea either lacks a pip-size effect or needs data we do not have.

## 3. Mechanism table (distinct units)

| Mech | Class | Mechanism | Source / methods read | Published gross (pips) | Cost base / stress (pips) | MDE80 / MDE90 (a_adj) | Events/yr | N usable / independent | Sample | Power status |
|---|---|---|---|---|---|---|---|---|---|---|
| M01 | B | W-shaped intraday USD pattern around the ECB and 4pm London fixes (European windows) incl. local-hours depreciation | DISTINCT - TESTED in phase 3 as H1 (pre-registered): not sup | 2.95 | 1.35 / 3.02 | 2.77 / 3.11 | 1018.0 | 2036 / 692.0 | INSUFFICIENT | Detectable at 80% power if the published gross effect is real; net edge (gross minus cost) below MDE80 |
| M03 | B | Round-number order clustering: take-profit orders cluster AT round numbers (bounces) and stop-loss orders just beyond (accelerations) | DISTINCT - not yet tested | UNKNOWN | 1.42 / 3.13 | 0.94 / 1.05 | 3849.0 | 7698 / 4174.0 | SUFFICIENT (cost-sized effects detectable) | Effect UNKNOWN. Sample can resolve effects >= 0.94 pips (<= cost 1.42): cost-sized effects are detectable |
| M20 | B | Time-series / cross-sectional momentum at monthly horizons (and its daily-horizon variants) | DISTINCT; daily variants TESTED (S001, S011, S013, S014) and | UNKNOWN | 2.41 / 4.62 | 111.31 / 124.73 | 52.0 | 104 / 41.3 | INSUFFICIENT | Effect UNKNOWN. NOT DETECTABLE WITH AVAILABLE DATA for effects <= cost (2.41) because MDE80 is 111.31 pips |
| M06 | C | Month-end / turn-of-month hedging flow at the London 4pm fix (equity-return-driven) | DISTINCT but needs missing equity-return data | UNKNOWN | 1.35 / 3.02 | 14.93 / 16.72 | 44.0 | 88 / 27.4 | INSUFFICIENT | Effect UNKNOWN. NOT DETECTABLE WITH AVAILABLE DATA for effects <= cost (1.35) because MDE80 is 14.93 pips |
| M07 | C | Macro announcement reaction (surprise = actual - consensus) | DISTINCT, BLOCKED by data | UNKNOWN | - / - | - / - | - | - / - | n/a | Not assessable: required data unavailable (blocked) or not a market mechanism |
| M08 | C | Carry: high-yield currencies earn a premium (exposed to global FX volatility) | DISTINCT, BLOCKED by data | UNKNOWN | - / - | - / - | - | - / - | n/a | Not assessable: required data unavailable (blocked) or not a market mechanism |
| M10 | C | Order-flow price impact (signed trades) | DISTINCT, BLOCKED by data | UNKNOWN | - / - | - / - | - | - / - | n/a | Not assessable: required data unavailable (blocked) or not a market mechanism |
| M12 | C | Tick-level microstructure / spread regimes | BLOCKED by data | UNKNOWN | - / - | - / - | - | - / - | n/a | Not assessable: required data unavailable (blocked) or not a market mechanism |
| M15 | C | Dealer-published support/resistance levels (floor pivots as proxy) | BLOCKED: faithful test needs published levels | UNKNOWN | - / - | - / - | - | - / - | n/a | Not assessable: required data unavailable (blocked) or not a market mechanism |
| M09 | C | Futures positioning (CFTC COT) extremes | BLOCKED; no source verified | UNKNOWN | - / - | - / - | - | - / - | n/a | Not assessable: required data unavailable (blocked) or not a market mechanism |
| M11 | C | Options risk-reversal / skew | BLOCKED; no source verified | UNKNOWN | - / - | - / - | - | - / - | n/a | Not assessable: required data unavailable (blocked) or not a market mechanism |
| M13 | C | News / sentiment text | BLOCKED; no source verified | UNKNOWN | - / - | - / - | - | - / - | n/a | Not assessable: required data unavailable (blocked) or not a market mechanism |
| M14 | C | Terms of trade / commodity-price link (AUD, NZD) | BLOCKED; no source verified | UNKNOWN | - / - | - / - | - | - / - | n/a | Not assessable: required data unavailable (blocked) or not a market mechanism |
| M02 | D | Tokyo-fix windows: AUD/NZD (foreign) currencies fall before the 9:55 Tokyo fix and reverse after | DISTINCT - not yet tested (same inventory-risk family as M01 | 1.97 | 1.55 / 3.32 | 2.07 / 2.32 | 518.0 | 1036 / 497.1 | MARGINAL | NOT DETECTABLE WITH AVAILABLE DATA (published gross effect <= MDE80); net edge (gross minus cost) below MDE80 |
| M17 | D | Variance-ratio regime (momentum if VR>1, reversal if VR<1) | DISTINCT - TESTED in phase 3 as H3: falsified (wrong sign) | UNKNOWN | 1.45 / 3.17 | 0.25 / 0.28 | 24854.0 | 49709 / 19708.7 | SUFFICIENT (cost-sized effects detectable) | Effect UNKNOWN. Sample can resolve effects >= 0.25 pips (<= cost 1.45): cost-sized effects are detectable |
| M18 | E | Volume-spike (activity) exhaustion | TESTED in phase 3 as H4: falsified; analogy only | UNKNOWN | 1.44 / 3.16 | 1.28 / 1.44 | 548.0 | 1096 / 933.7 | SUFFICIENT (cost-sized effects detectable) | Effect UNKNOWN. Sample can resolve effects >= 1.28 pips (<= cost 1.44): cost-sized effects are detectable |
| M24 | E | Calendar seasonality (same-slot, day-of-week, Friday squaring) | UNSUPPORTED in FX (equity analogy only) | UNKNOWN | 1.43 / 3.15 | 0.55 / 0.62 | 2000.0 | 4000 / 3771.7 | SUFFICIENT (cost-sized effects detectable) | Effect UNKNOWN. Sample can resolve effects >= 0.55 pips (<= cost 1.43): cost-sized effects are detectable |
| M23 | E | Session-open / session-handoff direction (London/NY open continuation or reversal) | UNSUPPORTED direction (sources show volatility patterns only | UNKNOWN | 1.44 / 3.16 | 1.87 / 2.09 | 400.0 | 800 / 793.5 | MARGINAL | Effect UNKNOWN. NOT DETECTABLE WITH AVAILABLE DATA for effects <= cost (1.44) because MDE80 is 1.87 pips |
| M04 | E | Day-open reversal / previous-day move partly reverses after the NY-close day start | UNSUPPORTED - no credible source found (own hypothesis) | UNKNOWN | 1.92 / 3.89 | 2.21 / 2.48 | 1034.0 | 2068 / 754.8 | MARGINAL | Effect UNKNOWN. NOT DETECTABLE WITH AVAILABLE DATA for effects <= cost (1.92) because MDE80 is 2.21 pips |
| M22 | E | Variants of low-activity-hours / volatility-gated mean reversion | DUPLICATE of tested S002/S009 | UNKNOWN | 1.44 / 3.15 | 1.17 / 1.32 | 1000.0 | 2000 / 1728.7 | SUFFICIENT (cost-sized effects detectable) | Effect UNKNOWN. Sample can resolve effects >= 1.17 pips (<= cost 1.44): cost-sized effects are detectable |
| M27 | E | Volatility-shock reactions (shock-bar continuation/fade, post-spike cooling, vol-of-vol) | DUPLICATE of tested S007; direction unsupported | UNKNOWN | 1.44 / 3.16 | 1.87 / 2.09 | 400.0 | 800 / 793.5 | MARGINAL | Effect UNKNOWN. NOT DETECTABLE WITH AVAILABLE DATA for effects <= cost (1.44) because MDE80 is 1.87 pips |
| M19 | E | Failed-break reversal at prior-day extremes | UNSUPPORTED - tested in phase 3 as H5: falsified | UNKNOWN | 1.44 / 3.15 | 1.08 / 1.21 | 868.0 | 1736 / 1809.2 | SUFFICIENT (cost-sized effects detectable) | Effect UNKNOWN. Sample can resolve effects >= 1.08 pips (<= cost 1.44): cost-sized effects are detectable |
| M25 | E | Cross-pair lead-lag, dispersion and correlation-regime ideas | UNSUPPORTED (no source); S006 tested and rejected | UNKNOWN | 1.43 / 3.15 | 1.29 / 1.44 | 800.0 | 1600 / 1361.6 | SUFFICIENT (cost-sized effects detectable) | Effect UNKNOWN. Sample can resolve effects >= 1.29 pips (<= cost 1.43): cost-sized effects are detectable |
| M29 | E | OHLC/tick_volume microstructure proxies (wick asymmetry, close-location, Amihud-style, realised skew) | UNSUPPORTED proxies (not signed flow) | UNKNOWN | 1.43 / 3.15 | 0.55 / 0.62 | 2000.0 | 4000 / 3771.7 | SUFFICIENT (cost-sized effects detectable) | Effect UNKNOWN. Sample can resolve effects >= 0.55 pips (<= cost 1.43): cost-sized effects are detectable |
| M21 | E | Generic intraday breakout / trend / mean-reversion indicators (Donchian, EMA, Keltner, pivots, inside bars...) | DUPLICATE / generic indicators (tested S004,S005,S011,S012,S | UNKNOWN | 1.43 / 3.15 | 2.1 / 2.36 | 1000.0 | 2000 / 1168.5 | MARGINAL | Effect UNKNOWN. NOT DETECTABLE WITH AVAILABLE DATA for effects <= cost (1.43) because MDE80 is 2.10 pips |
| M28 | E | Volatility compression -> expansion breakouts (NR7, inside bar, Bollinger squeeze, ATR ratio) | DUPLICATE of tested S004/S019 | UNKNOWN | 1.45 / 3.17 | 2.13 / 2.39 | 1200.0 | 2400 / 1638.7 | MARGINAL | Effect UNKNOWN. NOT DETECTABLE WITH AVAILABLE DATA for effects <= cost (1.45) because MDE80 is 2.13 pips |
| M05 | E | EUR/GBP (and AUD/NZD) relative-value mean reversion of the pair spread | UNSUPPORTED - no credible source verified (statistical-arbit | UNKNOWN | 2.43 / 5.65 | 4.03 / 4.52 | 120.0 | 240 / 243.6 | MARGINAL | Effect UNKNOWN. NOT DETECTABLE WITH AVAILABLE DATA for effects <= cost (2.43) because MDE80 is 4.03 pips |
| M26 | E | USD-breadth (common USD factor) fade or continuation | DUPLICATE of M01 (fix) and M20 (factor momentum); S003/S013  | UNKNOWN | 1.35 / 3.02 | 2.77 / 3.11 | 1018.0 | 2036 / 692.0 | INSUFFICIENT | Effect UNKNOWN. NOT DETECTABLE WITH AVAILABLE DATA for effects <= cost (1.35) because MDE80 is 2.77 pips |
| M16 | E | Cost-aware timing overlay (trade only in liquid hours) | OVERLAY - tested in phase 3 as H2 (not a directional mechani | UNKNOWN | - / - | - / - | - | - / - | n/a | Not assessable: required data unavailable (blocked) or not a market mechanism |
| M30 | E | Meta-labelling / risk overlays / volatility-parity sizing | UNSUITABLE (method, not a market mechanism); sizing may not  | UNKNOWN | - / - | - / - | - | - / - | n/a | Not assessable: required data unavailable (blocked) or not a market mechanism |

## 4. Economic viability (Task B)
- **Effect sizes are available in comparable units for only two mechanisms**, both from Krohn et al. (annualised % converted to pips with mean 2023-24 prices, 252 days): EUR post-London +6.87%/yr = 2.95 pips/day and pre-ECB -8.87%/yr = 3.81 pips/day; AUD -7.15%/yr = 1.88 and NZD -8.53%/yr = 2.06 pips/day before the Tokyo fix. Every other mechanism is **UNKNOWN**; none was invented.
- **Minimum gross movement for positive after-cost expectancy** = the modelled cost per trade (base about 1.2-1.9 pips; stressed about 2.2-3.2 pips incl. spread x1.5, slippage and $0.07 commission). Monthly-horizon holds also need swap data (UNMODELLED), and gaps are handled by engine v2.
- Fix mechanism (M01): published EUR gross 2.95 pips vs base cost 1.35 -> net about 1.6 pips per trade in principle, but 2023-24 phase-3 data measured only +0.4 to +0.8 pips gross. Even at the published size, ~1018 trades a year at 0.01 lot would earn about $163.0 a year (**an optimistic upper bound** since it applies the EUR size to all four pairs; AUD/NZD were negative in our data) = 3.26% of $5,000, far below an 8% challenge target.
- Tokyo window (M02): published about 1.97 pips vs base cost 1.55 and stressed 3.32: Class D (not robust to stress).
- **Position size on the provisional $5,000 account:** 0.01 lot = $0.10 per pip; stops of 25-70 pips risk $2.5-7 (0.05-0.14%). Minimum lot is not binding; lot size is NOT increased. The binding constraint is that small per-trade edges times 0.01 lot make tiny dollar results, so statistical significance of a ~1 pip edge would still be economically negligible for a funded-account target.
- **Significance versus usefulness:** the high-N templates (M03 with 7,698 events, M17 with 49,709) can detect effects below cost, which is exactly the regime where a statistically real effect can be worthless; the planted-effect tables show gross effects of 0.5-1.0 pips detected while NET profitability is detected 0% of the time.

## 5. Statistical power (Task C)
Generic MDE (80% power, alpha_adj) by events per year per pair (4 pairs) and holding horizon; cost about 1.4 pips:

| hold bars | events/yr/pair | N | independent N | MDE80 | MDE90 | MDE80 (a=0.05) |
|---|---|---|---|---|---|---|
| 4 | 12 | 96 | 109 | 3.58 | 4.02 | 2.75 |
| 4 | 25 | 200 | 240 | 2.06 | 2.31 | 1.58 |
| 4 | 50 | 400 | 390 | 1.57 | 1.76 | 1.2 |
| 4 | 100 | 800 | 693 | 1.32 | 1.48 | 1.01 |
| 4 | 250 | 2000 | 2178 | 0.75 | 0.84 | 0.57 |
| 4 | 500 | 4000 | 3853 | 0.56 | 0.63 | 0.43 |
| 4 | 1000 | 8000 | 6734 | 0.41 | 0.46 | 0.32 |
| 24 | 12 | 96 | 108 | 8.61 | 9.65 | 6.61 |
| 24 | 25 | 200 | 163 | 6.17 | 6.91 | 4.74 |
| 24 | 50 | 400 | 365 | 4.8 | 5.37 | 3.68 |
| 24 | 100 | 800 | 973 | 2.66 | 2.99 | 2.05 |
| 24 | 250 | 2000 | 1068 | 2.58 | 2.89 | 1.98 |
| 24 | 500 | 4000 | 2285 | 1.81 | 2.03 | 1.39 |
| 24 | 1000 | 5913 | 2495 | 1.76 | 1.97 | 1.35 |
| 96 | 12 | 96 | 127 | 14.09 | 15.79 | 10.82 |
| 96 | 25 | 200 | 164 | 12.6 | 14.12 | 9.67 |
| 96 | 50 | 400 | 271 | 9.26 | 10.37 | 7.11 |
| 96 | 100 | 800 | 500 | 7.38 | 8.27 | 5.67 |
| 96 | 250 | 1432 | 692 | 6.23 | 6.98 | 4.78 |
| 96 | 500 | 1431 | 652 | 6.59 | 7.39 | 5.06 |
| 96 | 1000 | 1430 | 684 | 6.56 | 7.35 | 5.04 |

- A 2-year, 4-pair sample can resolve cost-sized effects (about 1.4 pips) only for short holds (4-8 bars) with at least ~100-250 events per pair-year, and cannot resolve them for 24-96 bar holds at any frequency (the table saturates at 1.8-6.6 pips).
- **NOT DETECTABLE WITH AVAILABLE DATA** (insufficient, not failed): M01 (published 2.95 pips vs MDE80 2.77: borderline; leg E MDE80 4.35 vs 3.77), M06 (88 events, 22 monthly clusters, MDE ~15 pips), M20 (104 monthly changes, 24 clusters, MDE ~111 pips), M05 and M02 marginal.
- **FAILED ECONOMICALLY** (sample powerful enough, net negative): M17 (MDE80 0.25 pips, post-cost -1.48), M19 (MDE80 1.08, post-cost -1.72), M18 (MDE80 1.28, post-cost -1.60). Both statuses come from the phase-3 pre-registered tests.

## 6. Limitations
- Effect sizes in pips exist for only the fixing mechanisms and were converted from annual percentages in institutional indicative quotes of 1999-2019. MDE formulas are slightly optimistic (about 3 points of power at the nominal 80%). Template SDs are unconditional; real event samples can differ. Classes depend on my scoring weights (documented in RESEARCH_PRIORITY_TOP10.md); they are not statistical results. All sources except three were read at abstract level only. FundedNext limits remain unverified secondary figures.

## 7. Decision for pre-registration (Task F)
**No Class A hypothesis exists, therefore no strategy pre-registration was written and nothing was implemented.** The best-supported untested mechanism, M03 (round-number order clustering), is Class B: powered to detect cost-sized effects (MDE80 0.94 pips) but with an UNKNOWN effect size. See RESEARCH_PRIORITY_TOP10.md for its promotion path.
