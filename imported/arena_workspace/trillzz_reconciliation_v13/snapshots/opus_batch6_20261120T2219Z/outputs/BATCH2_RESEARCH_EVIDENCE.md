# Batch 2 research evidence

Compiled 2026-11-20 by claude-opus-5-5, **before** any batch-2 P&L was computed. Sources are logged as R019-R030 in
RESEARCH_LOG.csv.

## How sources were read
| Source | What was read | Method access |
|---|---|---|
| Mueller, Tahbaz-Salehi & Vedolin (2017) | SRC Discussion Paper 54 (Jan 2016) full text, decoded locally from the PDF with a stdlib script | **Methods and tables read** |
| Evans (2018) "Forex trading and the WMR Fix" | MPRA 81583 and 60171 PDFs fetched, but the body text could not be decoded (embedded fonts); abstract and working-paper excerpts via search | **Abstract-level only** |
| Marsh, Panagiotou & Payne (2017 WP) | Search summary of the Norges Bank-hosted PDF | Abstract-level only |
| Evans & Lyons (2008) | Bibliographic record and abstract | Abstract-level only |
| Andersen, Bollerslev, Diebold & Vega (2003) | Bibliographic record and abstract | Abstract-level only |
| Krohn, Mueller & Whelan (2018 WP) "FX premia around the clock" | Fetch refused (HTTP 403) | **Not read** |
| Dao (WP) "weekend overreaction in spot FX" | Repository link redirects to a root page | **Not read** |
| Raza, Marshall & Visaltanachoti (2014, JIMF) | Search summary | Abstract-level only |
| Lustig, Roussanov & Verdelhan (2011); Ranaldo & Söderlind (2010) | Bibliographic records | Citation only |

Methods read directly from Mueller et al. (DP 54):
- **Data:** Olsen & Associates interbank indicative bid/ask quotes, G10 vs USD, sampled at 5 minutes, 1994-2010, with
  135 scheduled FOMC announcements.
- **Measurement:** daily returns sampled at 4pm London, 2:15pm New York and 4pm New York. The pre/post split runs
  from 4pm the day before to 2:15pm (or the exact statement time), then to 4pm.
- **Table 1, 4pm-NY sampling, announcement days:** AUD 21.76 bp (t 2.72), EUR 9.98 (t 1.66), GBP 15.22 (t 2.94),
  NZD 20.27 (t 2.50). Non-announcement days: about 0-1.2 bp.
- **Timing:** about 75% of the day's return comes before 2:15pm. Pre-announcement returns differ significantly from
  non-announcement days; post-announcement returns do not.
- **Costs and other banks:** the authors report Sharpe ratios up to 0.5 after bid-ask adjustment (their Table 8).
  There is no significant effect for central banks other than the BoJ.

## Hypotheses that qualified for testing (3)

### S011: FOMC-day short-USD premium
- **Mechanism:** constrained financial intermediaries demand compensation for bearing monetary-policy uncertainty, so
  foreign currencies earn excess returns against USD on announcement days, mostly before the statement.
- **Source:** Mueller-Tahbaz-Salehi-Vedolin 2017 (R019), methods read. FOMC dates come from the Federal Reserve
  calendar (R020).
- **Falsifiable causal test:** BUY XXXUSD from broker 01:00 to the 14:00 ET statement on the 16 scheduled 2023-24
  statement days. The premium predicts gross mean > 0. Zero or negative gross mean falsifies it for 2023-24.
- **Data required:** FOMC calendar (public a year ahead), M15 bars, and a clock mapping. All available.
- **Support:** DIRECT: same mechanism and the same four pairs, all individually positive in the paper. INDIRECT: none
  needed. UNSUPPORTED: persistence after 2010 (the paper's sample ends there), the 01:00-broker entry (the paper
  samples from 4pm NY the day before; that entry is tested as variant 2), and the 2023-24 hiking/holding regime (the
  paper finds the effect is strongest under easing).
- **Relevance:** AUD, NZD and GBP have the largest t-stats in the paper; EUR is weaker.
- **Can the history measure it after costs?** Barely. 16 events x 4 pairs = 64 trades, highly correlated within each
  day, so there are effectively 16 observations. At the paper's ~15 bp (~10 pips on EURUSD, ~10 pips on AUDUSD at
  0.65) the edge is about 5x BASE cost, so a real effect of that size would show. A t-stat above 2 with 16 effective
  observations requires a very consistent effect.

### S012: US 08:30 ET data-shock continuation
- **Mechanism:** after a macro surprise, dealers keep transmitting the news through order flow over the following
  period, so the price adjustment is not instantaneous.
- **Sources:** Evans & Lyons 2008 (R021): roughly two-thirds of news impact is transmitted via order flow.
  **Contrary:** Andersen et al. 2003 (R022): surprises produce quick conditional-mean jumps.
- **Falsifiable causal test:** a large directional 08:30-ET bar (range >= 3x its own prior-20-day median, body >= 50%
  of range) predicts the same-sign return over the next 2 hours. Zero or negative gross mean falsifies it.
- **Data required:** M15 bars and clock only. Price reveals the surprise itself; consensus data is NOT needed or used.
- **Support:** INDIRECT only. The 2-hour continuation at M15 is an unsupported assumption, and the minute-level
  evidence (ABDV) points against it.
- **Relevance:** US data move all four USD pairs. Days with shocks: about 135 signals over 2 years.
- **Can it measure an after-cost edge?** Moderately: 56-79 trades a year, and ATR-scaled stops give a cost/target
  ratio around 10%.

### S013: Month-end London-fix pre-move reversal
- **Mechanism:** month-end hedging and rebalancing orders executed at the 4pm WM/R fix are large, predictable and
  price-insensitive. Pre-fix price pressure, including dealer pre-positioning, partly reverses after the fix.
- **Sources:** Evans 2018 (R023): negative serial correlation of pre- vs post-fix changes, particularly on the last
  trading day of the month. Marsh-Panagiotou-Payne 2017 WP (R024): pre-fix positions unwound during the fix.
  Melvin-Prins 2015 (R005) for the month-end hedging motive.
- **Falsifiable causal test:** on the last trading day of each month, trading against the 15:00-16:00 London move from
  16:00 to 17:00 London has gross mean > 0. Month-end should beat the all-days variant.
- **Data required:** calendar, M15 bars, clock. Available. (The equity-return conditioning of S004 is still not
  available and not used.)
- **Support:** DIRECT for the sign pattern, at abstract level (window lengths and magnitudes in Evans could NOT be
  verified). UNSUPPORTED: our 1-hour windows; post-2015 persistence after the fix window was widened to 5 minutes.
- **Relevance:** Evans covers 21 currencies including these four (per abstract).
- **Can it measure an after-cost edge?** Weakly: 24 month-ends x 4 pairs, about 48 trades a year, correlated
  within each day.

## Registered but blocked (3)
| ID | Mechanism | Source | Why blocked |
|---|---|---|---|
| S014 | Carry / interest differential | Lustig-Roussanov-Verdelhan 2011 RFS (R025) | No point-in-time rates, forward points or broker swap rates |
| S015 | Commodity terms-of-trade -> AUD/NZD | Chen & Rogoff 2003 (R026; **citation unverified** this session) | No commodity price series |
| S016 | Safe-haven USD in risk-off | Ranaldo & Söderlind 2010 RoF (R027; findings not retrieved) | No VIX or equity data |

## Screened out before registration (no ID consumed)
| Tag | Idea | Why not tested |
|---|---|---|
| X01 | Turn-of-month USD seasonality | Contrary evidence: an Emerald/RePEc study of 20 USD pairs (1995-2014) finds no exploitable turn-of-month effect (R028); the practitioner claim of decay is not peer-reviewed. Testing it anyway would be data-mining against the evidence. |
| X02 | Weekly cross-sectional reversal | Contrary: Raza et al. 2014 JIMF find weekly **momentum**, not reversal (R029). Weekly cross-sectional momentum is already S008's variant 2 (5-day lookback), so it is not a new mechanism. |
| X03 | "FX premia around the clock" hour-of-day premia | Methods not readable (HTTP 403). The published sibling paper is already the basis of S003. |
| X04 | Weekend overreaction reversal | Only a working paper, and its methods could not be read. Too weak to justify a test. |
| X05 | ECB / BoE / RBA / RBNZ announcement-day premium | Mueller et al. find **no significant effect** for non-Fed central banks (except BoJ, which is outside our pairs) |
| X06 | Dollar-factor residual reversal | Verdelhan 2018 (R030) is contemporaneous factor structure, not predictive. The reversal step is unsupported and the family overlaps S007 (relative value). |

## Honest count
Batch 2 has **3** testable, genuinely distinct mechanisms, not 10. Three more are registered as blocked by data, and six
were screened out. Padding the batch to 10 would mean parameter variants or contradicted ideas.
