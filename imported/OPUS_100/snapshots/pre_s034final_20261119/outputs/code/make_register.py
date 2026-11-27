"""Writes NEXT_BATCH_REGISTER.csv (pre-registration) and its SHA-256 BEFORE any diagnostic or backtest of these ideas is run.
Run once. Re-running refuses to overwrite an existing register (immutability)."""
import csv, os, hashlib, datetime
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
P = os.path.join(ROOT, "outputs", "NEXT_BATCH_REGISTER.csv")
if os.path.exists(P): raise SystemExit("register already exists - pre-registration is immutable")

COMMON_COST = ("Engine v2 base: spread EURUSD 0.7/GBPUSD 1.0/AUDUSD 1.0/NZDUSD 1.4 pips (x2 at broker hours 23-00), commission $0.07 per 0.01-lot round trip; "
               "stress: spread x1.5 + 0.3 pip slippage per side. Swap NOT modelled (no data). Event-study break-even = base round-trip cost in pips (spread + 0.7 pip commission-equivalent).")
COMMON_STATS = ("Time-blocked moving-block bootstrap, 5000 resamples, seed 20261119, 95% CI (two-sided) unless stated; yearly split 2023 vs 2024. Both years were already observed "
                "during batches 1-2 development, so 2024 is NOT a clean out-of-sample test; multiplicity: 5 primary hypotheses, plus secondary diagnostics that are labelled non-decisive.")

rows = [
 dict(id="S034", name="Home-hours depreciation / US-hours appreciation (EURUSD primary)",
  economic_explanation="Participants net-buy foreign currency in their own trading hours (order-flow bias), so the base currency depreciates during its home session and appreciates outside it (Breedon & Ranaldo).",
  source_read="Breedon & Ranaldo, SNB WP 2011-4 (Nov 2010): FULL TEXT read (pdftotext). EBS data 1997-2007, six crosses, hourly mid-quote returns by session. Key facts: effect has expected sign in all pairs, but after bid/ask costs only EURUSD profitable (Sharpe ~1.3 morning short, ~0.9 afternoon long); GBPUSD/AUDUSD NOT profitable after costs in the paper; no holiday adjustment; sample ends 2007.",
  data_fields="M15 open/close (bid), broker time. Mapping assumption (UNVERIFIED): broker clock = New York time + 7h year-round (NY-close server), so EU open 07:00 local = broker 09:00 and US open 08:00 NY = broker 15:00; EU/US DST mismatch weeks (about 3-4 weeks/yr) shift EU open by +-1h and are NOT corrected.",
  timeframe="Intraday windows on M15; 1 observation per trading day per leg.",
  signal_definition="Leg A (EUR session): return from open of broker 09:00 bar to open of 15:00 bar. Leg B (US session): return from open of 15:00 bar to open of 23:00 bar. Calendar-based, no indicators.",
  direction="EURUSD: Leg A SELL (EUR depreciates), Leg B BUY. Secondary diagnostics (no strategy): GBPUSD same signs; AUDUSD/NZDUSD Asia window broker 02:00-08:00 SELL, US window BUY.",
  exact_parameters="Windows above; Mon-Fri only; skip a day if either boundary bar missing. Strategy config if supported: SELL signal bar 08:45 (fill 09:00), hold 24 bars, stop 50 pips, target 100 pips; BUY signal bar 14:45 (fill 15:00), hold 32 bars, stop 50, target 100. EURUSD only. One configuration.",
  expected_trade_count="~255 trading days/yr x 2 yrs x 2 legs = ~1,000 EURUSD trades (if both legs implemented).",
  costs=COMMON_COST, diagnostic_design="Unconditional daily event study: mean pips per leg, by year, block bootstrap (blocks of 10 trading days). Cost break-even = round-trip cost EURUSD 1.4 pips base, 2.5 stress approx.",
  support_criteria="A leg is SUPPORTED only if (a) predicted-sign mean in BOTH 2023 and 2024, (b) pooled 95% bootstrap CI excludes 0 in the predicted direction, (c) pooled traded-direction mean >= 1.4 pips (base break-even). Strategy implemented only for supported legs.",
  falsification_criteria="Any criterion failing for a leg = leg falsified/not implemented. Opposite sign pooled with CI excluding 0 = effect reversed in this sample.",
  unsupported_assumptions="Broker-to-NY clock mapping; 2023-24 spreads/volumes unlike 1997-2007 EBS; paper used mid quotes (costs only in a last column); mapping of 'home hours' to my windows is a judgement (paper says results not sensitive to exact hours).",
  planned_trials="1 config per leg (<=2 strategy trials, same ID)", multiplicity=COMMON_STATS),
 dict(id="S035", name="Low-turnover weekly time-series momentum (J=8 weeks, K=1 week)",
  economic_explanation="Investor under-reaction / slow information diffusion produces return continuation (Moskowitz et al; Baltas & Kosowski).",
  source_read="Baltas & Kosowski EFMA draft (Jun 2012): FULL TEXT read. Signal = sign of past J-period return, holding K, inverse-vol weighted across 71 futures, 1978-2012, returns EXCLUDE transaction costs (stated); daily strategies weakened after 1995; W(8,1) among their best weekly pairs chosen in their own grid (data-snooped). CORRECTION to CONTINUATION_PLAN: this paper does NOT use a regression-t-stat trend filter (my plan attributed it wrongly); the plan's 't-stat filter' is DROPPED. Moskowitz et al (2012) full text not read (not retrieved).",
  data_fields="M15 close (bid) at Monday 00:45 bar and same time 8 weeks earlier; forward leg Monday 01:00 open to Friday 22:45 close.",
  timeframe="Weekly decision, multi-day hold.",
  signal_definition="r8 = close(Mon 00:45 now) - close(Mon 00:45, 8 weeks ago) per pair. sign(r8).",
  direction="BUY if r8>0 else SELL (continuation), each of 4 pairs separately.",
  exact_parameters="J=8 weeks, K=1 week (primary, pre-registered). Sensitivity J in {1,4,12} reported as NON-decisive diagnostics. Strategy config if supported: signal bar Mon 00:45 (fill 01:00), hold 472 bars (exit at close of Fri 22:45 bar), stop 150 pips, target 600 pips (practically non-binding), 0.01 lot, 4 pairs.",
  expected_trade_count="~104 weeks x 4 pairs = ~416 trades (fewer where bars missing).",
  costs=COMMON_COST + " Cost per trade ~1.4-2.1 pips vs typical weekly move ~100 pips.",
  diagnostic_design="Predictive event study: x = sign(r8) * forward weekly return (pips), pooled across pairs; resample whole weeks jointly across the 4 pairs (blocks of 4 weeks) to respect cross-pair correlation.",
  support_criteria="SUPPORTED only if (a) pooled mean x > 0 in BOTH years, (b) pooled mean >= base cost break-even (~1.7 pips avg across pairs), (c) pooled 90% bootstrap CI lower bound > 0 (one-sided 95%). Power is LOW (~100 independent weeks); a failed test is 'inconclusive-negative', a passed test is 'weak support only'.",
  falsification_criteria="Mean x <= 0 in either year, or CI includes 0, or mean < cost break-even.",
  unsupported_assumptions="Futures-based evidence applied to spot with broker spreads; paper results ex-costs; J=8 chosen by authors in-sample; no swap/carry in my P&L (long/short carry ignored); only 4 majors; 2 years.",
  planned_trials="1", multiplicity=COMMON_STATS),
 dict(id="S036", name="Volatility gate on weekly TSMOM (overlay diagnostic; NOT a standalone strategy)",
  economic_explanation="Volatility is forecastable while expected return is not, so reducing exposure after high-volatility periods raises risk-adjusted returns (Moreira & Muir).",
  source_read="Moreira & Muir, JF 2017 published version: FULL TEXT read. Method: scale MONTHLY factor returns by inverse of previous month realized variance (constant c normalises); factors include equity factors and a currency CARRY factor (Lustig et al data, 1983-2015); alphas survive transaction costs of ~1-4bp in their cost analysis. It is a continuous SCALING rule on factor portfolios, not an on/off gate on spot trend trades; I cannot scale below 0.01 lot, so only a binary gate is possible = my own unsupported adaptation.",
  data_fields="Realised variance of M15 returns over trailing 4 weeks (computed from past data only) per pair, at Monday decision time.",
  timeframe="Weekly.", signal_definition="Tercile (rolling, using only prior weeks' vol distribution) of trailing 4-week realised volatility; compare S035 predictive statistic x across terciles.",
  direction="None (diagnostic).", exact_parameters="Vol window 4 weeks; terciles by expanding-window cutoffs over weeks seen so far (min 20 weeks warm-up from 2022-12).",
  expected_trade_count="n/a (diagnostic only; no strategy ID implemented in this batch)", costs="n/a",
  diagnostic_design="Mean x by tercile and year; bootstrap CI for (low-vol mean - high-vol mean).",
  support_criteria="Gate considered supported only if low/mid-vol mean exceeds high-vol mean in both years with 90% CI of difference > 0. Even if supported, it would be registered as a variant of S035 in a later batch (NOT counted as a new discovery).",
  falsification_criteria="No consistent ordering or CI includes 0.", unsupported_assumptions="Binary gate vs paper's continuous scaling; carry factor vs spot trend; monthly vs weekly horizon.",
  planned_trials="0 strategy trials", multiplicity=COMMON_STATS),
 dict(id="S037", name="Dollar-factor weekly trend (equal-weight USD basket)",
  economic_explanation="A common USD factor drives much of bilateral variation (Verdelhan); hypothesis: the factor itself trends week to week.",
  source_read="Verdelhan, 'The Share of Systematic Variation in Bilateral Exchange Rates' (NBER/JF version, Oct 2013): FULL TEXT read. Dollar factor = average change in exchange rates vs USD across currencies; shows factors explain 20-90% of variation CONTEMPORANEOUSLY and states explicitly that this does not imply forecastability. NO source evidence for trend/predictability of the dollar factor -> this is an untested analogy, registered as a likely-null check.",
  data_fields="Equal-weight mean of log returns of AUDUSD, NZDUSD, EURUSD, GBPUSD (all USD-quote: factor = USD weakness) from M15 closes.",
  timeframe="Weekly.", signal_definition="f4 = factor return over trailing 4 weeks to Monday 00:45; forward = factor return Monday 01:00 -> Friday 22:45.",
  direction="Positive f4 -> BUY all four pairs next week; negative -> SELL all four (one bet expressed 4 ways).",
  exact_parameters="J=4 weeks, K=1 week. Strategy config if supported: 4 legs, hold 472 bars, stop 150 pips each, target 600, 0.01 lot each.",
  expected_trade_count="~104 weeks x 4 legs = ~416 correlated legs (effectively ~104 independent bets).",
  costs=COMMON_COST, diagnostic_design="Factor-level predictive regression: sign(f4) * forward factor return (pips-equivalent, average of the four pairs' pip moves); block bootstrap blocks of 4 weeks.",
  support_criteria="Same as S035 (both years >0, >= break-even, 90% CI lower bound > 0).", falsification_criteria="As S035. Expected outcome per source: null.",
  unsupported_assumptions="Forecasting use of a contemporaneous factor; 4 currencies only; basket weights equal not Verdelhan's.", planned_trials="1 if supported", multiplicity=COMMON_STATS),
 dict(id="S039", name="Cross-sectional currency momentum among four USD pairs (long best / short worst, weekly)",
  economic_explanation="Past winner currencies keep outperforming past losers (under-reaction; limits to arbitrage) (Menkhoff et al).",
  source_read="Menkhoff, Sarno, Schmeling & Schrimpf, JFE 2012 (accepted 14 Dec 2011): FULL TEXT read (two-column PDF; partially parsed). Sample Jan 1976-Jan 2010, up to 48 currencies, monthly end-of-month spot and 1-month forward rates, formation/holding 1-12 months, bid-ask adjusted; momentum strongest among high idiosyncratic-volatility / hard-to-arbitrage currencies; transaction costs partially explain profits; 'very effective limits to arbitrage'. Four liquid developed currencies are the WEAKEST part of that cross-section.",
  data_fields="Trailing 4-week return of each pair to Monday 00:45; forward weekly return.",
  timeframe="Weekly.", signal_definition="Rank the 4 pairs by r4 (4-week return in log terms as quote is USD per currency so all comparable).",
  direction="BUY the top-ranked pair, SELL the bottom-ranked pair (dollar-neutral-ish pair of legs); middle two not traded.",
  exact_parameters="J=4 weeks (~1 month), K=1 week. Strategy config if supported: 2 legs/week, hold 472 bars, stop 150, target 600, 0.01 lot.",
  expected_trade_count="~104 weeks x 2 legs = ~208 trades.",
  costs=COMMON_COST + " Two legs pay two spreads.", diagnostic_design="Spread statistic = ret(top) - ret(bottom) forward weekly (pips); block bootstrap blocks of 4 weeks.",
  support_criteria="Same as S035 on spread statistic (break-even = sum of both legs' base costs ~3.3 pips).", falsification_criteria="As S035.",
  unsupported_assumptions="Paper's monthly, many-currency, forward-return framework differs from weekly, 4 spot pairs; carry component absent (no forwards).", planned_trials="1 if supported", multiplicity=COMMON_STATS),
]
cols = list(rows[0].keys())
with open(P, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(rows)
h = hashlib.sha256(open(P, "rb").read()).hexdigest()
open(os.path.join(ROOT, "outputs", "NEXT_BATCH_REGISTER.sha256"), "w").write(f"{h}  NEXT_BATCH_REGISTER.csv\nregistered_utc={datetime.datetime.utcnow().isoformat()}Z BEFORE any diagnostic for S034-S039 was executed\n")
print("registered", h)
