"""X3: powered replication of S009-AP on HistData 2010-2017 (spec X3_FROZEN_SPEC.md, hash-locked; X3_IMPLEMENTATION_NOTE.md).
Imports the UNMODIFIED Opus strategy, indicators and engines (read-only); only common.EVAL_START is set at runtime."""
import sys, json, math, hashlib
from datetime import datetime
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OPUS_SRC = Path(r'C:/Users/joshp/Downloads/TRILLZZ_TRUE_OPUS_CLEAN_START_20261120/TRILLZZ_TRUE_OPUS_100/src')
lock = json.loads((ROOT / 'X3_lock.json').read_text())
assert hashlib.sha256((ROOT / lock['spec']).read_bytes()).hexdigest() == lock['sha256'], 'FROZEN SPEC CHANGED - refusing to run'
sys.path.insert(0, str(OPUS_SRC))
from fxlab.data import Bars, PIP
from fxlab import engine as E1, engine_v4 as E4
import fxlab.strategies.common as C
import fxlab.strategies.s009_home_hours_segmentation as S009
C.EVAL_START = datetime(2010, 2, 1)                     # the ONLY runtime change (evaluation window)
SYNTHETIC = range(2010, 2015); FLOATING = range(2015, 2018)

def load_bars(sym):
    d = pd.read_csv(ROOT / 'data' / 'bars' / f'{sym}_M15_BID_2010_2017.csv.gz', parse_dates=['broker_time'])
    assert d.broker_time.max() < pd.Timestamp('2018-01-01 12:00'), 'reserved-period data present'
    b = Bars(sym)
    b.ts = [t.to_pydatetime() for t in d.broker_time]; b.ts_str = [t.strftime('%Y.%m.%d %H:%M:%S') for t in b.ts]
    b.o, b.h, b.l, b.c = (d[c].astype(float).tolist() for c in ('open_bid', 'high_bid', 'low_bid', 'close_bid'))
    b.tv = d.tick_volume.astype(int).tolist(); b.spr_pts = [0] * len(d); b.n = len(d)
    return b

def observed_cost():
    o = pd.read_csv(ROOT / 'outputs' / 'observed_spread_by_broker_hour_floating_months.csv')
    o = o[(o.month // 100).isin(FLOATING)]
    sp = {p: float(g['h09'].median()) for p, g in o.groupby('pair')}
    return E1.CostModel('OBSERVED_SPREAD_C14', sp, rollover_mult=1.0, commission_usd_rt=0.14), sp

COSTS = {'ZERO': E1.ZERO, 'BASE_C07': E1.BASE,
         'BASE_C14': E1.CostModel('BASE_C14', dict(E1.BASE.spread_pips), commission_usd_rt=0.14),
         'STRESS_C14': E1.CostModel('STRESS_C14', dict(E1.STRESS.spread_pips), rollover_mult=3.0, entry_slip_pips=0.3, stop_slip_pips=1.0, commission_usd_rt=0.14)}

def nw_t(x, lag=5):
    x = np.asarray(x, float); n = len(x); e = x - x.mean(); g = e @ e / n
    for L in range(1, lag + 1): g += 2 * (1 - L / (lag + 1)) * (e[L:] @ e[:-L]) / n
    return float(x.mean() / math.sqrt(g / n)) if g > 0 else float('nan')

def block_ci(x, B=10000, L=10, seed=18):
    x = np.asarray(x, float); n = len(x); rng = np.random.default_rng(seed); p = 1 / L
    idx = np.empty((B, n), dtype=np.int64); idx[:, 0] = rng.integers(0, n, B)
    for t in range(1, n):
        new = rng.random(B) < p; idx[:, t] = np.where(new, rng.integers(0, n, B), (idx[:, t - 1] + 1) % n)
    m = x[idx].mean(1); return [round(float(v), 4) for v in np.quantile(m, [.025, .975])]

def stats(df):
    x = df.pnl_usd.values; daily = df.groupby('day').pnl_usd.sum()
    eq = np.cumsum(daily.values); dd = float((np.maximum.accumulate(np.r_[0, eq]) - np.r_[0, eq]).max())
    gp, gl = x[x > 0].sum(), -x[x < 0].sum()
    return dict(trades=len(x), win_rate=round(float((x > 0).mean()), 4), profit_factor=round(float(gp / gl), 3) if gl else None,
                total_usd=round(float(x.sum()), 2), expectancy_usd=round(float(x.mean()), 4), expectancy_pips=round(float(df.pnl_pips.mean()), 3),
                max_closed_dd_usd=round(dd, 2), daily_nw_t=round(nw_t(daily.values), 3), daily_mean_ci95_usd=block_ci(daily.values),
                by_year={int(y): dict(trades=len(g), usd=round(float(g.pnl_usd.sum()), 2)) for y, g in df.groupby('year')},
                by_pair={s: round(float(g.pnl_usd.sum()), 2) for s, g in df.groupby('symbol')})

def main():
    data = {s: load_bars(s) for s in ('AUDUSD', 'NZDUSD')}
    ctx = C.Context(data=data)
    sigs = S009.generate(ctx, S009.VARIANTS[1])                          # AP leg only, original frozen parameters
    acc, _ = E1.accept_non_overlapping(data, sigs, E1.BASE, 'X3_S009AP')   # original S009 pipeline step (parity note 1)
    prep = E4.PreparedV4(data); obs_cm, obs_sp = observed_cost(); res = {}; frames = {}
    for name, cm in list(COSTS.items()) + [('OBSERVED_SPREAD_C14', obs_cm)]:
        tr = E4.simulate_fixed(prep, acc, cm, 'X3_S009AP')
        df = pd.DataFrame([t._asdict() for t in tr])
        df['entry_time'] = [data[s].ts[i] for s, i in zip(df.symbol, df.entry_i)]
        df['day'] = pd.to_datetime(df.entry_time).dt.normalize(); df['year'] = pd.to_datetime(df.entry_time).dt.year
        if name == 'OBSERVED_SPREAD_C14': df = df[df.year.isin(FLOATING)]
        frames[name] = df; df.to_csv(ROOT / 'x3' / f'X3_trades_{name}.csv', index=False)
        res[name] = stats(df)
        if name != 'OBSERVED_SPREAD_C14':
            res[name]['floating_years_only_2015_2017'] = stats(df[df.year.isin(FLOATING)])
            res[name]['synthetic_years_only_2010_2014'] = stats(df[df.year.isin(SYNTHETIC)])
    z, b14 = frames['ZERO'], frames['BASE_C14']
    gross_pips = res['ZERO']['expectancy_pips']; cost_pips = round(float(((z.pnl_usd.values - b14.pnl_usd.values) / 0.10).mean()), 3)
    B = res['BASE_C14']; yrs_pos = sum(v['usd'] > 0 for v in B['by_year'].values())
    if B['expectancy_usd'] <= 0 or gross_pips <= 0 or gross_pips < cost_pips:
        dec = 'REJECT' + (' (gross < cost)' if 0 < gross_pips < cost_pips else ' (no gross predictability)' if gross_pips <= 0 else '')
    elif B['daily_nw_t'] >= 3.0 and res['STRESS_C14']['expectancy_usd'] > 0 and yrs_pos >= 6 and min(B['by_pair'].values()) > 0:
        dec = 'PASS'
    else:
        dec = 'INCONCLUSIVE'
    # P0 account view: AUD leg only (pre-declared), $12.50 risk check, $50 daily pause / $150 shutdown on closed equity
    p0 = {}
    for name in ('BASE_C07', 'BASE_C14', 'STRESS_C14'):
        a = frames[name][frames[name].symbol == 'AUDUSD'].sort_values('entry_time')
        sp = COSTS[name].spread_pips['AUDUSD']; slip = COSTS[name].entry_slip_pips + COSTS[name].stop_slip_pips
        risk = 0.10 * (a.stop_pips + sp + slip) + COSTS[name].commission_usd_rt
        ok = a[risk <= 12.5]; eq = 0.0; peak = 0.0; shut = None; dd = 0.0
        for d, pnl in ok.groupby('day').pnl_usd.sum().items():
            if shut: break
            eq += pnl; peak = max(peak, eq); dd = max(dd, peak - eq)
            if eq <= -150: shut = str(d.date())
        yrs = 8
        p0[name] = dict(trades=len(a), refused_risk_over_12p50=int((risk > 12.5).sum()), net_usd=round(float(ok.pnl_usd.sum()), 2),
                        usd_per_year=round(float(ok.pnl_usd.sum()) / yrs, 2), max_closed_dd_usd=round(dd, 2), shutdown_150_hit_on=shut,
                        daily_pause_possible=bool(risk.max() >= 50), note='one 0.01 AUD trade per day; max single-day loss <= its stop risk')
    out = dict(lock=lock, implementation_note='X3_IMPLEMENTATION_NOTE.md', signals=len(sigs), accepted=len(acc),
               gross_mean_pips_per_trade=gross_pips, gross_daily_nw_t=res['ZERO']['daily_nw_t'], base_c14_cost_pips_per_trade=cost_pips,
               observed_spreads_h09_floating_years=obs_sp, years_positive_base_c14=int(yrs_pos), decision=dec, results=res, p0_account=p0)
    (ROOT / 'x3' / 'X3_results.json').write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps({k: out[k] for k in ('signals', 'accepted', 'gross_mean_pips_per_trade', 'gross_daily_nw_t', 'base_c14_cost_pips_per_trade', 'years_positive_base_c14', 'decision')}, indent=1))
    for k, v in res.items():
        print(k, {x: v[x] for x in ('trades', 'win_rate', 'profit_factor', 'total_usd', 'expectancy_pips', 'max_closed_dd_usd', 'daily_nw_t', 'daily_mean_ci95_usd', 'by_pair')})
        print('   by_year', {y: w['usd'] for y, w in v['by_year'].items()})
        if 'floating_years_only_2015_2017' in v:
            f, s = v['floating_years_only_2015_2017'], v['synthetic_years_only_2010_2014']
            print('   floating 2015-17:', f['total_usd'], 't', f['daily_nw_t'], '| synthetic 2010-14:', s['total_usd'], 't', s['daily_nw_t'])
    print(json.dumps(p0, indent=1))

if __name__ == '__main__':
    main()
