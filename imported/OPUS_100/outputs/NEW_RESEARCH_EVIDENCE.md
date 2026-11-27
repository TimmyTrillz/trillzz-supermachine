# NEW RESEARCH EVIDENCE (phase after S034 final falsification)

Pre-registration: `PRE_REGISTERED_HYPOTHESES.csv` sha256 `427e013a52b283e5ea6e472292203cd10c21e79aa31e6fa1a892ac9f7b9e91a4` (PRE_REGISTERED_HYPOTHESES.csv), written before any S040-S042 diagnostic or backtest; every script asserts the hash. 2023-2024 data only; no 2025-26 data opened; no live trading; no paid services. Engine v1 and v2 both recoverable (`engine.py`, `engine_v2.py`; v2 used for all new strategy trials).

## 0. Honest framing
- Both years were already observed in earlier development; hypotheses were chosen after seeing earlier results; 2024 is not a clean out-of-sample test.
- Reading an abstract or even a full paper shows that a pattern existed in the authors' sample; it does not show that a retail M15 rule is profitable after costs.
- Multiplicity: this phase ran 3 testable pre-registered hypotheses with 6 decisive primary statistics (S040 EURUSD, S040 GBPUSD, S041 pooled, S042 EURUSD, S042 GBPUSD, plus S034 robustness as sensitivity). Intervals are not multiplicity-corrected (97.5% intervals are shown for the two S040 tests).

## 1. What was read (and how far)
| Source | Retrieved | What it establishes | Limitations that matter here |
|---|---|---|---|
| Krohn, Mueller & Whelan, BoC SWP 2021-48 (Oct 2021) | **Full text** (author list now verified) | G9 currencies, 1999-2019, 5-minute data. USD appreciates ahead of the Tokyo, ECB and London fixes and reverts: window 02:00-08:15 ET (pre-ECB fix) foreign currencies depreciate; 11:00-17:00 ET (post-London fix) all currencies except JPY appreciate; the ECB-to-London window has no clear pattern. Mechanism: dealers hedge unconditional USD demand at fixes (order-flow evidence on EBS/Reuters and futures); reversals are larger in high-volatility periods; profits decline recently (below ~5% p.a. in the last two sample years); authors say most trading profits disappear after transaction costs, though trading can stay profitable for large players. | Working-paper version (JF 2024 not read); inter-dealer data and sample end 2019; effect weaker in low volatility, and FX volatility in 2023-24 was comparatively low; broker-clock/DST mapping is mine. |
| Elaut, Froemmel & Lampaert, J. Financial Markets 37 (2018) | Abstract only (403) | First-to-last half-hour return link in RUB/USD (MICEX 2005-14), attributed to liquidity providers avoiding overnight inventory; needs set trading hours. | No evidence for 24-hour majors; my application is an unsupported adaptation. |
| Engle, Ito & Lin, Econometrica 58(3) (1990) | Abstract only (NBER PDF is scanned images) | Volatility spills over between regional markets ('meteor showers') in yen/dollar. | 1980s single pair; volatility not direction. |
| Corsi, J. Financial Econometrics 7(2) (2009) | Abstract only | HAR model: realised volatility explained by daily/weekly/monthly averages. | Equity-index based; I use a simplified daily+weekly version on M15 data. |
| Karnaukh WP; Borisenko & Pozdeev WP; Lee & Wang, RAPS 2025 | Search summaries only (PDF 403) | Pre-FOMC dollar drift whose sign depends on expected policy changes. | Needs ex-ante expectations (missing); secondary-source level. |
| Mancini, Ranaldo & Wrampelmeyer, J. Finance 68(5) (2013) | Abstract only | FX liquidity differs by pair, co-moves, and is priced in carry returns. | Needs high-frequency quotes (missing). |
| Federal Reserve FOMC calendar (official page) | **Fetched** | 16 scheduled announcement dates in 2023-24 (listed in the register); no unscheduled meetings. | Dates only. |
| Earlier phases | Full text: Breedon & Ranaldo, Baltas & Kosowski, Moreira & Muir, Verdelhan (2013 draft); Menkhoff et al partial | see RESEARCH_DIAGNOSTICS_NEXT.md | Moskowitz et al not retrieved. |

**Update to earlier research notes:** Krohn et al's full text clarifies that my earlier S008 (momentum/reversal at 17:15-17:30 broker) did not correspond to the paper's strongest legs; the two legs the paper documents for Europe are pre-ECB-fix foreign-currency depreciation (= S034 leg A, now with a mechanism) and post-London-fix appreciation (= S040).

## 2. Mechanism map: testable with current OHLC vs missing data
| Requested area | Testable with current OHLC? | Missing dataset(s) | What was done | Result |
|---|---|---|---|---|
| Institutional FX liquidity / order flow | Only time-window consequences of order flow (fix windows) | Signed order flow, bid/ask ticks, quote depth (Mancini et al. liquidity measures) | S040 post-London-fix leg | EURUSD not supported; GBPUSD borderline pass, economic bar failed (below) |
| Cross-market return transmission | Within-FX only (4 pairs) | Equity, bond, commodity, rates series | S042 volatility transmission (Asia -> Europe, own and AUD/NZD cross-pair); earlier S014/S028 return transmission failed | Volatility transmission supported (non-directional); no direction |
| Volatility risk premium / volatility targeting | Realised-volatility forecasting only; targeting limited by fixed 0.01 lot (no scaling allowed) | Option-implied volatility (VRP) | S042; earlier S036 gate failed | Forecasting evidence yes; no tradable VRP |
| Currency momentum and carry | Momentum yes (tested: S035/S039 failed); carry no | Interest-rate differentials, forward points, swaps | none new | carry BLOCKED |
| Session-specific price behaviour | Yes | - | S034 audit, S040, S041 | S034 rejected; S040 fails economics; S041 null |
| Event-driven with point-in-time information | Event *times* only | Consensus/expectations (e.g. fed funds futures), vintage macro data | S043 registered as BLOCKED; official FOMC dates verified | not tested; no proxy invented |

## 3. S034 final robustness (summary; full detail in `S034_FINAL_ROBUSTNESS.md`)
- Frozen S034 signals reproduce exactly (sha256 `fc80930e62047080...`). Tests used engine v2 with identical costs.
- Tick-volume profile test supports a DST-aligned New-York-type broker clock (summer/winter profiles correlate 0.97-0.98 at lag 0 versus ~0.79 at +-1 hour); the offset itself remains an assumption.
- Original schedule: 519 trades, base net $6.47, stress net $-41.14; -1h clock: $-42.93 base; +1h: $-17.6 base; timezone-aware: $-1.17 base ($-48.72 stress). Excluding DST-mismatch weeks the original and timezone-aware schedules coincide at $4.94 base. All stress results negative.
- Reconciliation of 1.89 gross pips vs 0.125 net pip: 1.886, 1.833, 1.848, 1.559, 0.825, 0.125 pips at steps (diagnostic -> same days -> actual exit -> stop/target -> spread -> commission); costs (1.4 pips) and stop/exit mechanics account for the gap.
- **Verdict (frozen): S034 rejected.** The result is noise-level around zero and flips sign with ~35 trades' scheduling.

## 4. Diagnostics for the new hypotheses
### S040 post-London-fix BUY (broker start 18:00, 19:00 in mismatch weeks; end 23:00; gross pips per trade)
| Pair | n | mean | sd | naive t | 95% CI | 97.5% CI | 2023 | 2024 | break-even |
|---|---|---|---|---|---|---|---|---|---|
| AUDUSD | 510 | -0.195 | 17.641 | -0.25 | [-1.525, 1.093] | [-1.715, 1.257] | 0.031 (n=255) | -0.422 (n=255) | 1.7 |
| NZDUSD | 510 | 0.251 | 15.477 | 0.37 | [-1.001, 1.462] | [-1.175, 1.649] | 0.647 (n=255) | -0.145 (n=255) | 2.1 |
| EURUSD | 510 | 1.059 | 19.891 | 1.2 | [-0.613, 2.393] | [-0.868, 2.616] | 1.864 (n=255) | 0.254 (n=255) | 1.4 |
| GBPUSD | 510 | 1.962 | 25.586 | 1.73 | [0.056, 3.697] | [-0.231, 3.963] | 3.44 (n=255) | 0.483 (n=255) | 1.7 |

Pre-registered verdicts: EURUSD NOT supported (95% CI includes 0; mean 1.06 < 1.4 break-even). GBPUSD passed all four criteria (2023 and 2024 positive, 95% CI lower bound +0.056 pip, mean 1.96 >= 1.7), but only just: the 97.5% interval (two primary tests) includes 0, the effect is concentrated in 2023 (3.44) with 2024 at 0.48 pip, below the 1.7 pip cost hurdle. AUD/NZD (secondary) show nothing, consistent with the paper's weaker non-European currencies.

### S041 intraday momentum (adaptation; evidence for a different market)
Pooled by day: n=509, mean -0.168 pips (continuation-signed), 95% CI [-0.451, 0.105], 2023 -0.125, 2024 -0.21: **NOT supported**; the sign is slightly negative in both years and in 3 of 4 pairs. Consistent with the source's own caveat that the effect belongs to set-hours markets.

### S042 volatility transmission (non-directional)
| Target | n days | b(Asia RV) own pair [95% CI] | 2023 / 2024 | delta R2 over HAR (in-sample) | cross-pair b (AUD+NZD Asia RV) | 2023 / 2024 |
|---|---|---|---|---|---|---|
| EURUSD | 516 | 0.356 [0.265, 0.434] | 0.359 / 0.327 | 0.0966 (HAR R2 0.264) | 0.235 [0.141, 0.318] | 0.295 / 0.149 |
| GBPUSD | 516 | 0.33 [0.239, 0.397] | 0.27 / 0.349 | 0.0769 (HAR R2 0.244) | 0.306 [0.201, 0.387] | 0.269 / 0.306 |

Pre-registered criteria met for both pairs: Asian-session realised volatility predicts European-session volatility beyond a daily+weekly HAR baseline, positive in both years, and the AUD/NZD cross-pair predictor is also positive (cross-market transmission). Caveats: in-sample; M15 realised variance is a noisy proxy; part of the effect may be common news-day clustering rather than transmission per se; evidence base is abstract-level. **This is a volatility-forecasting result, not a trading strategy**; it could be used for cost-versus-expected-move filters or risk gating of other ideas, which would be a separate pre-registered study.

### S043 pre-FOMC drift: BLOCKED
No ex-ante policy-expectation data; only 16 events. No proxy used. Verified official FOMC dates are kept for future no-trade-window risk filters.

## 5. Strategy trial (only the supported pair)
S040 GBPUSD, one configuration (BUY at London 16:00 fix, stop 50, target 100, exit 23:00 broker, 0.01 lot, engine v2); signals `signals/S040.csv` (sha256 `bb9d7e438ff95b3a...`), 518 trades.
| Scenario | net 2023 | net 2024 | total net | PF | verdict |
|---|---|---|---|---|---|
| base | $43.47 | $-34.2 | $9.27 | 1.019 | FAIL (2024 negative) |
| stress | $16.58 | $-61.57 | $-44.99 | 0.914 | FAIL (2024 negative, total negative) |

The economic bar (positive in 2023 AND 2024 under base AND stress) is failed. The event-study pass therefore does not translate into a strategy.

## 6. Limitations
- Constant-spread cost model; swap not modelled; broker clock offset and DST are assumptions; Frankfurt (CET) vs London timing not separately tested.
- Working-paper results cited; JF 2024 version not read. Several sources abstract-level only.
- Multiple testing and prior exposure to both years limit every positive-looking statistic.
- S042's in-sample regression is not an out-of-sample forecast test.

## 7. What would advance this research most
1. Real EURUSD/GBPUSD bid/ask or broker spread history by time of day: fix-window effects of ~1-2 pips live or die on the cost model (DATA_REQUIREMENTS #5/#6).
2. Interest-rate differentials and swap tables (carry/momentum, overnight costs); point-in-time policy-expectation data (S043).
3. A pre-registered out-of-time test of S040/S034 on data the referee holds, only if costs are verified; no further variants will be generated from this development sample.
