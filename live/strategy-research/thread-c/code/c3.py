"""Thread C batch C3: month-end rebalancing pressure (PREREG_C3_MONTHEND_REBALANCING_20261212.md).
Bond yields: thread-c/data/ust10y_last8_per_month_2015_2024.txt (US Treasury par curve 10y, last 8 Treasury days/month;
only the prior month-end and T-5 yields are needed for the cumulative 60/40 drift)."""
import sys, json, math
import numpy as np, pandas as pd
sys.path.insert(0, '/mnt/project-files/strategy-research/thread-c/code')
import c1
BASE = c1.BASE; OUT = c1.OUT

def load_yields():
    s = open(BASE + '/data/ust10y_last8_per_month_2015_2024.txt').read().strip()
    rows = []
    for blk in s.split(';'):
        ym, vals = blk.split('=')
        y, m = 2000 + int(ym[:2]), int(ym[2:])
        for v in vals.split(','):
            d, yl = v.split(':'); rows.append((pd.Timestamp(y, m, int(d)), float(yl)))
    return pd.Series(dict(rows)).sort_index()

def yield_at(Y, day):
    s = Y[Y.index <= day]
    return float(s.iloc[-1]) if len(s) and (day - s.index[-1]).days <= 7 else None

def atr20(close):
    # close-to-close ATR proxy (daily bars built from closes): mean abs change over 20 days
    return close.diff().abs().rolling(20).mean()

def run(sym, theta, reversal, spread, mk=0.025, spread_mult=1.0, shift=0):
    px = c1.daily_close(sym); Y = load_yields(); R = c1.rates_monthly()['US']
    a = atr20(px); idx = px.index
    months = sorted(set((d.year, d.month) for d in idx))
    trades = []
    for (y, m) in months:
        md = idx[(idx.year == y) & (idx.month == m)]
        if len(md) < 18: continue
        T = md[-1]
        prev = idx[idx < md[0]]
        if len(prev) == 0: continue
        reset = prev[-1]
        e_i, x_i = len(md) - 6 - shift, len(md) - 2 - shift   # T-5 and T-1 (shift=10 -> placebo T-15..T-11)
        if e_i < 0: continue
        ent, ext = md[e_i], md[x_i]
        y0, y1 = yield_at(Y, reset), yield_at(Y, ent)
        if y0 is None or y1 is None or np.isnan(a.loc[ent]): continue
        re = px.loc[ent] / px.loc[reset] - 1
        rb = -8.0 * (y1 - y0) / 100 + y0 / 100 * (ent - reset).days / 365
        w = 0.6 * (1 + re) / (0.6 * (1 + re) + 0.4 * (1 + rb)); dev = w - 0.6
        if abs(dev) < theta: continue
        legs = [(ent, ext, -np.sign(dev))]
        if reversal and shift == 0:
            nxt = idx[idx > T]
            if len(nxt) >= 2: legs.append((T, nxt[1], np.sign(dev)))
        for (e, x, side) in legs:
            if side == 0: continue
            stop = 2.5 * float(a.loc[e]); units = math.floor(37.5 / stop / 0.1) * 0.1
            if units < 0.1: continue
            path = px.loc[e:x]; pnl = None
            for d, p in path.iloc[1:].items():
                move = (p - px.loc[e]) * side
                if move <= -stop or d == x:
                    pnl = move * units; xd = d; break
            nights = (xd - e).days
            rate = float(R.reindex([e], method='ffill').iloc[0]) if e >= R.index[0] else 0.0
            fin = (units * px.loc[e]) * ((rate + mk) if side > 0 else mk) / 365 * nights
            cost = units * spread * spread_mult * (1 + 0.25 * 2)
            trades.append(dict(entry=e, exit=xd, side=side, dev=dev, leg='rev' if e == T else 'me', R=(pnl - fin - cost) / 37.5))
    return pd.DataFrame(trades)

def tstat(r):
    r = np.asarray(r); return r.mean() / (r.std(ddof=1) / np.sqrt(len(r))) if len(r) > 2 else np.nan

if __name__ == '__main__':
    from math import erf
    class stats:
        class t:
            @staticmethod
            def cdf(x, df): return 0.5*(1+erf(x/2**0.5))
    res = []; ledgers = {}
    for theta in (0.0, 0.01):
        for rev in (False, True):
            b = run('US500', theta, rev, 0.6); s = run('US500', theta, rev, 0.6, mk=0.035, spread_mult=2.0)
            pl = run('US500', theta, False, 0.6, shift=10); u30 = run('US30', theta, rev, 2.5)
            t = tstat(b.R); p = 1 - stats.t.cdf(t, len(b) - 1)
            yrs = b.groupby(b.entry.dt.year).R.sum()
            me = b[b.leg == 'me']
            res.append(dict(theta=theta, reversal=rev, n=len(b), mean_R=b.R.mean(), t=t, p=p, stress_mean=s.R.mean(),
                            pos_years=int((yrs > 0).sum()), years=len(yrs), placebo_mean=pl.R.mean(),
                            us30_mean=u30.R.mean(), me_leg_mean=me.R.mean(), y2024=b[b.entry.dt.year == 2024].R.mean()))
            ledgers[f'th{theta}_rev{int(rev)}'] = b
    df = pd.DataFrame(res)
    ps = df.p.values; order = np.argsort(ps); m = len(ps); holm = np.empty(m)
    run_max = 0
    for k, i in enumerate(order):
        run_max = max(run_max, min(1, (m - k) * ps[i])); holm[i] = run_max
    df['p_holm'] = holm
    df['pass'] = (df.mean_R > 0) & (df.stress_mean > 0) & (df.p_holm <= 0.05) & (df.n >= 90) & (df.pos_years >= 6) & \
                 (df.mean_R > df.placebo_mean) & (df.us30_mean > 0)
    print(df.to_string())
    df.to_csv(OUT + '/C3_results.csv', index=False)
    pd.concat([v.assign(variant=k) for k, v in ledgers.items()]).to_csv(OUT + '/C3_ledger.csv', index=False)
