import sys, itertools, pickle, numpy as np, pandas as pd
from zoneinfo import ZoneInfo
from data import *
import run_search
from run_search import evaluate
from families2 import Ctx, concat
from families3 import sim_rows
LON = ZoneInfo('Europe/London')
FX7 = ['EURUSD','GBPUSD','AUDUSD','NZDUSD','USDJPY','USDCAD','USDCHF']
def run(stress):
    ctxs = {s: Ctx(s, stress) for s in FX7}
    spx = load_m15('US500').c
    mclose = spx.groupby(spx.index.to_period('M')).last()
    days = pd.bdate_range('2012-09-01', '2024-12-31')
    lastd = pd.Series(days, index=days).groupby(days.to_period('M')).max().values
    fixes = [pd.Timestamp(d.year, d.month, d.day, 16, 0, tz=LON).tz_convert('UTC').tz_localize(None) for d in pd.DatetimeIndex(lastd)]
    run_search.DSTART['X'] = '2012-09-01'; run_search.VS = pd.Timestamp('2018-01-01')
    rows, T = [], {}
    for phase, w, mode, filt in itertools.product(('pre', 'post'), (1, 2), ('rebal', 'mom'), ('none', 'big')):
        dfs = []
        for s in FX7:
            C = ctxs[s]; rr = []
            usd_base = s.startswith('USD')
            for fx in fixes:
                if phase == 'pre': et, xt = fx - pd.Timedelta(hours=w), fx
                else: et, xt = fx + pd.Timedelta(minutes=15), fx + pd.Timedelta(minutes=15) + pd.Timedelta(hours=w)
                sig_t = fx - pd.Timedelta(hours=w) if phase == 'pre' else fx - pd.Timedelta(hours=2)   # post: same info as a 2h pre entry
                pm = (fx.to_period('M') - 1)
                if pm not in mclose.index: continue
                k = spx.index.searchsorted(sig_t) - 1
                if k < 0: continue
                sig = spx.iloc[k]/mclose[pm] - 1
                if filt == 'big' and abs(sig) < 0.02: continue
                if sig == 0: continue
                sell_usd = (sig > 0) == (mode == 'rebal')
                side = (-1 if usd_base else 1) if sell_usd else (1 if usd_base else -1)
                if phase == 'post': side = -side
                ei = C.at([et])[0]; xi = C.at([xt])[0]
                if ei < 0 or xi <= ei or not np.isfinite(C.atr[ei]): continue
                rr.append((ei, side, 0.5*C.atr[ei], 0.0, xi, np.nan))
            dfs.append(sim_rows(C, rr, eprice=True))
        vid = f'X|FX7|{phase}|w{w}|{mode}|{filt}'
        r, keep = evaluate('X', concat(dfs), B=37.5)
        rows.append(dict(vid=vid, fam='X', sym='FX7', p_phase=phase, p_w=w, p_mode=mode, p_filt=filt, **r)); T[vid] = keep
    tag = 'stress' if stress else 'base'
    pd.DataFrame(rows).to_csv(f'out/ledger_B16_{tag}.csv', index=False); pickle.dump(T, open(f'out/trades_B16_{tag}.pkl', 'wb'))
    print(pd.DataFrame(rows)[['vid','nD','mRD','tD','nV','mRV','tV','yrsV']].round(3).to_string())
if __name__ == '__main__': run(len(sys.argv) > 1 and sys.argv[1] == 'stress')
