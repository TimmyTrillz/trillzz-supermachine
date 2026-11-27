"""Generates NEW_RESEARCH_EVIDENCE.md and UPDATED_FINAL_STATUS.md from executed results (numbers computed). Run last, from workspace root."""
import os, sys, json, csv, hashlib
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); OUT = os.path.join(ROOT, "outputs")
D = json.load(open(os.path.join(OUT, "data_checks", "diagnostics_new.json"))); RB = json.load(open(os.path.join(OUT, "data_checks", "s034_robustness.json")))
REG = open(os.path.join(OUT, "PRE_REGISTERED_HYPOTHESES.sha256")).read().split()
ledger = list(csv.DictReader(open(os.path.join(OUT, "TRIAL_LEDGER.csv"))))
nres = sum(1 for _ in csv.DictReader(open(os.path.join(OUT, "NEW_RESULTS.csv"))))
s40 = {r["scenario"]: r for r in ledger if r["strategy_id"] == "S040"}
s40sig = hashlib.sha256(open(os.path.join(OUT, "signals", "S040.csv"), "rb").read()).hexdigest()
def f(v): return f"{v['n']} | {v['mean']} | {v['sd']} | {v['t_naive']} | [{v['ci95'][0]}, {v['ci95'][1]}] | [{v['ci975'][0]}, {v['ci975'][1]}] | {v['y2023']['mean']} (n={v['y2023']['n']}) | {v['y2024']['mean']} (n={v['y2024']['n']}) | {v['break_even_pips']}"
R0 = RB["results"]["T0_original"]["all_weeks"]
M = f"""# NEW RESEARCH EVIDENCE (phase after S034 final falsification)

Pre-registration: `PRE_REGISTERED_HYPOTHESES.csv` sha256 `{REG[0]}` ({REG[1].replace('registered_utc=', '')}), written before any S040-S042 diagnostic or backtest; every script asserts the hash. 2023-2024 data only; no 2025-26 data opened; no live trading; no paid services. Engine v1 and v2 both recoverable (`engine.py`, `engine_v2.py`; v2 used for all new strategy trials).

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
- Original schedule: {R0['n']} trades, base net ${R0['base']['net_usd']}, stress net ${R0['stress']['net_usd']}; -1h clock: ${RB['results']['T1_minus1h']['all_weeks']['base']['net_usd']} base; +1h: ${RB['results']['T2_plus1h']['all_weeks']['base']['net_usd']} base; timezone-aware: ${RB['results']['T3_tz_aware']['all_weeks']['base']['net_usd']} base (${RB['results']['T3_tz_aware']['all_weeks']['stress']['net_usd']} stress). Excluding DST-mismatch weeks the original and timezone-aware schedules coincide at ${RB['results']['T0_original']['excl_mismatch_weeks']['base']['net_usd']} base. All stress results negative.
- Reconciliation of 1.89 gross pips vs 0.125 net pip: {', '.join(f'{v}' for _, v in RB['recon'])} pips at steps (diagnostic -> same days -> actual exit -> stop/target -> spread -> commission); costs (1.4 pips) and stop/exit mechanics account for the gap.
- **Verdict (frozen): S034 rejected.** The result is noise-level around zero and flips sign with ~35 trades' scheduling.

## 4. Diagnostics for the new hypotheses
### S040 post-London-fix BUY (broker start 18:00, 19:00 in mismatch weeks; end 23:00; gross pips per trade)
| Pair | n | mean | sd | naive t | 95% CI | 97.5% CI | 2023 | 2024 | break-even |
|---|---|---|---|---|---|---|---|---|---|
""" + "\n".join(f"| {s} | {f(v)} |" for s, v in D["S040"].items()) + f"""

Pre-registered verdicts: EURUSD NOT supported (95% CI includes 0; mean 1.06 < 1.4 break-even). GBPUSD passed all four criteria (2023 and 2024 positive, 95% CI lower bound +0.056 pip, mean 1.96 >= 1.7), but only just: the 97.5% interval (two primary tests) includes 0, the effect is concentrated in 2023 (3.44) with 2024 at 0.48 pip, below the 1.7 pip cost hurdle. AUD/NZD (secondary) show nothing, consistent with the paper's weaker non-European currencies.

### S041 intraday momentum (adaptation; evidence for a different market)
Pooled by day: n={D['S041']['pooled_by_day']['n']}, mean {D['S041']['pooled_by_day']['mean']} pips (continuation-signed), 95% CI [{D['S041']['pooled_by_day']['ci95'][0]}, {D['S041']['pooled_by_day']['ci95'][1]}], 2023 {D['S041']['pooled_by_day']['y2023']['mean']}, 2024 {D['S041']['pooled_by_day']['y2024']['mean']}: **NOT supported**; the sign is slightly negative in both years and in 3 of 4 pairs. Consistent with the source's own caveat that the effect belongs to set-hours markets.

### S042 volatility transmission (non-directional)
| Target | n days | b(Asia RV) own pair [95% CI] | 2023 / 2024 | delta R2 over HAR (in-sample) | cross-pair b (AUD+NZD Asia RV) | 2023 / 2024 |
|---|---|---|---|---|---|---|
""" + "\n".join(f"| {t} | {v['n']} | {v['own_asia']['b_asia']} [{v['own_asia']['ci95'][0]}, {v['own_asia']['ci95'][1]}] | {v['own_asia']['by_year']['2023']} / {v['own_asia']['by_year']['2024']} | {v['own_asia']['delta_r2_insample']} (HAR R2 {v['own_asia']['r2_har']}) | {v['cross_asia(AUD+NZD)']['b_asia']} [{v['cross_asia(AUD+NZD)']['ci95'][0]}, {v['cross_asia(AUD+NZD)']['ci95'][1]}] | {v['cross_asia(AUD+NZD)']['by_year']['2023']} / {v['cross_asia(AUD+NZD)']['by_year']['2024']} |" for t, v in D["S042"].items()) + f"""

Pre-registered criteria met for both pairs: Asian-session realised volatility predicts European-session volatility beyond a daily+weekly HAR baseline, positive in both years, and the AUD/NZD cross-pair predictor is also positive (cross-market transmission). Caveats: in-sample; M15 realised variance is a noisy proxy; part of the effect may be common news-day clustering rather than transmission per se; evidence base is abstract-level. **This is a volatility-forecasting result, not a trading strategy**; it could be used for cost-versus-expected-move filters or risk gating of other ideas, which would be a separate pre-registered study.

### S043 pre-FOMC drift: BLOCKED
No ex-ante policy-expectation data; only 16 events. No proxy used. Verified official FOMC dates are kept for future no-trade-window risk filters.

## 5. Strategy trial (only the supported pair)
S040 GBPUSD, one configuration (BUY at London 16:00 fix, stop 50, target 100, exit 23:00 broker, 0.01 lot, engine v2); signals `signals/S040.csv` (sha256 `{s40sig[:16]}...`), 518 trades.
| Scenario | net 2023 | net 2024 | total net | PF | verdict |
|---|---|---|---|---|---|
| base | ${s40['base']['net_2023']} | ${s40['base']['net_2024']} | ${s40['base']['net_total']} | {s40['base']['pf_total']} | FAIL (2024 negative) |
| stress | ${s40['stress']['net_2023']} | ${s40['stress']['net_2024']} | ${s40['stress']['net_total']} | {s40['stress']['pf_total']} | FAIL (2024 negative, total negative) |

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
"""
open(os.path.join(OUT, "NEW_RESEARCH_EVIDENCE.md"), "w", encoding="utf-8").write(M)

n_cfg = len({(r["strategy_id"], r["variant"]) for r in ledger})
U = f"""# UPDATED FINAL STATUS (after S034 final falsification and new research phase)

Model: Sonnet 5.5 (`claude-sonnet-5-5`). Challenge not complete; target 100 is not supportable with current data. Earlier status files (`FINAL_STATUS.md`, snapshots) are preserved unchanged.

## Counts
| Item | Number |
|---|---|
| Strategy IDs fully implemented and tested | **32** (S001-S030, S034, S040) |
| Pre-registered, diagnostics-only or blocked this phase | S041 (tested, failed), S042 (tested, supported, non-directional), S043 (blocked) |
| Distinct ideas / mechanism families | 32 ideas / 7 families (S034 and S040 belong to the clock-time / fix-flow family with S006, S008, S013, S020, S021, S030) |
| Strategy configurations (ledger) | {n_cfg}; {len(ledger)} ledger rows (original 180 rows untouched; 2 rows S034 + 2 rows S040 appended) |
| Records this phase in NEW_RESULTS.csv | {nres} (S034 robustness x 16, diagnostics, strategy backtests) |
| Validated profitable strategies | **0** |
| Candidates recommended for referee holdout | **0** |
| 2025-26 data / other workspace accessed | none |

## Executed this phase
1. **Snapshot** `snapshots/pre_s034final_20261119/` (209 files + SHA-256 list) taken before changes; afterwards 208 identical, the ledger changed only by appended rows; RESEARCH_LOG.csv appended with R13-R19 after the check (old rows unchanged). Engine v1 and v2 files unchanged and recoverable.
2. **S034 final robustness** (frozen signals reproduced exactly; engine v2, identical costs): tick-volume test supports a DST-aligned NY-type broker clock; reconstructed intended hours in UTC/London/New York; tested original schedule, -1h, +1h, timezone-aware, each with and without DST-mismatch weeks; reconciled 1.89 gross pips to 0.125 net pip (costs 1.4 pips + stop/exit mechanics). All schedules within noise of zero at base cost and negative at stress. **S034 rejected, frozen** (`S034_FINAL_ROBUSTNESS.md`).
3. **Research**: Krohn et al. working paper read in full (windows, sign, mechanism, declining/volatility-dependent effect); Elaut et al., Engle-Ito-Lin, Corsi, FOMC literature, Mancini et al. at abstract level; official FOMC dates fetched. Mechanism-by-data matrix in `NEW_RESEARCH_EVIDENCE.md`.
4. **Pre-registration** (sha256 `{REG[0][:16]}...`) of S040-S043 before any test; S043 registered as blocked.
5. **Diagnostics/backtests**: S040 EURUSD not supported; S040 GBPUSD passed borderline (95% CI lower bound +0.056 pip; 97.5% CI includes 0) -> implemented once: base +${s40['base']['net_total']} (2023 +${s40['base']['net_2023']}, 2024 ${s40['base']['net_2024']}), stress ${s40['stress']['net_total']} -> **FAIL economic bar**. S041 failed. S042 supported as volatility-forecast evidence (non-directional).

## Passed / failed
- PASSED: S042 volatility-transmission diagnostic (non-directional); S040 GBPUSD pre-registered event-study criteria (borderline).
- FAILED: S034 (frozen rejection), S040 strategy economics (2024 negative; stress negative), S040 EURUSD, S041, and earlier S035/S036/S037/S039.
- BLOCKED: S043 pre-FOMC (no expectations data); carry, VRP, equity/bond transmission, order flow, liquidity measures (missing datasets).

## Limitations
Both years observed before registration; constant-spread cost model; swap not modelled; broker clock assumed; working-paper/abstract-level sources for several items; multiple testing not corrected.

## Referee holdout
No candidate qualifies; `TOP_FIVE_FROZEN.json` stays empty. S030, S034 and S040 are weak watchlist items at most; none should be described as profitable.

## Next highest-value experiment
Obtain real bid/ask (or broker spread/commission) history for EURUSD/GBPUSD in the 09:00-15:00 and 18:00-23:00 broker windows and re-score S034/S040 cost break-even honestly; in parallel, a pre-registered use of the S042 volatility forecast as a cost-vs-expected-move filter on existing signals (a conditioning study, not a new discovery). Do not generate more M15 indicator variants.

## Continuation checklist
- [ ] Do not rerun or tune S034/S040; they are frozen.
- [ ] Request DATA_REQUIREMENTS #5 (bid/ask or spread history) and #2 (rates/swaps) from the user.
- [ ] Re-score S001-S040 under engine v2 in a single comparison table.
- [ ] Read Krohn et al JF 2024, Elaut et al and Moskowitz et al in full before citing as support.
"""
open(os.path.join(OUT, "UPDATED_FINAL_STATUS.md"), "w", encoding="utf-8").write(U)
print("docs ok", n_cfg, len(ledger), nres)
