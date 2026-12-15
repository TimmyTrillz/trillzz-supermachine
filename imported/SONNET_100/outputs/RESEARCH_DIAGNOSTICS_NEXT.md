# RESEARCH DIAGNOSTICS (next phase) - pre-registered event studies, none supported

Everything here is reproducible: `python -I code/diagnostics.py` (guards that NEXT_BATCH_REGISTER.csv still matches its SHA-256 `9398eee9...`), results in NEXT_BATCH_RESULTS.csv; harness power test `code/test_diagnostics.py`. Order of work: snapshot -> engine v2 -> read papers -> register (+ errata) -> diagnostics -> decision. Both 2023 and 2024 had been observed during development, so "consistent in both years" is not independent confirmation.

## 1. Research done (full texts where accessible) and what they do and do not say
| Source | Read | Method details that matter here | Limitation for this project |
|---|---|---|---|
| R17 Krohn, Mueller, Whelan (BoC SWP 2021-48; = R03) | **Full text** (pdftotext of the saved PDF, `research_downloads/`) | 5-min Refinitiv *indicative* bid/ask, 9 USD pairs, 1999-2019. Windows in ET: pre-ECB 02:00-08:15, ECB-London 08:15-11:00, post-London 11:00-17:00. Dollar strengthens pre-ECB-fix, foreign currencies appreciate post-London to NY close (EUR +6.87%/yr, other non-JPY 3.9-6.9%); ~2.5bp/day per leg (about 2.7 pips on EURUSD). Weaker 2014-2019. Reversal portfolios are positive gross but **mostly vanish at full indicative spreads**; positive at 50% of spreads; authors say exploitability by the average trader is "not obvious" | Institutional costs; pre-2020; effect (2-3 pips) is small relative to our retail cost (1.0-1.8 pips) |
| R18 Evans (MPRA 81583; = R15) | Full text, data/method sections and keyword scan (not every proof) | Tick data, 21 pairs, 1-60 minute windows around 16:00: very high volatility and negative serial correlation | Minute-scale; **not testable at M15**; no retail profitability claim |
| R19 Breedon & Ranaldo (SNB WP 2011-04; = R10) | Full text (sections 2.1-2.3, tables) | EBS hourly mid quotes, local hours (Europe 07-15 local = NY+5h; US 08-16 ET; Australia 10-16; Japan 08-15); local currency depreciates in own hours; bid/ask open-to-close strategy profitable **only for EURUSD** (Sharpe 1.3 / 0.9), most other pairs not | Interdealer narrow spreads; data to ~2010; no NZD |
| R07 Lo-MacKinlay | Abstract/summary only (MIT page has no formulas) | VR(q) standard definition used | Equities, weekly; full test statistics not reviewed |
| R11 Heston et al., R01 Ito-Hashimoto | Abstract/summary only | - | Equities / 2006 EBS; H2 and H4 rest on analogies |
| H5 | no source | - | Hypothesis only |

**Correction to my earlier work found while reading R17:** S003 used a 2-hour pre-window and an 8-bar hold at 18:00. The paper's windows are ~6 hours (pre-ECB 09:00-15:15 broker, post-London 18:00-24:00). S003 was therefore a misspecification of the cited mechanism, not a test of it. H1 below tests the paper's actual windows.

**Unsupported assumptions made explicit:** (1) broker time = ET + 7 h all year (inferred from volume peaks and weekly bars, not verified); (2) the paper's USD-quote sign conventions for currencies vs the USD apply to our USD-quote pairs; (3) DST mismatch weeks are excluded (4 windows) but Australian/NZ DST is ignored; (4) bid-only bars with modelled spreads; (5) M15 resolution is sufficient for 6-hour windows; (6) tick_volume as an activity proxy (H4); (7) 20-day / 480-observation VR windows are adequate (H3).

**Timezone check (new):** mean M15 range by broker slot peaks at the **17:00** bar (EURUSD 13.97 pips vs 10.8 at 16:45) and shows no separate spike at 18:00 (9.24) (`audit/h1_slot_range_profile.csv`). 17:00 broker = 10:00 ET, the US data/option-cut hour, which supports broker = ET+7 but means the 4pm-London-fix hour (18:00) has no distinguishable volatility signature at M15. It does not verify the clock.

## 2. Results (post-cost = after engine-v2 base costs; CI = calendar-week block bootstrap, 2,000 resamples)
Cost break-even = mean cost per trade (EUR 1.0, GBP 1.3, AUD 1.3, NZD 1.8 pips base; hour 23/0 spread doubled).

| Hyp | Registered test | n (pooled) | Mean gross (pips) | Cost | Post-cost mean | 2023 / 2024 post-cost | 99% CI post-cost | Implement? |
|---|---|---|---|---|---|---|---|---|
| H1 leg E | Short EURUSD+GBPUSD 09:00-15:15 | 966 | +0.60 | 1.15 | -0.55 | +0.22 / -1.34 | [-3.79, +2.35] | **No** |
| H1 leg L | Long 4 pairs 18:00-24:00 | 1,928 | -0.17 | 1.35 | -1.52 | -0.75 / -2.30 | [-3.70, +0.44] | **No** |
|   (per pair, descriptive) | EURUSD L gross +0.37; GBPUSD L +1.12; AUD L -1.27; NZD L -0.88; EURUSD E +0.77; GBPUSD E +0.42 | | | | | | | |
| H2 overlay | Mean net pips/trade, fills 15:00-18:59 minus others (20 selected configs, 24,817 trades) | 24,817 | diff +0.84 | - | - | +1.63 / +0.12 | diff CI99 [-0.52, +2.19] | **No** (CI includes 0; not consistent) |
| H3 | VR>1 minus VR<1 payoff (predicted positive) | 47,447 hourly trades | diff **-0.078** (wrong sign) | - | - | -0.016 / -0.147 | diff CI99 [-0.29, +0.14] | **No** |
| H3 | Regime-matched hourly rule | 47,447 | -0.04 | 1.44 | -1.48 | -1.45 / -1.50 | [-1.58, -1.37] | **No** |
| H4 | Fade volume spike (>=p99 & range>=1.5 ATR), 4 bars | 1,093 | -0.25 | 1.35 | -1.60 | -2.10 / -0.99 | [-3.47, +0.57] | **No** |
| H4 | Incremental: spike minus low-volume control (gross) | 1,093 vs 2,953 | -1.15 | - | - | -1.74 / -0.47 | diff CI99 [-3.15, +1.11] | **No** (volume adds nothing) |
| H5 | Fade failed break of prior-day extreme, 8 bars | 1,736 | -0.20 | 1.51 | -1.72 | -2.32 / -1.09 | [-2.73, -0.72] | **No** |
|   control | Fade accepted breaks | 1,814 | +0.20 | 1.39 | -1.18 | -1.62 / -0.74 | [-2.33, +0.08] | n/a |

Stress-cost post-cost means are 0.5-1.7 pips worse than the base line in every row (NEXT_BATCH_RESULTS.csv). Overlapping-event robustness rows agree with the non-overlapping primaries.

## 3. Interpretation
- **Effect sizes are at or below modelled costs and statistically undetectable.** The best gross effects are H1: EURUSD/GBPUSD short in European hours (+0.4 to +0.8 pips) and GBPUSD post-London long (+1.1 pips). They have the sign Krohn et al. report but are 2-6x smaller than the paper's ~2.7 pips and smaller than the 1.0-1.3 pip cost; the gross 99% CIs ([-2.6, +3.5] etc.) comfortably include zero and the paper's magnitude. AUD and NZD long post-London are negative (the paper reports positive for all non-JPY currencies), a disagreement worth noting but not testable further here.
- **Power:** post-cost 99% CI half-widths are about 1.0 to 3.1 pips, i.e. the same size as the cost. With this 2-year sample only post-cost edges of roughly 2-3+ pips per trade could be detected. Genuine edges of the size the literature reports (about 1-3 pips gross) are therefore **neither confirmed nor ruled out in gross terms**; they are ruled out as *net* retail-cost strategies in this sample. This is a limitation of the data span, not proof that the effects do not exist.
- **H2:** the descriptive claim (cost per unit of movement is lowest in the overlap hours) holds strongly: mean range/cost is 10.6-11.6 (EURUSD, 15:00-17:59) vs about 2.3-3.4 in 00:00-02:59, `audit/h2_range_cost_by_hour.csv`. But the already-negative-expectancy strategies do not do significantly better in those hours, so the timing filter gives no net edge.
- **H3:** the variance-ratio regime has no predictive power for next-day momentum payoffs here (wrong sign, CI includes 0).
- **H4:** high tick_volume adds no information beyond large range. An unregistered curiosity: low-volume large-range bars have gross +0.90 pips on a 4-bar fade but cost 1.70 (they cluster in rollover hours) -> post-cost -0.80 with CI99 [-1.17, -0.42]. This is exploratory and was not tested as a hypothesis.
- **H5:** failed-break fades lose even before costs; accepted breaks revert slightly more (gross +0.20) but not tradably.
- **Expected-vs-actual counts:** H1 matched the register (about 480 and 960 per year). H5 produced about 870 events per year versus the registered 100-250 - my expectation was low.

## 4. Decision under the pre-registered rule
0 of 5 hypotheses meet the implement rule (`meets_implement_rule = YES` count in NEXT_BATCH_RESULTS.csv: 0). **No new strategy IDs (S021-S024) were implemented or back-tested**; there are no new trials in TRIAL_LEDGER beyond the 89 earlier ones. The planned strategy IDs remain "registered, not implemented - falsified/not supported".

## 5. Harness validity
`audit/diagnostics_tests.txt`: planted +2.0 pip post-cost edge detected (CI99 lower bound 1.39); null, negative, below-cost and low-sample cases not flagged; false-positive rate 0/40 under a zero post-cost edge. Registered number of primary tests is about 9 (H1 two, H2 one, H3 two, H4 two, H5 one, plus the control rows which are not decisions), so the 99% rule is a Bonferroni-style choice.
