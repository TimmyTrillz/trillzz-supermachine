"""Writes NEXT_BATCH_REGISTER.csv (PRE-REGISTRATION, written BEFORE any diagnostic or backtest of these hypotheses is run) and its SHA-256."""
import csv, os, hashlib, datetime as dt
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
COST = ("Engine-v2 base cost model: entry spread + exit spread (EUR 0.8/GBP 1.1/AUD 1.1/NZD 1.6 pips; x2 when the fill/exit bar is in broker hour 23 or 0) + 0.2 pip slippage round trip. "
        "Stress line: spread x1.5 + 0.6 pip slippage + $0.07 commission (0.7 pip).")
CRIT = ("IMPLEMENT-RULE (identical for all hypotheses): a strategy ID is implemented ONLY IF (a) pooled 2023-2024 post-cost mean per trade > 0 AND the 99% time-blocked (calendar-week blocks) bootstrap CI lower bound > 0, "
        "(b) post-cost mean > 0 separately in 2023 and in 2024, (c) >=100 expected trades per year. Otherwise the hypothesis is recorded FALSIFIED/NOT-SUPPORTED and no strategy is written. 99% CI is a crude correction for ~12 registered sub-tests. 2023 and 2024 were both observed during earlier development, so 'consistency' is not independent confirmation.")
common_dst = ("Exclude weekdays when US and UK/EU daylight-saving offsets differ (fix/ECB times shift 1h in broker time): 2023-03-12..2023-03-25, 2023-10-29..2023-11-04, 2024-03-10..2024-03-30, 2024-10-27..2024-11-02.")
rows = [
 dict(hypothesis_id='H1', planned_strategy_id='S021', plan_rank='1,2,3 (merged)', merged_from='Plan ranks 1 (fix reversal), 2 (pre-fix drift), 3 (local-hours depreciation)',
  distinctness_note='Ranks 1-3 describe ONE phenomenon: the intraday W-shaped USD pattern (USD strengthens in Europe hours up to the ECB fix, weakens after the 4pm London fix until NY close). Krohn et al. window design and Breedon-Ranaldo local-hours design coincide on EURUSD/GBPUSD, so I register them as a single hypothesis with two pre-declared legs rather than three independent ideas.',
  economic_explanation='Dealers/intermediaries absorb predictable one-sided hedging and fixing flows, then unwind inventory; local-hours selling of local currency by local investors (R03, R10, R14-R15).',
  source_methods_read='R03 Krohn-Mueller-Whelan BoC SWP 2021-48 full text read: windows in ET (pre-ECB 02:00-08:15, post-London 11:00-17:00 ET), 5-min Refinitiv indicative quotes 1999-2019, gross effect ~2.5bp/day each leg, 2014-2019 weaker, profits mostly vanish at full indicative spreads, positive at 50% of spreads. R15 Evans full text read: effects live at 1-60 MINUTE horizons in tick data (not testable at M15). R10 Breedon-Ranaldo SNB WP full text read: EBS hourly mid quotes, 10 yrs, EUR/USD simple strategy profitable after costs only for EURUSD (Sharpe 1.3/0.9), other pairs not.',
  limitations='Institutional indicative/firm quotes; Refinitiv spreads vs retail; sample pre-2020; M15 bid bars; broker timezone inferred; AUD/NZD European-window claim not tested by source; NZD not in either paper; paper strategies trade up to 4x/day.',
  data_fields='M15 open/close bid for EURUSD, GBPUSD, AUDUSD, NZDUSD; broker_time',
  signal_direction='Leg E (European window): SHORT EURUSD and GBPUSD. Leg L (post-fix): LONG all four pairs (USD weakens). Direction fixed by the papers, not by data.',
  timeframe='M15 bars; windows in broker time (broker clock inferred = New York close, ET+7 all year)',
  exact_parameters='Leg E: window broker 09:00 bar-open to 15:15 bar-open (25 bars; ET 02:00-08:15). Leg L: window broker 18:00 bar-open to 23:45 bar-close (24 bars; ET 11:00-17:00 i.e. London 16:00 fix to NY close). ' + common_dst + ' Diagnostic only (not a registered strategy window): leg L end at 21:00/22:00/23:00 reported for context.',
  expected_trades_per_year='Leg E: ~2 pairs x ~235 days = ~470; Leg L: 4 pairs x ~235 = ~940',
  cost_model=COST + ' Leg L exit at 23:45 bar close falls in hour 23 so exit spread is doubled.',
  falsification='Leg E false if pooled mean return EUR/GBP over window is >= 0 or does not exceed -cost; Leg L false if pooled mean return is <= cost per trade or its post-cost 99% CI lower bound <= 0 or sign differs between 2023 and 2024. Overall H1 false if both legs fail.',
  implementation_rule=CRIT,
  strategy_config_if_supported='S021: per supported leg, enter at the open of the window start bar (signal bar = preceding completed bar), stop = 0.5 x mean daily range(10d) at signal time, target = 5 x mean daily range (effectively none), max_hold = window bars (25 for E, 24 for L). One configuration, no tuning.'),
 dict(hypothesis_id='H2', planned_strategy_id='NONE (diagnostic overlay)', plan_rank='4', merged_from='',
  distinctness_note='Cost-aware timing is an overlay on existing candidates, not a new directional mechanism; it receives no strategy ID.',
  economic_explanation='Cost per unit of movement is lowest when activity is highest (R01: volatility positively correlated with activity, negatively with spread), so any edge that is a fixed fraction of the move survives costs only in the most liquid hours.',
  source_methods_read='R01 Ito-Hashimoto: abstract only (NBER page); full PDF not retrieved - limitation recorded.',
  limitations='Spreads here are modelled constants except the rollover doubling, so the cost side of the ratio is an assumption; the test reuses already-seen trade sets (selected configs of S001-S020), so it is exploratory.',
  data_fields='M15 high-low range by broker slot; trades_Sxxx_selected_base.csv fill_time and pips_net (engine v1 originals)',
  signal_direction='n/a (descriptive/overlay)',
  timeframe='M15; overlap window broker 15:00-18:59 (London/NY overlap by peak tick-volume hours 15-17 in DATA_VALIDATION.md, one hour margin)',
  exact_parameters='(i) mean M15 range / modelled round-trip cost (pair-specific) by broker hour. (ii) Pooled over the 20 selected configs: mean net pips per trade for fills in 15:00-18:59 vs all other hours; difference with calendar-week block bootstrap, 2023 and 2024 separately.',
  expected_trades_per_year='n/a',
  cost_model=COST,
  falsification='Overlay hypothesis false if the overlap-hour minus other-hours mean net pips per trade is <= 0 or its 99% bootstrap CI includes 0 in the pooled sample, or sign differs between years.',
  implementation_rule='Never implemented as a strategy; result only informs whether a time filter is worth testing on future candidates.',
  strategy_config_if_supported='none'),
 dict(hypothesis_id='H3', planned_strategy_id='S022', plan_rank='5', merged_from='',
  distinctness_note='Regime predictability (variance ratio), different from H1 (calendar flows) and H4/H5 (events).',
  economic_explanation='If returns are positively autocorrelated (VR>1) momentum rules should earn and if negatively (VR<1) reversal rules should earn; VR is a measurable property known before the day (R07).',
  source_methods_read='R07 Lo-MacKinlay: only abstract/summary accessible (MIT page lacks the formulas); VR(q)=Var(q-period return)/(q*Var(1-period return)) is the standard definition used. Limitation: equities, weekly data, full test statistics not reviewed.',
  limitations='VR estimated from 20 days of hourly data (~480 obs, overlapping 4h returns) is noisy; regimes may not persist; R07 does not show tradable profits.',
  data_fields='M15 close bid -> hourly closes (last M15 bar of each broker hour, :45 bar)',
  signal_direction='Predictive test: does (VR-1) at day t (computed with data up to 23:45 of day t-1) predict the payoff P_t of the rule "after each hour, trade the next hour in the direction of the previous 4-hour return"? Predicted sign: positive.',
  timeframe='Hourly returns from M15; VR horizon q=4 hours; window 20 completed trading days (broker calendar); evaluate next day 00:00-23:00',
  exact_parameters='q=4; window=20 days; r_h = hourly close-to-close price change in pips; R4_h = sum of previous 4 hourly changes; P_t = mean over the day of sign(R4_{h-1})*r_h (pips per trade). Groups: VR>1 vs VR<1. Per pair then pooled.',
  expected_trades_per_year='Up to ~24 x 235 x 4 = ~22,000 trades/yr if every hour traded; each pays full cost',
  cost_model=COST,
  falsification='False if the group difference mean(P | VR>1) - mean(P | VR<1) is <= 0, or its 99% CI includes 0, or the post-cost mean of the regime-matched rule (momentum when VR>1, fade when VR<1) is <= 0, or sign differs between years.',
  implementation_rule=CRIT,
  strategy_config_if_supported='S022: at each hour end (broker :45 bar), if VR>1 trade in direction of prior-4h return, if VR<1 trade against it; hold 4 bars; stop = target = 3 x mean M15 range(96). One configuration.'),
 dict(hypothesis_id='H4', planned_strategy_id='S023', plan_rank='6', merged_from='',
  distinctness_note='Conditioning on tick_volume (activity proxy) distinguishes it from S007 (range-only shock bars) - the diagnostic tests this by a range-matched low-volume control.',
  economic_explanation='Liquidity-driven price pressure from unusually active bars partly reverses once liquidity returns (R11 short-run reversal from liquidity imbalance; R15 negative serial correlation around high-activity fix). tick_volume is NOT signed order flow, so this is an unvalidated proxy.',
  source_methods_read='R11 Heston-Korajczyk-Sadka: arXiv working paper not fully read (abstract/summary only) - limitation. R15 Evans full text read (minute-scale tick data; different horizon).',
  limitations='Equity evidence; tick_volume counts quote updates, not trades; M15 horizon is far longer than the minute-scale reversal in R15.',
  data_fields='tick_volume, open, high, low, close bid; atr96 (mean M15 range of last 96 bars)',
  signal_direction='FADE the direction of the spike bar (close-open sign).',
  timeframe='M15, signal at the spike bar close, entry next bar open, evaluation to close of 4th bar after entry',
  exact_parameters='Spike bar: tick_volume >= 99th percentile of the previous 2000 bars of the same pair AND bar range >= 1.5 x atr96 (prior). Control: bar range >= 1.5 x atr96 AND tick_volume <= median of previous 2000 bars. Outcome: (close of fill-bar+3) - (open of fill bar), signed against bar direction, pips. Events only on 2023-2024 bars.',
  expected_trades_per_year='~500-2000 pooled (to be reported)',
  cost_model=COST,
  falsification='False if spike post-cost mean <= 0, or spike minus control mean (gross) <= 0 (volume adds nothing), or 99% CI lower bound <= 0, or sign differs between years.',
  implementation_rule=CRIT,
  strategy_config_if_supported='S023: SELL/BUY against the spike bar direction at next open, hold 4 bars, stop = target = max(0.75 x spike-bar range, 5) pips. One configuration.'),
 dict(hypothesis_id='H5', planned_strategy_id='S024', plan_rank='7', merged_from='',
  distinctness_note='Failed-breakout reversal at the prior day extreme (stop-run). Related to S019/S020 (breakouts) as the opposite hypothesis; the diagnostic compares failed vs accepted breaks.',
  economic_explanation='Hypothesis only: stop orders clustered just beyond prior-day extremes are triggered then price reverts when the order flow is exhausted; no peer-reviewed source read for this exact rule (class F).',
  source_methods_read='none',
  limitations='No academic support; pattern definition is mine; M15 high/low sweep may be noise.',
  data_fields='open, high, low, close bid; prior completed day high/low (broker calendar day)',
  signal_direction='Failed break above prior-day high -> SELL; failed break below prior-day low -> BUY.',
  timeframe='M15; signal at completed bar; entry next bar open; evaluation to close of 8th bar after entry',
  exact_parameters='Failed up-break: bar high >= prior-day high + 1 pip AND bar close < prior-day high; first such event per day per side. Accepted-break control: bar close >= prior-day high + 1 pip (first per day). Outcome: 8-bar return from fill open, signed with the fade. Slots 00:00-23:45.',
  expected_trades_per_year='~100-250 pooled (to be reported)',
  cost_model=COST,
  falsification='False if failed-break fade post-cost mean <= 0, or 99% CI lower bound <= 0, or sign differs between years, or the accepted-break control shows the same sign (no distinction).',
  implementation_rule=CRIT,
  strategy_config_if_supported='S024: fade at next open, hold 24 bars, stop = target = max(0.35 x prior-day range, 8) pips. One configuration.'),
]
for r in rows: r['registered_at'] = dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S local'); r['status'] = 'REGISTERED_BEFORE_ANY_DIAGNOSTIC_RUN'
path = os.path.join(OUT, 'NEXT_BATCH_REGISTER.csv')
with open(path, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
h = hashlib.sha256(open(path, 'rb').read()).hexdigest()
open(os.path.join(OUT, 'NEXT_BATCH_REGISTER.sha256'), 'w').write(h + '  NEXT_BATCH_REGISTER.csv\n')
print(h)
