"""X1 Stage 0 preflight metrics. PERMITTED quantities only: completeness, event counts, bid/ask spreads, quote gaps,
UNSIGNED volatility (RMS / median absolute), clock convention and lot feasibility.  NO signed return means are computed,
no entry/exit timing is varied, and no profitability backtest is run.

Usage: python -I tools/stage0_metrics.py
"""
import hashlib, json, math, sys, zipfile
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import x1lib as X

PIP = 0.01
MONTHS = [201201, 201207, 201601, 201607]          # pre-declared in SAMPLE_PLAN.md
COMM_SIDE_USD = 0.07                               # $7 per standard lot per side (official amount; lot basis provisional)
SLIP_PIPS = 0.1                                    # per 0.01-lot market fill
PAPER_BP = 1.8                                     # Ito & Yamada (2017 WP) sec 5.2 / Fig 6: long 5m, short 5m around 00:55 GMT, 1999-2013, EBS trades, before costs
Z = 3.0 + 0.84
CONV = 'NY_LOCAL'   # EMPIRICALLY VERIFIED by tools/clock_audit.py (summer fix surge at the NY-local minute); HistData's stated fixed UTC-5 is WRONG for these files

def load(ym):
    zp = ROOT / 'raw' / 'histdata_usdjpy' / f'USDJPY_{ym}_T.zip'
    man = {json.loads(l)['month']: json.loads(l) for l in open(ROOT / 'raw' / 'HISTDATA_USDJPY_MANIFEST.jsonl')}
    assert hashlib.sha256(zp.read_bytes()).hexdigest() == man[ym]['sha256'], f'hash mismatch {ym}'
    with zipfile.ZipFile(zp) as z:
        name = [n for n in z.namelist() if n.lower().endswith('.csv')][0]
        d = pd.read_csv(z.open(name), header=None, names=['ts', 'bid', 'ask', 'vol'], dtype={'ts': str})
    d['stamp'] = pd.to_datetime(d.ts, format='%Y%m%d %H%M%S%f')
    return d

def at(series_t, series_v, t):
    """last quote at or before t; returns (value, staleness_seconds)"""
    i = series_t.searchsorted(t, side='right') - 1
    if i < 0:
        return np.nan, np.nan
    return series_v[i], (t - series_t[i]) / np.timedelta64(1, 's')

def month_stats(ym, cls):
    d = load(ym)
    q = dict(month=ym, rows=len(d), duplicate_stamps=int(d.stamp.duplicated().sum()),
             non_monotonic=int((d.stamp.diff() < pd.Timedelta(0)).sum()), ask_le_bid=int((d.ask <= d.bid).sum()),
             first_stamp=str(d.stamp.min()), last_stamp=str(d.stamp.max()), volume_all_zero=bool((d.vol == 0).all()))
    sp = (d.ask - d.bid) / PIP
    q['spread_pips_all'] = {k: round(float(v), 3) for k, v in sp.describe(percentiles=[.5, .9, .99]).items() if k in ('50%', '90%', '99%', 'max')}
    # ---- clock test: minute of day (stamp time) with most ticks, within 18:00-23:00 stamp (covers 19:55 and 20:55)
    mm = d.stamp.dt.hour * 60 + d.stamp.dt.minute
    win = mm[(mm >= 18 * 60) & (mm < 23 * 60)]
    cnt = win.value_counts()
    top = cnt.idxmax(); q['clock_peak_stamp_minute'] = f'{top // 60:02d}:{top % 60:02d}'
    q['clock_ticks_1955_vs_median'] = round(float(cnt.get(19 * 60 + 55, 0) / cnt.median()), 2)
    q['clock_ticks_2055_vs_median'] = round(float(cnt.get(20 * 60 + 55, 0) / cnt.median()), 2)
    us_dst = bool(X.NY.dst(datetime(ym // 100, ym % 100, 15)))
    q['us_dst_month'] = us_dst
    # rollover (17:00 New York) spread peak hour in stamp time
    hr = d.assign(h=d.stamp.dt.hour, s=sp).groupby('h').s.median()
    q['rollover_widest_median_spread_stamp_hour'] = int(hr.idxmax())
    # ---- per fixing day, stamps converted with the empirically verified convention CONV
    t = d.stamp.values; mid = ((d.bid + d.ask) / 2).values; spr = sp.values
    rows = []
    y, m = divmod(ym, 100)
    for day, c in cls.items():
        if (day.year, day.month) != (y, m):
            continue
        f = np.datetime64(X.utc_to_stamp(X.fix_utc(day), CONV))
        pts = {k: f + np.timedelta64(k, 'm') for k in (-5, 0, 5)}
        vals = {k: at(t, mid, v) for k, v in pts.items()}; sprs = {k: at(t, spr, v)[0] for k, v in pts.items()}
        lo, hi = t.searchsorted(f - np.timedelta64(10, 'm')), t.searchsorted(f + np.timedelta64(10, 'm'))
        seg = t[lo:hi]
        gaps = np.diff(seg) / np.timedelta64(1, 's') if len(seg) > 1 else np.array([1e9])
        complete = all(not np.isnan(vals[k][0]) and vals[k][1] <= 60 for k in vals)
        r_pre = (vals[0][0] - vals[-5][0]) / PIP; r_post = (vals[5][0] - vals[0][0]) / PIP
        rows.append(dict(day=str(day), cls=c, complete=complete, ticks_pm10=int(len(seg)), max_gap_s=float(gaps.max()) if len(seg) > 1 else None,
                         s50=sprs[-5], s55=sprs[0], s60=sprs[5], mid=vals[0][0],
                         abs_pre=abs(r_pre) if complete else np.nan, cycle_sq=(r_pre - r_post) ** 2 if complete else np.nan))
    return q, pd.DataFrame(rows)

def main():
    days = X.fixing_days(date(2010, 1, 1), date(2017, 12, 31)); cls, _ = X.classify(days)
    counts = Counter(cls.values())
    qs, dfs = [], []
    for ym in MONTHS:
        q, df = month_stats(ym, cls); qs.append(q); dfs.append(df.assign(month=ym))
    ev = pd.concat(dfs, ignore_index=True)
    ok = ev[ev.complete]
    rms_cycle = float(np.sqrt(ok.cycle_sq.mean())); medabs_pre = float(ok.abs_pre.median())
    n_special = counts['GOTOBI'] + counts['MONTH_END']
    mde = {'all_fixing_days_n': len(days), 'all_days_mde_pips': round(Z * rms_cycle / math.sqrt(len(days)), 3),
           'gotobi_plus_month_end_n': n_special, 'special_days_mde_pips': round(Z * rms_cycle / math.sqrt(n_special), 3),
           'gotobi_only_n': counts['GOTOBI'], 'gotobi_only_mde_pips': round(Z * rms_cycle / math.sqrt(counts['GOTOBI']), 3),
           'note': 'MDE uses RMS (>= sd, conservative) of the unsigned long5/short5 cycle return from the 4 sample months'}
    # ---- costs per 0.01 lot for the paper's cycle: buy 0.01 @-5m, sell 0.02 @fix, buy 0.01 @+5m (4 lot-sides, 3 fills)
    pv = 10.0 / ok.mid                                   # USD per pip at 0.01 lot (1,000 USD; pip = 0.01 JPY = 10 JPY)
    spread_cost = 0.5 * ok.s50 + ok.s55 + 0.5 * ok.s60
    comm = 4 * COMM_SIDE_USD / pv; slip = 4 * SLIP_PIPS
    cycle_cost = spread_cost + comm + slip
    gross_paper = PAPER_BP * ok.mid / 100.0              # 1 bp = mid/100 pips
    leg_cost = 0.5 * ok.s50 + 0.5 * ok.s55 + 2 * COMM_SIDE_USD / pv + 2 * SLIP_PIPS
    by_era = {}
    for era, g in ok.assign(cc=cycle_cost, gp=gross_paper, lc=leg_cost, sc=spread_cost, cm=comm).groupby(ok.month // 100):
        by_era[int(era)] = dict(days=len(g), median_mid=round(float(g.mid.median()), 2),
                                median_spread_at_fix_pips=round(float(g.s55.median()), 3), p90_spread_at_fix=round(float(g.s55.quantile(.9)), 3),
                                median_spread_5m_before=round(float(g.s50.median()), 3),
                                cycle_cost_median_pips=round(float(g.cc.median()), 3), of_which_spread=round(float(g.sc.median()), 3),
                                of_which_commission=round(float(g.cm.median()), 3), slippage=slip,
                                paper_gross_cycle_pips=round(float(g.gp.median()), 3),
                                cost_to_gross_ratio=round(float(g.cc.median() / g.gp.median()), 2),
                                gotobi_multiple_needed_for_gate=round(float(2 * g.cc.median() / g.gp.median()), 2),
                                gotobi_multiple_needed_to_break_even=round(float(g.cc.median() / g.gp.median()), 2))
    gate = dict(mde_rule='special-day MDE <= 1.5 pips', mde_value=mde['special_days_mde_pips'], mde_pass=mde['special_days_mde_pips'] <= 1.5,
                cost_rule='realistic cycle cost <= 0.5 x paper gross move (1.8 bp)',
                cost_pass_any_era=any(v['cost_to_gross_ratio'] <= 0.5 for v in by_era.values()),
                cost_pass_zero_commission=bool((float((spread_cost + slip).median()) / float(gross_paper.median())) <= 0.5),
                spread_plus_slip_only_ratio=round(float((spread_cost + slip).median() / gross_paper.median()), 2))
    feas = dict(contract_units_per_lot=100000, base_currency='USD', notional_0p01_usd=1000.0, notional_cap_usd=1000.0,
                fits_cap_alone=True, fits_cap_with_any_other_position=False,
                pip_value_0p01_usd_range=[round(float(pv.min()), 4), round(float(pv.max()), 4)],
                stop_pips_allowed_by_12p50=[round(float(12.5 / pv.max()), 0), round(float(12.5 / pv.min()), 0)],
                margin_1to100_usd=10.0, margin_1to30_usd=33.33,
                verification_status='Contract size 100,000 and 1:100 from FundedNext help pages (Opus OFFICIAL_BROKER_EVIDENCE.md); USDJPY min lot/step, spread, swap and commission lot basis NOT verified - owner must read the MT5 symbol specification')
    out = dict(clock_convention_used=CONV, sample_months=MONTHS, data_quality=qs, event_counts_2010_2017=dict(counts, fixing_days=len(days)),
               complete_sample_days=int(len(ok)), sample_days=int(len(ev)), unsigned=dict(rms_cycle_pips=round(rms_cycle, 3), median_abs_pre5_pips=round(medabs_pre, 3)),
               mde=mde, cost_by_era=by_era, gate=gate, feasibility=feas)
    (ROOT / 'outputs').mkdir(exist_ok=True)
    ev.drop(columns=['abs_pre', 'cycle_sq']).to_csv(ROOT / 'outputs' / 'stage0_fixing_day_quality.csv', index=False)
    (ROOT / 'outputs' / 'stage0_results.json').write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(out, indent=1, default=str))

if __name__ == '__main__':
    main()
