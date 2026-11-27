"""Pre-registration of the next hypotheses (S040-S043) BEFORE any diagnostic. Immutable: refuses to overwrite; sha256 recorded."""
import csv, os, hashlib, datetime
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
P = os.path.join(ROOT, "outputs", "PRE_REGISTERED_HYPOTHESES.csv")
if os.path.exists(P): raise SystemExit("already registered")
COST = ("Engine v2 base: spread EURUSD 0.7 / GBPUSD 1.0 / AUDUSD 1.0 / NZDUSD 1.4 pips (x2 at broker hours 23-00), commission $0.07 per 0.01-lot round trip (0.7 pip-equivalent); stress: spread x1.5 + 0.3 pip/side. "
        "Swap not modelled. Event-study break-even = spread + 0.7 pip (EURUSD 1.4, GBPUSD 1.7, AUDUSD 1.7, NZDUSD 2.1). Fixed 0.01 lot; stop 50 pips on any implemented trade (max risk $5 = 0.1% of $5,000); no lot scaling.")
STATS = ("Time-blocked moving-block bootstrap (10-day blocks), 5000 resamples, seed 20261119; 95% two-sided CI (97.5% shown where two primary tests share a family); yearly 2023 vs 2024. "
         "Both years were already observed in development, so 2024 is not a clean out-of-sample test; hypotheses were chosen after seeing earlier results.")
CLOCK = ("Broker clock assumed = New York + 7h (tick-volume profile test in S034_FINAL_ROBUSTNESS supports a NY-aligned, DST-following clock; offset itself unverified). DST rules: US 2nd Sun Mar-1st Sun Nov; UK last Sun Mar-last Sun Oct. "
         "London 16:00 = broker 18:00 normally, 19:00 in mismatch weeks; London 07:00 = broker 09:00 normally, 10:00 in mismatch weeks; 08:00 New York = broker 15:00; 16:00 New York = broker 23:00.")
rows = [
 dict(id="S040", family="Institutional FX dealer intermediation / benchmark-fix hedging (order flow)", name="Post-London-fix foreign-currency appreciation (EURUSD, GBPUSD)",
  economic_explanation="Dealers with constrained balance sheets absorb unconditional client demand for USD at the 4pm London WM/Reuters fix, hedge pre-fix (USD appreciates), and the price reverts after the fix (foreign currencies appreciate vs USD) as inventory is unwound.",
  evidence="Krohn, Mueller & Whelan, Bank of Canada Staff Working Paper 2021-48 (Oct 2021): FULL TEXT read. G9 currencies, 1999-2019, 5-minute data (reference-rate windows in ET): post-London window 11:00-17:00 ET, all currencies except JPY appreciate vs USD; pre-ECB window 02:00-08:15 ET USD appreciates (this is S034 leg A). Order-flow evidence from EBS/Reuters and futures; reversal returns higher in high-volatility periods and declining recently (below ~5% p.a. in last two sample years; trading 'most profits disappear' with costs although the authors state it can remain profitable after costs for bigger players). JF 2024 final version not read; working-paper numbers used.",
  evidence_level="full text (working paper); abstract only for JF 2024 version", data_fields="M15 open, bid; broker time; tz-aware start/end per the clock rule. No other data.",
  timeframe="Intraday window, one trade per day per pair.", signal_definition="BUY base currency vs USD from London 16:00 fix to 16:00 New York (deviation from paper: paper ends 17:00 ET, my end avoids the 23:00-00:59 broker rollover spread doubling).",
  direction="BUY EURUSD and BUY GBPUSD (long foreign currency, short USD). Secondary non-decisive diagnostic: AUDUSD, NZDUSD.",
  exact_parameters=CLOCK + " Event study: mean pips from open(start bar) to open(23:00 bar). If supported: signal bar = start-15min, fill start bar open (18:00 or 19:00 broker), hold = (23 - start_hour)*4 bars (20 or 16), stop 50, target 100, one configuration per supported pair.",
  expected_trade_count="~510 weekdays per pair over 2023-24 (about 1,020 if both pairs implemented).",
  costs=COST, diagnostic_design="Unconditional daily event study per pair with block bootstrap; yearly split; cost break-even.",
  support_criteria="A pair is SUPPORTED only if (a) mean > 0 in BOTH 2023 and 2024, (b) pooled 95% CI lower bound > 0, (c) pooled mean >= pair break-even (EURUSD 1.4, GBPUSD 1.7). Two primary tests, so 97.5% CI also reported; borderline passes are flagged.",
  falsification_criteria="Any criterion failing for a pair = that pair falsified. Strategy economic bar (separate, after implementation): positive net USD in 2023 AND 2024 under base AND stress costs with >=100 trades; otherwise rejected as a strategy even if the event study passes.",
  unsupported_assumptions="Broker-clock mapping; paper sample ends 2019 and reports declining/volatility-dependent effects, 2023-24 FX volatility was comparatively low; EBS-derived effect vs retail bid data; end time deviates from paper (23:00 broker).",
  data_available_now="yes (OHLC)", implementable_by_design="yes", planned_trials="<=2 (one per supported pair)", multiplicity=STATS),
 dict(id="S041", family="Liquidity provision / intraday momentum (market microstructure)", name="Intraday momentum: first half-hour of European day predicts last half-hour of US day (adaptation)",
  economic_explanation="Liquidity providers unwilling to hold inventory overnight trade in the direction of the day's early information near the close, creating a positive first-to-last-half-hour return link (Elaut et al.).",
  evidence="Elaut, Froemmel & Lampaert (2018), J. Financial Markets 37:35-51: ABSTRACT ONLY (full text blocked, HTTP 403). Evidence is for RUB/USD on MICEX (2005-2014), a market with set trading hours; authors say concentration of trading within fixed hours matters and the effect is stronger in crises. NO evidence for 24-hour majors. Extension to EURUSD etc. is my adaptation and is UNSUPPORTED by the source.",
  evidence_level="abstract only; evidence for a different market structure", data_fields="M15 open prices.", timeframe="Daily; half-hour windows.",
  signal_definition="r1 = open(start+30min) - open(start) with start = London 07:00 (broker 09:00, 10:00 in mismatch weeks); r2 = open(23:00) - open(22:30) broker (New York 15:30-16:00).",
  direction="Continuation: traded-direction pips = sign(r1) * r2. Pairs EURUSD, GBPUSD, AUDUSD, NZDUSD pooled by day (days resampled jointly).",
  exact_parameters=CLOCK + " Skip days with |r1| < 0.5 pip. If (unlikely) supported: signal bar 22:15, fill 22:30, hold 2 bars, stop 50, target 100.",
  expected_trade_count="~4 pairs x ~500 days = ~2,000 events.", costs=COST + " A 30-minute trade pays the same 1.4-2.1 pip round trip: break-even is high relative to expected move.",
  diagnostic_design="Predictive event study of sign(r1)*r2; pooled and by pair; block bootstrap over days.",
  support_criteria="SUPPORTED only if pooled 2023>0, 2024>0, pooled 95% CI lower>0 and pooled mean >= average break-even (1.73 pips).", falsification_criteria="Any criterion failing. Expected outcome: fail (typical 30-minute move sd is a few pips; any continuation effect is far below 1.7 pips).",
  unsupported_assumptions="Whole adaptation (24h market, different pair, different sample); half-hour windows chosen by analogy, not tuned.", data_available_now="yes", implementable_by_design="only if criteria pass", planned_trials="0-1", multiplicity=STATS),
 dict(id="S042", family="Cross-market volatility transmission (meteor showers) / volatility forecastability", name="Asian-session volatility predicts European-session volatility (non-directional diagnostic)",
  economic_explanation="Information arrival in one regional market raises volatility in the next (meteor showers), so earlier-session realised volatility improves forecasts of later-session volatility beyond own-market persistence (Engle-Ito-Lin); realised-volatility persistence is well captured by multi-horizon autoregressions (Corsi HAR).",
  evidence="Engle, Ito & Lin (1990, Econometrica 58(3):525-542): ABSTRACT/NBER-abstract only (yen/dollar; NBER WP 2609 PDF is scanned images - text unreadable). Corsi (2009, J. Financial Econometrics 7(2):174-196): abstract only. Neither evidence set concerns directional returns.",
  evidence_level="abstract only", data_fields="M15 log returns converted to pips; realised variance sums over windows.", timeframe="Daily.",
  signal_definition="y_t = log RV of 09:00-15:00 broker window (24 bars) on day t; x_asia_t = log RV of 02:00-08:00 window on day t (known before the target window); HAR controls: log RV_EU,t-1 and mean log RV_EU over t-5..t-1.",
  direction="None (non-directional). Output: coefficient on x_asia (expected > 0) and incremental R2; cross-market secondary: AUDUSD+NZDUSD Asian RV as predictor of EURUSD/GBPUSD European RV.",
  exact_parameters="OLS with pooled days; block bootstrap 10-day blocks; yearly split. No strategy is derived: by design it can at most support volatility filters/cost-vs-move break-even reasoning.",
  expected_trade_count="0 (no trades)", costs="n/a", diagnostic_design="Predictive regression and incremental-R2 comparison M0 (HAR) vs M1 (HAR + Asia).",
  support_criteria="Coefficient on Asia RV > 0 in BOTH years with pooled 95% CI lower bound > 0, for EURUSD and GBPUSD.", falsification_criteria="Coefficient <= 0 in a year or CI includes 0.",
  unsupported_assumptions="Windows mapped to broker time; M15 realised variance is a noisy proxy (no tick data); source evidence from yen/dollar 1980s data.", data_available_now="yes", implementable_by_design="no (non-directional)", planned_trials="0 strategies", multiplicity=STATS),
 dict(id="S043", family="Event-driven (scheduled monetary policy) - BLOCKED", name="Pre-FOMC USD drift conditional on expected policy change",
  economic_explanation="USD tends to appreciate before scheduled FOMC decisions that tighten and depreciate before easing; explained by policy-expectation information and/or compensation for monetary-policy uncertainty.",
  evidence="Karnaukh (working paper) and Borisenko & Pozdeev (working paper): ABSTRACT-LEVEL via search summaries only (PDF HTTP 403). Lee & Wang (Review of Asset Pricing Studies 2025): search summary only. Official FOMC announcement dates VERIFIED from federalreserve.gov (fetched): 2023: Feb 1, Mar 22, May 3, Jun 14, Jul 26, Sep 20, Nov 1, Dec 13; 2024: Jan 31, Mar 20, May 1, Jun 12, Jul 31, Sep 18, Nov 7, Dec 18; no unscheduled meetings listed. 16 events only.",
  evidence_level="abstract-level (secondary summaries)", data_fields="NEEDED BUT MISSING: point-in-time fed funds futures / OIS-implied expected policy change before each meeting (ex-ante direction). Realised decisions are look-ahead and cannot be used to set direction.",
  timeframe="2 days before announcement to 14:00 ET (21:00 broker).", signal_definition="Not defined without ex-ante expectations; no proxy will be invented (previous-decision direction would be an unvalidated proxy and is NOT used).",
  direction="n/a", exact_parameters="n/a", expected_trade_count="0 (blocked); even if data existed, only 16 events in 2 years: no statistical power.", costs="n/a", diagnostic_design="None run. Official dates retained for use as no-trade windows around announcements in future cost/risk studies.",
  support_criteria="n/a (blocked)", falsification_criteria="n/a", unsupported_assumptions="All; data missing.", data_available_now="NO (expectations missing)", implementable_by_design="blocked", planned_trials="0", multiplicity="n/a"),
]
cols = list(rows[0].keys())
with open(P, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(rows)
h = hashlib.sha256(open(P, "rb").read()).hexdigest()
open(os.path.join(ROOT, "outputs", "PRE_REGISTERED_HYPOTHESES.sha256"), "w").write(f"{h}  PRE_REGISTERED_HYPOTHESES.csv\nregistered_utc={datetime.datetime.utcnow().isoformat()}Z BEFORE any S040-S042 diagnostic or backtest was executed\n")
print(h)
