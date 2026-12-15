"""Phase 4 power-first screen. Run: python -I power_screen.py  (writes POWER_SCREEN.csv, phase4_data/*.json|csv)
Everything is computed from 2023-2024 development bars only. Effect sizes come ONLY from the cited papers (converted to pips where the paper gives annualised % returns);
otherwise UNKNOWN. Classification A-E is a RESEARCH PRIORITY label, not evidence of profitability."""
import sys, os, csv, json, math, statistics
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import strategies1
import power_lib as P

OUT = os.path.join(ROOT, 'outputs'); os.makedirs(os.path.join(OUT, 'phase4_data'), exist_ok=True)
raw = {s: load(s) for s in SYMS}; ctx = strategies1.prep(raw)
PBAR = {s: statistics.mean(ctx[s]['c'][i] for i in range(ctx[s]['start'], ctx[s]['n'])) for s in SYMS}
def pips_from_annual_pct(pct, sym, days=252): return abs(pct) / 100.0 / days * PBAR[sym] / PIP
ALPHA = 0.05

# ------------------------------------------------------------------ templates (event construction = how a trade of this mechanism would be sampled)
TEMPLATES = {
 'M01L': ('daily 18:00-23:45 broker (24 bars), 4 pairs, BUY', lambda: P.build_daily(ctx, 72, 24, SYMS, side='BUY')),
 'M01E': ('daily 09:00-15:15 broker (25 bars), EURUSD+GBPUSD, SELL', lambda: P.build_daily(ctx, 36, 25, ['EURUSD', 'GBPUSD'], side='SELL')),
 'M02': ('daily 00:00-03:45 broker (16 bars), AUDUSD+NZDUSD, SELL (pre-Tokyo-fix leg)', lambda: P.build_daily(ctx, 0, 16, ['AUDUSD', 'NZDUSD'], side='SELL')),
 'M03': ('round-number touches (every 50 pips, +-1 pip), 8-bar hold, 4 pairs, non-overlapping', lambda: P.build_round_numbers(ctx, 8, SYMS)),
 'M04': ('daily after day open, 24 bars hold, 4 pairs', lambda: P.build_daily(ctx, 1, 24, SYMS)),
 'M05': ('EURUSD-GBPUSD spread, 120 events/yr, 24-bar hold (two legs)', lambda: P.build_rv(ctx, 120, 24)),
 'M06': ('month-end last trading day 18:00-23:45, 4 pairs, BUY; clusters = months', lambda: P.build_daily(ctx, 72, 24, SYMS, kind='month', month_end=True, side='BUY')),
 'M17': ('every hour, 4-bar hold, 4 pairs (hourly rule)', lambda: P.build_hourly_all(ctx, 4, SYMS)),
 'M18': ('volume-spike events ~137/yr/pair, 4-bar hold, 4 pairs', lambda: P.build_random(ctx, 137, 4, SYMS, seed=11)),
 'M19': ('failed-break events ~217/yr/pair, 8-bar hold, 4 pairs', lambda: P.build_random(ctx, 217, 8, SYMS, seed=12)),
 'M20': ('monthly horizon: non-overlapping 20-trading-day price changes, 4 pairs (TSMOM horizon); clusters = months', lambda: P.build_monthly_horizon(ctx, SYMS)),
 'G250x16': ('GENERIC event template: 250 events/yr/pair, 16-bar hold, 4 pairs', lambda: P.build_random(ctx, 250, 16, SYMS, seed=21)),
 'G250x8': ('GENERIC event template: 250 events/yr/pair, 8-bar hold, 4 pairs', lambda: P.build_random(ctx, 250, 8, SYMS, seed=22)),
 'G100x8': ('GENERIC event template: 100 events/yr/pair, 8-bar hold, 4 pairs', lambda: P.build_random(ctx, 100, 8, SYMS, seed=23)),
 'G300x24': ('GENERIC event template: 300 events/yr/pair, 24-bar hold, 4 pairs', lambda: P.build_random(ctx, 300, 24, SYMS, seed=24)),
 'G500x4': ('GENERIC event template: 500 events/yr/pair, 4-bar hold, 4 pairs', lambda: P.build_random(ctx, 500, 4, SYMS, seed=25)),
 'G200x8': ('GENERIC event template: 200 events/yr/pair, 8-bar hold, 4 pairs', lambda: P.build_random(ctx, 200, 8, SYMS, seed=26)),
}

# ------------------------------------------------------------------ mechanisms (distinct units). evid/indep are 0-5 scores (documented in POWER_SCREEN_REPORT.md)
AUD_PRE = pips_from_annual_pct(7.15, 'AUDUSD'); NZD_PRE = pips_from_annual_pct(8.53, 'NZDUSD')
EUR_L = pips_from_annual_pct(6.87, 'EURUSD'); EUR_E = pips_from_annual_pct(8.87, 'EURUSD')
KRO = 'Krohn, Mueller & Whelan, Foreign Exchange Fixings and Returns around the Clock (BoC SWP 2021-48, Oct 2021; J. Finance 79(1), 2024)'
MECH = {
 'M01': dict(name='W-shaped intraday USD pattern around the ECB and 4pm London fixes (European windows) incl. local-hours depreciation', status='DISTINCT - TESTED in phase 3 as H1 (pre-registered): not supported net of cost',
   src=KRO + '; Breedon & Ranaldo (SNB WP 2011-04; J. Money Credit Banking 45(5), 2013)', methods='FULL TEXT (Krohn WP, Breedon WP)',
   setting='9 USD pairs 1999-2019, 5-min indicative quotes (Krohn); EBS hourly mid quotes ~10 yrs to ~2010 (Breedon); windows in ET (pre-ECB 02:00-08:15, post-London 11:00-17:00)',
   effect=f'EUR: -8.87%/yr pre-ECB window (about {EUR_E:.1f} pips/day), +6.87%/yr post-London (about {EUR_L:.1f} pips/day); other currencies 3.9-6.9%/yr; weaker in 2014-2019; paper: mostly vanishes at full indicative spreads. Breedon: only EURUSD profitable after bid-ask (Sharpe 0.9-1.3)',
   G=EUR_L, G_note=f'EUR post-London leg {EUR_L:.2f} pips (pre-ECB leg {EUR_E:.2f}); other pairs UNKNOWN in pips', data='M15 bars (adequate for 6h windows); verified broker timezone; ideally tick bid/ask', testable='Y', tmpl='M01L', tmpl2='M01E',
   evid=5, indep=1, tested='H1 (phase 3): 2023-24 gross +0.60 (leg E) and -0.17 (leg L) pips vs cost 1.15-1.35', exec='intraday, flat by 23:45 (before rollover): no swap', klass_override='B',
   klass_reason='Plausible, best-evidenced mechanism, but the pre-registered test found gross 0.4-0.8 pips (pooled leg L CI99 excludes the published size); need a LONGER or different-period sample (not available) to judge'),
 'M02': dict(name='Tokyo-fix windows: AUD/NZD (foreign) currencies fall before the 9:55 Tokyo fix and reverse after', status='DISTINCT - not yet tested (same inventory-risk family as M01 but different window/currencies)',
   src=KRO, methods='FULL TEXT (Krohn WP)', setting='G9 vs USD 1999-2019, 5-min indicative quotes; AUD -7.15%/yr and NZD -8.53%/yr pre-Tokyo window; NZD full Tokyo reversal portfolio 14.2%/yr gross (before costs)',
   effect=f'AUD about {AUD_PRE:.2f} pips/day and NZD about {NZD_PRE:.2f} pips/day in the pre-Tokyo window (converted at mean 2023-24 prices); post-Tokyo AUD/NZD leg size UNKNOWN in extracted text; reversal smaller in 2014-2019',
   G=(AUD_PRE + NZD_PRE) / 2, G_note=f'pre-Tokyo leg: AUD {AUD_PRE:.2f}, NZD {NZD_PRE:.2f} pips', data='M15 bars; Japan has no DST so the fix moves 1h in broker time between seasons (broker clock must be verified)', testable='Y', tmpl='M02',
   evid=5, indep=5, tested='', exec='intraday; 00:00 start sits in the rollover-hour wide-spread zone for longs', klass_override=None, klass_reason=''),
 'M03': dict(name='Round-number order clustering: take-profit orders cluster AT round numbers (bounces) and stop-loss orders just beyond (accelerations)', status='DISTINCT - not yet tested',
   src='Osler, Currency Orders and Exchange Rate Dynamics (J. Finance 58(5), Oct 2003; NY Fed SR 125)', methods='ABSTRACT/SUMMARY ONLY (full text not read)',
   setting='9,700 stop-loss/take-profit orders at one large dealing bank, Sep 1999-Apr 2000; USD/JPY, EUR/USD, GBP/USD', effect='Probabilities of trend interruption/continuation, not pips: UNKNOWN in comparable units', G=None, G_note='UNKNOWN (paper reports probabilities, not pips)',
   data='M15 OHLC suffices for a price-level proxy; faithful replication needs order-book/client-order data (not available)', testable='Y', tmpl='M03', evid=3.5, indep=5, tested='', exec='intraday holds, no swap', klass_override=None, klass_reason=''),
 'M04': dict(name='Day-open reversal / previous-day move partly reverses after the NY-close day start', status='UNSUPPORTED - no credible source found (own hypothesis)',
   src='none', methods='NONE', setting='n/a', effect='UNKNOWN', G=None, G_note='UNKNOWN', data='M15 bars', testable='Y', tmpl='M04', evid=0.5, indep=3, tested='', exec='intraday, 24-bar hold', klass_override='E', klass_reason='No credible source: unsupported'),
 'M05': dict(name='EUR/GBP (and AUD/NZD) relative-value mean reversion of the pair spread', status='UNSUPPORTED - no credible source verified (statistical-arbitrage idea; none read)',
   src='none verified', methods='NONE', setting='n/a', effect='UNKNOWN', G=None, G_note='UNKNOWN', data='M15 bars', testable='Y', tmpl='M05', evid=0.5, indep=3, tested='', exec='two legs = two spreads; 24-bar hold', klass_override='E', klass_reason='Unsupported by any source read'),
 'M06': dict(name='Month-end / turn-of-month hedging flow at the London 4pm fix (equity-return-driven)', status='DISTINCT but needs missing equity-return data',
   src='Melvin & Prins, Equity hedging and exchange rates at the London 4 p.m. fix (J. Financial Markets 22, 2015)', methods='ABSTRACT + working-paper summary', setting='month-end fixes; needs month-to-date equity index returns (not in workspace)',
   effect='UNKNOWN in pips', G=None, G_note='UNKNOWN', data='S&P 500 / Euro Stoxx month-to-date returns at the fix (MISSING); calendar-only proxy is unvalidated', testable='PROXY', tmpl='M06', evid=3.5, indep=5, tested='', exec='about 12 events/yr/pair: tiny sample', klass_override='C', klass_reason='Direction depends on equity returns we do not have; calendar-only proxy has only ~48 pair-months'),
 'M07': dict(name='Macro announcement reaction (surprise = actual - consensus)', status='DISTINCT, BLOCKED by data', src='Andersen, Bollerslev, Diebold & Vega, Micro Effects of Macro Announcements (American Economic Review 93(1), Mar 2003); Andersen & Bollerslev (J. Finance 53(1), 1998)',
   methods='ABSTRACT/SUMMARY ONLY', setting='5 USD pairs, 6 years real-time quotes + consensus', effect='Surprises cause conditional-mean jumps; bad news larger; sizes in pips UNKNOWN', G=None, G_note='UNKNOWN', data='Point-in-time calendar with consensus, actual, prior, release timestamps (MISSING)', testable='N', tmpl=None, evid=4, indep=5, tested='', exec='n/a', klass_override='C', klass_reason='Needs point-in-time release data'),
 'M08': dict(name='Carry: high-yield currencies earn a premium (exposed to global FX volatility)', status='DISTINCT, BLOCKED by data', src='Menkhoff, Sarno, Schmeling & Schrimpf, Carry Trades and Global FX Volatility (J. Finance 67(2), 2012)', methods='ABSTRACT/SUMMARY ONLY',
   setting='cross-section of many currencies, decades', effect='premium compensates volatility risk; pips UNKNOWN', G=None, G_note='UNKNOWN', data='Historical policy/OIS rates and broker swap tables; more currencies and years (MISSING)', testable='N', tmpl=None, evid=4, indep=5, tested='', exec='swap decides profitability', klass_override='C', klass_reason='Needs rates/swaps and a long, wide sample'),
 'M09': dict(name='Futures positioning (CFTC COT) extremes', status='BLOCKED; no source verified', src='none verified', methods='NONE', setting='n/a', effect='UNKNOWN', G=None, G_note='UNKNOWN', data='CFTC COT with release timestamps (MISSING)', testable='N', tmpl=None, evid=1, indep=5, tested='', exec='n/a', klass_override='C', klass_reason='Needs positioning data; no source verified'),
 'M10': dict(name='Order-flow price impact (signed trades)', status='DISTINCT, BLOCKED by data', src='Evans & Lyons, Order Flow and Exchange Rate Dynamics (J. Political Economy 110(1), 2002)', methods='ABSTRACT/SUMMARY ONLY',
   setting='DEM/USD daily, interdealer order flow', effect='R-squared above 60% (JPE abstract); $1bn net dollar purchases moves DEM/USD ~0.5%: price impact, not a tradable forecast; pips UNKNOWN', G=None, G_note='UNKNOWN', data='Signed trade/flow data (MISSING); tick_volume is NOT signed', testable='N', tmpl=None, evid=4, indep=5, tested='', exec='n/a', klass_override='C', klass_reason='Needs genuine order flow'),
 'M11': dict(name='Options risk-reversal / skew', status='BLOCKED; no source verified', src='none verified', methods='NONE', setting='n/a', effect='UNKNOWN', G=None, G_note='UNKNOWN', data='Options quotes (MISSING)', testable='N', tmpl=None, evid=1, indep=5, tested='', exec='n/a', klass_override='C', klass_reason='Needs options data'),
 'M12': dict(name='Tick-level microstructure / spread regimes', status='BLOCKED by data', src='Evans (J. Banking & Finance 87, 2018) documents minute-scale behaviour only', methods='FULL TEXT (partial)', setting='21 pairs, tick data, 1-60 minute windows',
   effect='UNKNOWN in comparable units', G=None, G_note='UNKNOWN', data='Bid/Ask tick history (MISSING); spread_points unreliable', testable='N', tmpl=None, evid=3.5, indep=5, tested='', exec='n/a', klass_override='C', klass_reason='Needs tick bid/ask'),
 'M13': dict(name='News / sentiment text', status='BLOCKED; no source verified', src='none verified', methods='NONE', setting='n/a', effect='UNKNOWN', G=None, G_note='UNKNOWN', data='Time-stamped news corpus (MISSING)', testable='N', tmpl=None, evid=0.5, indep=5, tested='', exec='n/a', klass_override='C', klass_reason='Needs text data'),
 'M14': dict(name='Terms of trade / commodity-price link (AUD, NZD)', status='BLOCKED; no source verified', src='none verified', methods='NONE', setting='n/a', effect='UNKNOWN', G=None, G_note='UNKNOWN', data='Commodity prices (MISSING)', testable='N', tmpl=None, evid=0.5, indep=5, tested='', exec='n/a', klass_override='C', klass_reason='Needs commodity data'),
 'M15': dict(name='Dealer-published support/resistance levels (floor pivots as proxy)', status='BLOCKED: faithful test needs published levels', src='Osler 2003 (above) concerns order clustering, not formula pivots', methods='ABSTRACT/SUMMARY ONLY', setting='n/a', effect='UNKNOWN', G=None, G_note='UNKNOWN', data='Published dealer levels (MISSING); floor-pivot formulas are an unvalidated proxy', testable='N', tmpl=None, evid=2, indep=3, tested='', exec='n/a', klass_override='C', klass_reason='Proxy only; faithful inputs missing'),
 'M16': dict(name='Cost-aware timing overlay (trade only in liquid hours)', status='OVERLAY - tested in phase 3 as H2 (not a directional mechanism)', src='Ito & Hashimoto (NBER WP 12413, Aug 2006)', methods='ABSTRACT ONLY', setting='EBS USDJPY, EURUSD', effect='descriptive only', G=None, G_note='n/a', data='M15 bars', testable='N', tmpl=None, evid=3, indep=0, tested='H2: no net improvement', exec='n/a', klass_override='E', klass_reason='Overlay, tested, not a mechanism'),
 'M17': dict(name='Variance-ratio regime (momentum if VR>1, reversal if VR<1)', status='DISTINCT - TESTED in phase 3 as H3: falsified (wrong sign)', src='Lo & MacKinlay (Review of Financial Studies 1(1), 1988)', methods='ABSTRACT/SUMMARY ONLY', setting='US weekly stock returns 1962-1985',
   effect='UNKNOWN for FX hourly; our test: VR>1 minus VR<1 payoff -0.078 pips', G=None, G_note='UNKNOWN', data='M15 bars', testable='Y', tmpl='M17', evid=2, indep=1, tested='H3: post-cost -1.48 pips', exec='24 trades/day/pair: cost-dominated', klass_override='D', klass_reason='Falsified in a very well-powered test; hourly trading pays ~1.4 pips cost per trade'),
 'M18': dict(name='Volume-spike (activity) exhaustion', status='TESTED in phase 3 as H4: falsified; analogy only', src='Heston, Korajczyk & Sadka (J. Finance 65(4), 2010) - equities', methods='ABSTRACT/SUMMARY ONLY', setting='US stocks 30-min', effect='UNKNOWN for FX', G=None, G_note='UNKNOWN', data='tick_volume is an activity proxy', testable='Y', tmpl='M18', evid=2, indep=1, tested='H4: post-cost -1.60', exec='~550 events/yr', klass_override='E', klass_reason='No FX evidence; tested and falsified'),
 'M19': dict(name='Failed-break reversal at prior-day extremes', status='UNSUPPORTED - tested in phase 3 as H5: falsified', src='none (Osler 2003 is related only through order clustering)', methods='NONE', setting='n/a', effect='UNKNOWN', G=None, G_note='UNKNOWN', data='M15 bars', testable='Y', tmpl='M19', evid=0.5, indep=1, tested='H5: post-cost -1.72', exec='~870 events/yr', klass_override='E', klass_reason='No source; tested and falsified'),
 'M20': dict(name='Time-series / cross-sectional momentum at monthly horizons (and its daily-horizon variants)', status='DISTINCT; daily variants TESTED (S001, S011, S013, S014) and failed; monthly horizon untestable here',
   src='Moskowitz, Ooi & Pedersen (J. Financial Economics 104(2), 2012); Menkhoff, Sarno, Schmeling & Schrimpf, Currency Momentum Strategies (J. Financial Economics 106(3), 2012); Neely, Weller & Ulrich (JFQA 44, 2009)', methods='BIBLIOGRAPHIC / ABSTRACT SUMMARY ONLY',
   setting='futures incl. currencies, decades (Moskowitz); 48 currencies cross-section, ~10%/yr winner-loser spread (Menkhoff); Neely: simple FX rules lost profitability by early 1990s', effect='Annualised % returns on multi-currency portfolios; pips per trade UNKNOWN', G=None, G_note='UNKNOWN (portfolio % per year, many currencies)',
   data='Many currencies and multi-year history; swaps/forward points', testable='Y', tmpl='M20', evid=4, indep=1, tested='S001/S011/S013/S014 (daily horizon) rejected', exec='multi-day holds: swap unmodelled', klass_override='B', klass_reason='Plausible and well-published, but the monthly horizon needs more years/currencies than the 2.2-year, 4-pair sample'),
 'M21': dict(name='Generic intraday breakout / trend / mean-reversion indicators (Donchian, EMA, Keltner, pivots, inside bars...)', status='DUPLICATE / generic indicators (tested S004,S005,S011,S012,S015,S017,S018,S019,S020)', src='Neely et al 2009 (decay of simple rules)', methods='ABSTRACT/SUMMARY ONLY', setting='n/a', effect='UNKNOWN', G=None, G_note='UNKNOWN', data='M15 bars', testable='Y', tmpl='G250x16', evid=1.5, indep=0, tested='C1-C5 clusters rejected', exec='n/a', klass_override='E', klass_reason='Duplicate of tested generic-indicator clusters; source says such rules decayed'),
 'M22': dict(name='Variants of low-activity-hours / volatility-gated mean reversion', status='DUPLICATE of tested S002/S009', src='none beyond R11 analogy', methods='NONE', setting='n/a', effect='UNKNOWN', G=None, G_note='UNKNOWN', data='M15', testable='Y', tmpl='G250x8', evid=1, indep=0, tested='S002, S009 rejected', exec='n/a', klass_override='E', klass_reason='Duplicate'),
 'M23': dict(name='Session-open / session-handoff direction (London/NY open continuation or reversal)', status='UNSUPPORTED direction (sources show volatility patterns only)', src='Ito & Hashimoto 2006; Andersen & Bollerslev 1998', methods='ABSTRACT ONLY', setting='EBS 2006; DM/USD 1992-93', effect='volatility timing, not direction: UNKNOWN', G=None, G_note='UNKNOWN', data='M15', testable='Y', tmpl='G100x8', evid=1.5, indep=2, tested='S005 rejected', exec='n/a', klass_override='E', klass_reason='Sources support when volatility is high, not which way price moves'),
 'M24': dict(name='Calendar seasonality (same-slot, day-of-week, Friday squaring)', status='UNSUPPORTED in FX (equity analogy only)', src='Heston et al 2010 (equities)', methods='ABSTRACT ONLY', setting='US stocks', effect='UNKNOWN', G=None, G_note='UNKNOWN', data='M15', testable='Y', tmpl='G500x4', evid=1.5, indep=1, tested='S008 rejected', exec='n/a', klass_override='E', klass_reason='No FX evidence; tested variant failed'),
 'M25': dict(name='Cross-pair lead-lag, dispersion and correlation-regime ideas', status='UNSUPPORTED (no source); S006 tested and rejected', src='none', methods='NONE', setting='n/a', effect='UNKNOWN', G=None, G_note='UNKNOWN', data='M15', testable='Y', tmpl='G200x8', evid=0.5, indep=1, tested='S006 rejected', exec='n/a', klass_override='E', klass_reason='Unsupported'),
 'M26': dict(name='USD-breadth (common USD factor) fade or continuation', status='DUPLICATE of M01 (fix) and M20 (factor momentum); S003/S013 tested', src='see M01, M20', methods='see M01', setting='n/a', effect='UNKNOWN', G=None, G_note='UNKNOWN', data='M15', testable='Y', tmpl='M01L', evid=1, indep=0, tested='S003, S013', exec='n/a', klass_override='E', klass_reason='Duplicate'),
 'M27': dict(name='Volatility-shock reactions (shock-bar continuation/fade, post-spike cooling, vol-of-vol)', status='DUPLICATE of tested S007; direction unsupported', src='Bollerslev, Chou & Kroner (J. Econometrics 52, 1992): volatility predictable, direction not', methods='ABSTRACT/SUMMARY ONLY', setting='n/a', effect='UNKNOWN', G=None, G_note='UNKNOWN', data='M15', testable='Y', tmpl='G100x8', evid=1.5, indep=0, tested='S007 rejected', exec='n/a', klass_override='E', klass_reason='Duplicate; direction unsupported'),
 'M28': dict(name='Volatility compression -> expansion breakouts (NR7, inside bar, Bollinger squeeze, ATR ratio)', status='DUPLICATE of tested S004/S019', src='Bollerslev et al 1992', methods='ABSTRACT/SUMMARY ONLY', setting='n/a', effect='UNKNOWN', G=None, G_note='UNKNOWN', data='M15', testable='Y', tmpl='G300x24', evid=1.5, indep=0, tested='S004, S019 rejected', exec='n/a', klass_override='E', klass_reason='Duplicate; direction unsupported'),
 'M29': dict(name='OHLC/tick_volume microstructure proxies (wick asymmetry, close-location, Amihud-style, realised skew)', status='UNSUPPORTED proxies (not signed flow)', src='none verified for FX', methods='NONE', setting='n/a', effect='UNKNOWN', G=None, G_note='UNKNOWN', data='M15', testable='Y', tmpl='G500x4', evid=0.5, indep=1, tested='H4 related', exec='n/a', klass_override='E', klass_reason='Unvalidated proxies of unavailable flow data'),
 'M30': dict(name='Meta-labelling / risk overlays / volatility-parity sizing', status='UNSUITABLE (method, not a market mechanism); sizing may not increase risk', src='Bailey et al 2014 (backtest overfitting) is methodology', methods='BIBLIOGRAPHIC', setting='n/a', effect='n/a', G=None, G_note='n/a', data='n/a', testable='N', tmpl=None, evid=0.5, indep=0, tested='', exec='n/a', klass_override='E', klass_reason='Unsuitable: not a mechanism'),
}
IDMAP = {21:'M17',22:'M17',23:'M20',24:'M20',25:'M04',26:'M18',27:'M22',28:'M19',29:'M19',30:'M15',31:'M03',32:'M21',33:'M27',34:'M21',35:'M05',36:'M05',37:'M24',38:'M21',39:'M01',40:'M23',41:'M23',42:'M23',43:'M01',44:'M02',45:'M24',46:'M06',47:'M06',48:'M01',49:'M02',50:'M07',51:'M23',52:'M16',53:'M28',54:'M28',55:'M28',56:'M28',57:'M17',58:'M22',59:'M27',60:'M29',61:'M27',62:'M03',63:'M27',64:'M25',65:'M05',66:'M18',67:'M25',68:'M25',69:'M26',70:'M26',71:'M05',72:'M20',73:'M05',74:'M05',75:'M20',76:'M25',77:'M29',78:'M25',79:'M18',80:'M18',81:'M18',82:'M29',83:'M29',84:'M29',85:'M10',86:'M12',87:'M20',88:'M30',89:'M23',90:'M08',91:'M07',92:'M07',93:'M07',94:'M10',95:'M11',96:'M09',97:'M08',98:'M14',99:'M12',100:'M13'}

# ------------------------------------------------------------------ compute power per template
tm = {}
for k, (desc, fn) in TEMPLATES.items():
    ev = fn(); sm = P.summarize_events(ev); sm['desc'] = desc; tm[k] = sm
tested_keys = {m['tmpl'] for m in MECH.values() if m['testable'] in ('Y', 'PROXY') and m['klass_override'] != 'E' or (m['testable'] in ('Y', 'PROXY') and m['tmpl'] in ('M04', 'M05'))}
DISTINCT_TESTABLE = [k for k, m in MECH.items() if m['testable'] in ('Y', 'PROXY') and m['tmpl'] in ('M01L', 'M02', 'M03', 'M04', 'M05', 'M06', 'M17', 'M18', 'M19', 'M20') and k in ('M01', 'M02', 'M03', 'M04', 'M05', 'M06', 'M17', 'M18', 'M19', 'M20')]
K = len(DISTINCT_TESTABLE); ALPHA_ADJ = ALPHA / K
def mde_pair(sm):
    return {'mde80_adj': P.mde(sm['se_cr'], ALPHA_ADJ, 0.80), 'mde90_adj': P.mde(sm['se_cr'], ALPHA_ADJ, 0.90), 'mde80_unadj': P.mde(sm['se_cr'], ALPHA, 0.80), 'mde90_unadj': P.mde(sm['se_cr'], ALPHA, 0.90)}
for k, sm in tm.items(): sm.update(mde_pair(sm))

# ------------------------------------------------------------------ mechanism-level economics, classification, score
def clamp(x, lo=0, hi=5): return max(lo, min(hi, x))
mrows = {}
for mid, m in MECH.items():
    r = {'mechanism_id': mid, 'name': m['name'], 'status': m['status'], 'src': m['src'], 'methods': m['methods'], 'setting': m['setting'], 'effect': m['effect'], 'data': m['data'], 'exec': m['exec'], 'tested': m['tested'], 'evid': m['evid'], 'indep': m['indep']}
    t = tm.get(m['tmpl']) if m['tmpl'] else None
    primary = t
    if mid == 'M01': prim_e = tm['M01E']
    if t:
        r.update({'template': m['tmpl'], 'template_desc': t['desc'], 'N_usable': t['n'], 'N_2023': t['n_2023'], 'N_2024': t['n_2024'], 'clusters': t['clusters'], 'N_independent_effective': round(t['n_eff'], 1),
                  'design_effect': round(t['deff'], 2), 'sd_pips_per_trade': round(t['sd'], 2), 'se_cluster_pips': round(t['se_cr'], 3), 'events_per_year': round(t['n'] / 2, 0),
                  'cost_base_pips': round(t['mean_cost_base'], 2), 'cost_stress_pips': round(t['mean_cost_stress'], 2), 'min_gross_for_positive_net_base': round(t['mean_cost_base'], 2), 'min_gross_for_positive_net_stress': round(t['mean_cost_stress'], 2),
                  'MDE80_alpha_adj': round(t['mde80_adj'], 2), 'MDE90_alpha_adj': round(t['mde90_adj'], 2), 'MDE80_alpha_0.05': round(t['mde80_unadj'], 2), 'MDE90_alpha_0.05': round(t['mde90_unadj'], 2)})
    else:
        r.update({'template': '', 'template_desc': 'n/a (blocked / overlay / method)'})
    G = m['G']; r['expected_gross_pips'] = round(G, 2) if G else 'UNKNOWN'; r['effect_note'] = m['G_note']
    if t and G:
        r['expected_net_pips_base'] = round(G - t['mean_cost_base'], 2); r['expected_net_pips_stress'] = round(G - t['mean_cost_stress'], 2)
        r['annual_net_usd_at_published_effect_0.01lot'] = round(t['n'] / 2 * (G - t['mean_cost_base']) * 0.10, 0)
        r['annual_net_pct_of_5000'] = round(100 * r['annual_net_usd_at_published_effect_0.01lot'] / 5000, 2)
        if G <= t['mean_cost_stress']: auto = 'D'
        elif (G - t['mean_cost_base']) >= t['mde80_adj']: auto = 'A'
        else: auto = 'B'
        if G <= t['mde80_adj']: r['power_status'] = 'NOT DETECTABLE WITH AVAILABLE DATA (published gross effect <= MDE80)'
        else: r['power_status'] = 'Detectable at 80% power if the published gross effect is real'
        if G - t['mean_cost_base'] < t['mde80_adj']: r['power_status'] += '; net edge (gross minus cost) below MDE80'
    elif t:
        r['expected_net_pips_base'] = r['expected_net_pips_stress'] = 'UNKNOWN'; r['annual_net_usd_at_published_effect_0.01lot'] = 'UNKNOWN'; r['annual_net_pct_of_5000'] = 'UNKNOWN'
        auto = 'B' if m['evid'] >= 3 else 'E'
        if t['mde80_adj'] <= t['mean_cost_base']: r['power_status'] = f"Effect UNKNOWN. Sample can resolve effects >= {t['mde80_adj']:.2f} pips (<= cost {t['mean_cost_base']:.2f}): cost-sized effects are detectable"
        else: r['power_status'] = f"Effect UNKNOWN. NOT DETECTABLE WITH AVAILABLE DATA for effects <= cost ({t['mean_cost_base']:.2f}) because MDE80 is {t['mde80_adj']:.2f} pips"
    else:
        auto = 'C'; r['power_status'] = 'Not assessable: required data unavailable (blocked) or not a market mechanism'; r['expected_net_pips_base'] = r['expected_net_pips_stress'] = r['annual_net_usd_at_published_effect_0.01lot'] = r['annual_net_pct_of_5000'] = 'UNKNOWN'
    cls = m['klass_override'] or auto
    r['class'] = cls; r['class_reason'] = m['klass_reason'] or {'A': 'Published net edge exceeds MDE80 and survives stressed cost', 'B': 'Plausible; effect unknown or below detectable size: needs more/different development data or effect calibration', 'D': 'Published gross effect <= stressed cost', 'E': 'unsupported/duplicate'}.get(auto, '')
    if m['klass_override'] and auto != m['klass_override'] and t and G: r['class_reason'] += f' (rule would give {auto})'
    # scores
    ev_s = m['evid']
    data_s = {'Y': 5, 'PROXY': 2, 'N': 0}[m['testable']]
    if t and G: ac_s = clamp((G - t['mean_cost_base']) / t['mean_cost_base'] * 2.5)
    else: ac_s = 1.5 if m['testable'] != 'N' else 0.5
    if t and G: pw_s = 5 * clamp((G - t['mean_cost_base']) / t['mde80_adj'], 0, 1)
    elif t: pw_s = 5 * clamp(t['mean_cost_base'] / t['mde80_adj'], 0, 1)
    else: pw_s = 0
    ex_s = 4 if m['testable'] == 'Y' and 'no swap' in m['exec'] or 'flat' in m['exec'] else 3 if m['testable'] in ('Y', 'PROXY') else 1
    ind_s = m['indep']
    score = 0.30 * ev_s + 0.15 * data_s + 0.20 * ac_s + 0.15 * pw_s + 0.10 * ex_s + 0.10 * ind_s
    r.update({'score_evidence': ev_s, 'score_data': data_s, 'score_after_cost': round(ac_s, 2), 'score_power': round(pw_s, 2), 'score_executability': ex_s, 'score_independence': ind_s, 'priority_score': round(score, 2)})
    mrows[mid] = r
# special: M01 secondary leg
e = tm['M01E']
mrows['M01']['secondary_leg'] = f"leg E (EURUSD+GBPUSD short 09:00-15:15): N={e['n']}, MDE80={e['mde80_adj']:.2f}, cost={e['mean_cost_base']:.2f}, published EUR leg {EUR_E:.2f} pips"
# rank only DISTINCT mechanisms (exclude duplicate/overlay/unsuitable E rows with indep==0)
rankable = [mid for mid, m in MECH.items() if m['indep'] > 0]
rankable.sort(key=lambda k: -mrows[k]['priority_score'])
for i, mid in enumerate(rankable, 1): mrows[mid]['rank_among_distinct'] = i

# ------------------------------------------------------------------ 80 idea rows
reg = {int(r['candidate_id'][1:]): r for r in csv.DictReader(open(os.path.join(OUT, 'CANDIDATE_REGISTRY.csv'), encoding='utf-8'))}
rows = []
for i in range(21, 101):
    mid = IDMAP[i]; m = MECH[mid]; r = mrows[mid]
    own = mid
    primary_ids = {'M01': {39, 48}, 'M02': {44, 49}, 'M03': {31}, 'M04': {25}, 'M05': {35}, 'M06': {46}, 'M17': {21}, 'M18': {81}, 'M19': {28}, 'M20': {23}, 'M07': {50}, 'M08': {90}, 'M09': {96}, 'M10': {94}, 'M11': {95}, 'M12': {99}, 'M13': {100}, 'M14': {98}, 'M15': {30}, 'M16': {52}, 'M21': {32}, 'M22': {27}, 'M23': {40}, 'M24': {45}, 'M25': {67}, 'M26': {69}, 'M27': {33}, 'M28': {53}, 'M29': {82}, 'M30': {88}}
    primary = i in primary_ids[mid]
    row = {'idea_id': f'S{i:03d}', 'idea': reg[i]['idea'], 'registry_family': reg[i]['family'], 'registry_status': reg[i]['status_at_registration'], 'mechanism_id': mid, 'mechanism': m['name'],
           'distinctness': ('REPRESENTATIVE of its mechanism' if primary else f'VARIANT/DUPLICATE of {mid} (not an independent hypothesis)') + ('; TESTED earlier: ' + m['tested'] if m['tested'] else ''),
           'economic_status': m['status'], 'source': m['src'], 'methods_inspected': m['methods'], 'market_timeframe_period_instruments': m['setting'], 'reported_effect_size': m['effect'],
           'data_required_for_faithful_replication': m['data'], 'testable_with_authorised_development_data': {'Y': 'YES (M15 bid, 4 USD pairs)', 'PROXY': 'ONLY AS UNVALIDATED PROXY', 'N': 'NO'}[m['testable']]}
    for k in ('template', 'template_desc', 'N_usable', 'N_2023', 'N_2024', 'clusters', 'N_independent_effective', 'design_effect', 'sd_pips_per_trade', 'se_cluster_pips', 'events_per_year', 'cost_base_pips', 'cost_stress_pips',
              'min_gross_for_positive_net_base', 'min_gross_for_positive_net_stress', 'MDE80_alpha_adj', 'MDE90_alpha_adj', 'MDE80_alpha_0.05', 'MDE90_alpha_0.05', 'expected_gross_pips', 'expected_net_pips_base', 'expected_net_pips_stress',
              'annual_net_usd_at_published_effect_0.01lot', 'annual_net_pct_of_5000', 'power_status', 'class', 'class_reason', 'priority_score'):
        row[k] = r.get(k, '')
    row['mde_inherited_from_mechanism_template'] = 'NO (own template)' if (primary and r.get('template') and not r['template'].startswith('G')) else ('YES' if r.get('template') else 'n/a')
    row['rank_among_distinct_mechanisms'] = r.get('rank_among_distinct', '')
    row['holding_and_financing'] = m['exec']
    row['position_size_feasibility_5000_account'] = 'Feasible at 0.01 lot ($0.10/pip; typical stop <= 0.3% of balance); lot size NOT increased. A +1 pip net edge on ~1,000 trades/yr is only ~$100/yr (~2%) at 0.01 lot - below an 8% phase target' if m['testable'] != 'N' else 'n/a (blocked)'
    rows.append(row)
cols = list(rows[0].keys())
with open(os.path.join(OUT, 'POWER_SCREEN.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)
json.dump({'alpha': ALPHA, 'K': K, 'alpha_adj': ALPHA_ADJ, 'distinct_testable': DISTINCT_TESTABLE, 'mechanisms': mrows, 'templates': {k: {kk: vv for kk, vv in v.items() if kk != 'cluster_sums'} for k, v in tm.items()}, 'pbar': PBAR,
           'effects_pips': {'EUR_L': EUR_L, 'EUR_E': EUR_E, 'AUD_PRE': AUD_PRE, 'NZD_PRE': NZD_PRE}}, open(os.path.join(OUT, 'phase4_data', 'screen.json'), 'w'), indent=1, default=str)
from collections import Counter
print('K', K, 'alpha_adj', ALPHA_ADJ); print(Counter(r['class'] for r in mrows.values()), Counter(r['class'] for r in rows))
for mid in rankable[:12]: r = mrows[mid]; print(mid, r['rank_among_distinct'], r['priority_score'], r['class'], r['name'][:55], '| N', r.get('N_usable'), 'MDE80', r.get('MDE80_alpha_adj'), 'cost', r.get('cost_base_pips'), 'G', r['expected_gross_pips'])
for k, v in tm.items(): print(k, v['n'], round(v['sd'], 1), 'cl', v['clusters'], 'deff', round(v['deff'], 2), 'neff', round(v['n_eff']), 'se', round(v['se_cr'], 3), 'mde80', round(v['mde80_adj'], 2), 'cost', round(v['mean_cost_base'], 2))
