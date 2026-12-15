"""Pre-experiment selection gate (v13).  Runs BEFORE any signed outcome is computed.

Five checks, in order:
 G1 duplication   - narrow mechanism must not already be in registry/mechanism_registry.csv
 G2 opportunities - >= 40 expected independent observations (clusters) in the testable sample
 G3 economics     - plausible gross effect >= 1.5 x realistic round-trip cost (+ financing if held overnight)
 G3b power        - minimum detectable effect (t=3.0 project threshold, 80% power) <= plausible effect
 G4 account       - executable under APPROVED P0 ($1,000 gross notional, $12.50 stop risk, $50/$150)?
 G5 data          - required inputs exist locally, are point-in-time usable and end <= 2024-12-31

Decision:
 DO_NOT_RUN            any of G1, G3, G5 fails
 BOUNDING_DIAGNOSTIC   G1, G3, G5 pass but G2 or G3b fails: may run only if cheap, labelled low-power
 RUN                   all of G1, G2, G3, G3b, G5 pass
 + RESEARCH_ONLY tag   whenever G4 fails (predictive-edge study, not an approved-account backtest)
Only unconditional magnitudes (counts, volatilities, prices) are used here.  No signed returns.
"""
from pathlib import Path
import json, math
import pandas as pd, numpy as np
from pandas.tseries.holiday import USFederalHolidayCalendar

HERE = Path(__file__).resolve().parent
WS = HERE.parents[1]
RAW = Path(r"C:/Users/joshp/Downloads/TRILLZZ_TRUE_OPUS_CLEAN_START_20261120/TRILLZZ_TRUE_OPUS_100/external_data/raw")
REG = pd.read_csv(HERE.parent / 'registry' / 'mechanism_registry.csv')
Z = 3.0 + 0.84      # project-wide t=3.0 (approx p 0.0026) at 80% power

def dex():
    out = {}
    for s in ('DEXUSAL', 'DEXUSEU', 'DEXUSNZ', 'DEXUSUK'):
        d = pd.read_csv(RAW / f'fred_{s}' / f'{s}.csv', parse_dates=['observation_date'])
        d[s] = pd.to_numeric(d[s], errors='coerce'); d = d.dropna().set_index('observation_date')[s]
        assert d.index.max() <= pd.Timestamp('2024-12-31')
        out[s] = d
    return pd.DataFrame(out)

def n7_magnitudes():
    """Unsigned magnitudes for the value candidate: sample size, basket volatility, MDE, adverse-move share."""
    d = dex(); m = d.groupby(d.index.to_period('M')).last()
    r = np.log(m).diff()
    first_signal = m.index[66]                                   # 66 months of history needed
    rr = r.loc[first_signal + 1:]
    n_months = int(rr.dropna(how='all').shape[0])
    sd_basket = float(rr.mean(axis=1).std())                    # equal-weight, direction-free proxy for portfolio sd
    sd_single = float(rr.stack().std())
    mde_month = Z * sd_basket / math.sqrt(n_months)
    pips_aud = (m['DEXUSAL'].diff().abs() / 0.0001).loc[first_signal + 1:]
    pips_nzd = (m['DEXUSNZ'].diff().abs() / 0.0001).loc[first_signal + 1:]
    return dict(first_signal_month=str(first_signal), months=n_months, sd_basket_month=round(sd_basket, 5),
                sd_single_month=round(sd_single, 5), mde_month=round(mde_month, 5), mde_annual_pct=round(mde_month * 1200, 2),
                aud_months_abs_move_gt_125pips=round(float((pips_aud > 125).mean()), 3),
                nzd_months_abs_move_gt_125pips=round(float((pips_nzd > 125).mean()), 3),
                eur_gbp_min_notional_0p01=round(float(1000 * min(m['DEXUSEU'].loc[first_signal:].min(), m['DEXUSUK'].loc[first_signal:].min())), 2))

def holidays_in_dev():
    h = USFederalHolidayCalendar().holidays('2022-11-01', '2024-12-31')
    return int(sum(1 for x in h if x.weekday() < 5))

def bls_days():
    c = pd.read_csv(WS / 'trillzz_factory/data/bls_events.csv'); return int(len(c))

def mech_in_registry(m):
    return bool((REG.mechanism_id == m).any())

def main():
    v = n7_magnitudes()
    plausible_value_annual = (1.0, 3.0)   # % per year: literature for broad cross-sections is ~3-5%; 4 USD pairs, time-series, nominal proxy -> lower
    C = []
    C.append(dict(id='N1', name='Month-end equity-hedge rebalancing (S004), S&P 500-only proxy', mechanism='M06',
        G1='FAIL: catalogued as S004 (BLOCKED); another session appears to be gathering its equity data (Opus folder, 22:12Z). Coordinate, do not duplicate.',
        G2='FAIL: 26 month-ends in the M15 dev window (2022-11..2024-12)', G3='UNKNOWN until Melvin-Prins magnitudes are read (text is on disk)',
        G3b='FAIL: n=26', G4='PARTIAL: only AUD or NZD 0.01 fits P0 at a time', G5='PARTIAL: no foreign equity indices locally; S&P-only is a half-mechanism proxy'))
    C.append(dict(id='N2', name='US federal-holiday thin USD liquidity drift', mechanism='M39',
        G1='PASS: not in registry' if not mech_in_registry('M39') else 'FAIL', G2=f'FAIL: {holidays_in_dev()} weekday US federal holidays in 2022-11..2024-12',
        G3='FAIL: no documented FX magnitude, so gross >= 1.5 x cost cannot be argued', G3b='FAIL: n<40', G4='PASS for AUD/NZD 0.01', G5='PASS: calendar computable offline'))
    C.append(dict(id='N3', name='Non-FOMC macro-announcement-day (CPI/NFP) pre-release USD premium', mechanism='M40',
        G1='SIBLING of S011 (same F08 premium family); narrow mechanism new', G2=f'BORDERLINE: {bls_days()} BLS release days in the calendar file',
        G3='FAIL: Lucca-Moench (2015) report no pre-announcement drift for non-FOMC releases in equities; no FX evidence of a premium -> plausible gross ~0 < 2.4-pip cost',
        G3b='FAIL', G4='PASS for AUD/NZD 0.01', G5='PASS: trillzz_factory/data/bls_events.csv'))
    C.append(dict(id='N4', name='Cross-sectional 1-week currency reversal', mechanism='M42',
        G1='FAIL: sign-flip of S008/D2-20 (F02) chosen after seeing D2-20 lose; post-hoc', G2='PASS: ~97 weeks', G3='n/a', G3b='n/a',
        G4='FAIL: two legs breach $1,000 gross (D2-20: 0 of 97 weeks fit)', G5='PASS'))
    C.append(dict(id='N5', name='Gotobi / Tokyo-fix importer USD demand', mechanism='M41',
        G1='PASS: not in registry', G2='PASS: ~6 gotobi days/month', G3='PLAUSIBLE in USDJPY only', G3b='n/a',
        G4='n/a', G5='FAIL: no USDJPY data; effect is documented for JPY, not AUD/NZD/EUR/GBP'))
    C.append(dict(id='N6', name='Stop-loss cascade continuation through big figures (Osler 2005)', mechanism='M11*',
        G1='SIBLING of S010 (same F07 order-clustering evidence; S010 tested the take-profit side)', G2='PASS: hundreds of figure crossings',
        G3='FAIL: cascades last minutes and move a few pips; 1.5 x 2.4-pip base cost = 3.6 pips exceeds the plausible M15-capturable move',
        G3b='n/a', G4='PASS for AUD/NZD 0.01', G5='PARTIAL: M15 bid bars cannot time minute-scale cascades'))
    C.append(dict(id='N7', name='Long-horizon currency value: 5-year depreciation predicts next-month return (time-series, 4 currencies, monthly)', mechanism='M38',
        G1='PASS: F22 value family absent from the known registry (global novelty NOT claimed)',
        G2=f"PASS: {v['months']} monthly portfolio observations ({v['first_signal_month']} on), 4 currencies; signal is persistent so effective independence is lower",
        G3=f"PASS (economics): plausible {plausible_value_annual[0]}-{plausible_value_annual[1]}%/yr gross vs ~0.1%/yr turnover cost; financing markup is the main cost risk",
        G3b=f"FAIL (power): MDE {v['mde_annual_pct']}%/yr at t=3.0/80% vs plausible <= {plausible_value_annual[1]}%/yr",
        G4=f"FAIL: unstopped monthly hold; AUD |move|>125 pips (=$12.50 at 0.01) in {v['aud_months_abs_move_gt_125pips']:.0%} of months, NZD {v['nzd_months_abs_move_gt_125pips']:.0%}; EUR/GBP 0.01 notional >= ${v['eur_gbp_min_notional_0p01']}",
        G5='PASS: FRED H.10 DEXUS* 1999-01..2022-09 and BIS policy rates already on disk; spot fixes are not revised'))
    C.append(dict(id='N8', name='12-month time-series momentum on 1999-2022 daily H.10', mechanism='M01',
        G1='FAIL: same narrow mechanism as S001 (only the horizon differs)', G2='PASS', G3='n/a', G3b='n/a', G4='FAIL (monthly hold)', G5='PASS'))
    C.append(dict(id='N9', name='Dollar carry (LRV 2014): long/short USD basket on average rate differential', mechanism='M19*',
        G1='FAIL: same F10 carry family as S019, which found no value beyond USD exposure; dollar carry IS USD-exposure timing', G2='PASS', G3='n/a', G3b='n/a', G4='FAIL', G5='PASS'))

    def decide(c):
        f = lambda k: str(c[k]).startswith('FAIL')
        if f('G1') or f('G3') or f('G5'): d = 'DO_NOT_RUN'
        elif f('G2') or f('G3b') or str(c['G2']).startswith('BORDERLINE'): d = 'BOUNDING_DIAGNOSTIC'
        else: d = 'RUN'
        if str(c['G4']).startswith('FAIL') and d != 'DO_NOT_RUN': d += '+RESEARCH_ONLY'
        return d
    for c in C: c['decision'] = decide(c)
    df = pd.DataFrame(C); df.to_csv(HERE / 'gate_results.csv', index=False)
    (HERE / 'n7_unconditional_magnitudes.json').write_text(json.dumps(v, indent=1))
    print(df[['id', 'mechanism', 'decision']].to_string(index=False)); print(json.dumps(v, indent=1))

if __name__ == '__main__':
    main()
