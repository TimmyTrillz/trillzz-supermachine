"""Thread C batch C2 combiner (PREREG_C2_NEARMISS_PORTFOLIO_20261212.md).
K2 (PEAD follow g1.5 v3 T10 k3) and K3 (T2 long N100 T20 k3) + CONTROL (long every Monday T20 k3) are generated with
lane A's own code (search_b8 sim/costs, search_b11 runsig at $37.50). K1 comes from B's ledger (LEDGER_HR_B9_GC_v1_*).
Usage: python3 c2.py --src <dir of SYMBOL_M15_*.csv> --syms A,B,... [--k1 ledger_base.csv --k1s ledger_stress.csv] --tag NAME
"""
import sys, argparse, glob, json
import numpy as np, pandas as pd
sys.path.insert(0, '/mnt/project-files/strategy-research/search')
sys.path.insert(0, '/mnt/project-files/strategy-research/shared')
import types
_r = types.ModuleType('runner')
def _stats(r):
    r = np.asarray(r); n = len(r)
    if n < 2: return n, np.nan, np.nan
    return n, r.mean(), r.mean() / (r.std(ddof=1) / np.sqrt(n))
_r.stats = _stats; _r.Dd = {}; _r.prep = lambda *a, **k: None; _r.H = {}
sys.modules['runner'] = _r
import search_b8 as B
import search_b11 as A11
from families import atr
A11.BUD = 37.5
OUT = '/mnt/project-files/strategy-research/thread-c/results'

def load(src, s):
    fs = sorted(glob.glob(f'{src}/{s}_M15_*.csv')) + sorted(glob.glob(f'{src}/{s}_M15_*.csv.gz'))
    df = pd.concat([pd.read_csv(f) for f in fs])
    st = pd.to_datetime(df.server_time, format='%Y.%m.%d %H:%M')
    df.index = pd.DatetimeIndex(B.to_utc(st.reset_index(drop=True)).values)
    df = df[~df.index.duplicated()].sort_index(); df = df[df.index < '2024-12-31 21:00']; df['spr'] = 0.0
    if 'real_volume' not in df: df['real_volume'] = df.get('tick_volume', 0)
    h = df.resample('1h').agg({'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last', 'spr': 'first', 'real_volume': 'sum'}).dropna(subset=['open'])
    lab = (h.index + pd.Timedelta(hours=3)).floor('D')
    d = h.groupby(lab).agg(o=('open', 'first'), h=('high', 'max'), l=('low', 'min'), c=('close', 'last'), spr=('spr', 'median'), v=('real_volume', 'sum'), n=('close', 'size'))
    d = d[d.n >= 5]
    return d[(d.h >= d.l) & (d.c > 0)]

def pack(s, d):
    pk = {}
    for st in (False, True):
        cost, sx, swl, sws, nt, u = B.costs(s, d, st)
        pk[st] = (cost, sx, swl, sws, nt, u, 'stk')
    return pk

def comp_trades(s, d):
    pk = pack(s, d); A = atr(d); c = d.c
    gap = d.o - c.shift(1); vm = d.v.rolling(50).median().shift(1)
    ev = (gap.abs() > 1.5 * A.shift(1)) & (d.v > 3 * vm)
    k2 = (np.sign(gap) * ev).fillna(0)
    hi = c.rolling(100).max().shift(1); k3 = (c > hi).astype(int)
    ctl = pd.Series((d.index.weekday == 0).astype(int), index=d.index)
    return {'K2': A11.runsig(d, pk, A, k2, 3, 10), 'K3': A11.runsig(d, pk, A, k3, 3, 20), 'CTL': A11.runsig(d, pk, A, ctl, 3, 20)}

def k1_from_ledger(path, vid=None):
    L = pd.read_csv(path)
    if vid is not None: L = L[L.vid == vid]
    out = {}
    for s, g in L.groupby('sym'):
        e = pd.to_datetime(g.entry_t).values.astype('datetime64[ns]').astype('int64')
        x = pd.to_datetime(g.exit_t).values.astype('datetime64[ns]').astype('int64')
        out[s] = np.column_stack([e, x, g.R.values])
    return out

def combine(per_comp, maxopen=4):
    """per_comp: {comp: {sym: array(entry_ns, exit_ns, R)}} -> DataFrame of accepted trades (first come, first served)."""
    ev = []
    pri = {'K1': 0, 'K2': 1, 'K3': 2}
    for comp, lists in per_comp.items():
        for s, a in lists.items():
            for e, x, r in a: ev.append((int(e), pri[comp], s, int(x), float(r), comp))
    ev.sort()
    busy = {}; acc = []
    for e, _, s, x, r, comp in ev:
        busy = {k: v for k, v in busy.items() if v > e}
        if s in busy or len(busy) >= maxopen: continue
        busy[s] = x; acc.append((pd.Timestamp(e), pd.Timestamp(x), s, comp, r))
    return pd.DataFrame(acc, columns=['entry', 'exit', 'sym', 'comp', 'R'])

def month_clustered_t(df):
    m = df.groupby(df.entry.dt.to_period('M')).R.sum()
    n = len(df); mu = df.R.mean()
    se = np.sqrt((m - m.mean() * 0).pow(2).sum() - 0) / n if n else np.nan  # sum of squared monthly sums / n (cluster-robust, mean-zero null)
    # cluster-robust SE of the mean: sqrt(sum_g (sum_i (r_i - mu))^2) / n
    g = df.assign(dev=df.R - mu).groupby(df.entry.dt.to_period('M')).dev.sum()
    se = np.sqrt((g ** 2).sum()) / n
    return mu / se if se > 0 else np.nan

def welch_t(a, b):
    a, b = np.asarray(a), np.asarray(b)
    return (a.mean() - b.mean()) / np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))

def evaluate(src, syms, k1b=None, k1s=None, k1vid=None, tag='run'):
    comps = {st: {'K2': {}, 'K3': {}} for st in (False, True)}; ctl = {}
    for s in syms:
        try: d = load(src, s)
        except Exception as ex: print('skip', s, ex); continue
        if len(d) < 500: continue
        t = comp_trades(s, d)
        for st in (False, True):
            comps[st]['K2'][s] = t['K2'][st]; comps[st]['K3'][s] = t['K3'][st]
        ctl[s] = t['CTL'][False]
    if k1b:
        comps[False]['K1'] = k1_from_ledger(k1b, k1vid); comps[True]['K1'] = k1_from_ledger(k1s or k1b, k1vid)
    P = {st: combine(comps[st]) for st in (False, True)}
    b, s_ = P[False], P[True]
    ctlR = np.concatenate([a[:, 2] for a in ctl.values() if len(a)])
    yrs = b.groupby(b.entry.dt.year).R.sum()
    res = dict(tag=tag, n=len(b), mean_R=b.R.mean(), t_month_clustered=month_clustered_t(b), stress_mean=s_.R.mean(),
               control_mean=float(ctlR.mean()), welch_vs_control=welch_t(b.R, ctlR), pos_years=int((yrs > 0).sum()), years=len(yrs),
               comp_means=b.groupby('comp').R.mean().round(4).to_dict(), comp_n=b.groupby('comp').size().to_dict(),
               trades_per_year=len(b) / max(1, len(yrs)))
    import challenge_sim as CS
    tr = b[['entry', 'exit', 'R']]
    tr25 = combine(comps[False], 6)[['entry', 'exit', 'R']]
    try:
        rep = pd.concat([CS.report(tr, risks=(37.5,), horizons=(365, 1095), n=1000, maxopen=4),
                         CS.report(tr25, risks=(25.0,), horizons=(365, 1095), n=1000, maxopen=6),
                         CS.report(tr, risks=(37.5,), horizons=(365,), n=1000, maxopen=4, floating='stop').assign(view='stress_floating_stop')])
        rep.to_csv(f'{OUT}/C2_{tag}_challenge_report.csv', index=False); res['challenge'] = rep.to_dict('records')
    except Exception as ex:
        res['challenge'] = f'error {ex}'
    # G6 robustness
    top5 = b.drop(b.R.nlargest(5).index)
    best_sym = b.groupby('sym').R.sum().idxmax() if 'sym' in b else None
    no_best = b[b.sym != best_sym] if best_sym else b
    no_dom = b[~b.sym.isin(['NVDA', 'TSLA', 'META', 'AMD'])] if 'sym' in b else b
    res['G6'] = dict(drop_top5=float(top5.R.mean()), best_sym=best_sym, drop_best_sym=float(no_best.R.mean()), drop_dominant=float(no_dom.R.mean()),
                     passed=bool(top5.R.mean() > 0 and no_best.R.mean() > 0 and no_dom.R.mean() > 0))
    day = b.groupby(b.exit.dt.normalize()).R.sum(); wk = b.groupby(b.exit.dt.to_period('W')).R.sum()
    res['correlated_loss'] = dict(worst_day_R=float(day.min()), worst_week_R=float(wk.min()))
    cum = b.sort_values('exit').R.cumsum(); res['net_usd_37.5'] = float(b.R.sum() * 37.5); res['maxdd_usd_37.5'] = float((cum.cummax() - cum).max() * 37.5)
    b.to_csv(f'{OUT}/C2_{tag}_portfolio_trades.csv', index=False)
    return res

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--src'); ap.add_argument('--syms'); ap.add_argument('--k1'); ap.add_argument('--k1s')
    ap.add_argument('--k1vid'); ap.add_argument('--tag', default='run'); a = ap.parse_args()
    syms = a.syms.split(',') if a.syms else sorted({p.split('/')[-1].split('_M15_')[0] for p in glob.glob(a.src + '/*_M15_*')})
    r = evaluate(a.src, syms, a.k1, a.k1s, a.k1vid, a.tag)
    print(json.dumps(r, indent=1, default=str))
    json.dump(r, open(f'{OUT}/C2_{a.tag}_result.json', 'w'), indent=1, default=str)
