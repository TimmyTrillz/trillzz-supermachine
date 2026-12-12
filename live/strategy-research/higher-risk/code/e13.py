import sys, itertools, pickle, numpy as np, pandas as pd
from zoneinfo import ZoneInfo
import gc9
from gc9 import SCtx
from data import *
import families3, run_search
from families3 import ICtx, sim_rows
from families2 import concat
from run_search import evaluate
NY = ZoneInfo('America/New_York')
cal = pd.read_csv('/mnt/project-files/strategy-research/data/US_EVENT_CALENDAR_2010_2024.csv')
def ev_days(ev): return set(pd.to_datetime(cal[cal.event == ev].date))
def et(d, hh, mm): return pd.Timestamp(d.year, d.month, d.day, hh, mm, tz=NY).tz_convert('UTC').tz_localize(None)

def gens(ctxs, unit, mult):
    syms = list(ctxs)
    def finish(C, rows, ev_penalty):
        df = sim_rows(C, rows)
        if df is None or not len(df): return df
        if ev_penalty is not None:
            pen = ev_penalty[df.ei.values] if False else None
        return df
    def add_event_cost(C, df, flags):
        if df is None or not len(df): return df
        sp = C.sp[df.ei.values]
        upu = C.cm.usd_per_px(df.entry.values, df.ei.values)
        extra = (mult - 1)*sp*upu*np.asarray(flags)
        df = df.copy(); df['pnl_u'] -= extra; df['risk_u'] += extra; df['mae_u'] += extra; return df
    fomc = ev_days('FOMC')
    for ent, filt in itertools.product(('open', 'prev19'), ('none', 'trend')):
        dfs = []
        for s in syms:
            C = ctxs[s]; f = C.f; rows = []
            for d, r in f.iterrows():
                if d not in fomc: continue
                xt = et(d, 13, 45); xi = C.at([xt])[0]
                if ent == 'open': ei = int(r.io)
                else:
                    ei = C.at([d - pd.Timedelta(days=1) + pd.Timedelta(hours=19)])[0]
                    if (d - pd.Timedelta(days=1)).weekday() >= 5: continue
                if ei < 0 or xi <= ei: continue
                if filt == 'trend' and not (np.isfinite(r.sma50) and r.pc21 > r.sma50): continue
                rows.append((ei, 1, 1.0*r.atr, 0.0, xi, np.nan))
            dfs.append(sim_rows(C, rows, eprice=True))
        yield f'E1|{unit}|{ent}|{filt}', 'E1', unit, dict(ent=ent, filt=filt), concat(dfs)
    for w, mode in itertools.product((15, 30, 60), ('follow', 'fade')):
        dfs = []
        for s in syms:
            C = ctxs[s]; f = C.f; rows = []
            for d, r in f.iterrows():
                if d not in fomc: continue
                a = C.at([et(d, 14, 0)])[0]; ei = C.at([et(d, 14, 0) + pd.Timedelta(minutes=w)])[0]; ix = int(r.ix)
                if a < 0 or ei <= a or ix <= ei: continue
                mv = C.c[ei-1] - C.o[a]
                if mv == 0: continue
                side = int(np.sign(mv)) * (1 if mode == 'follow' else -1)
                rows.append((ei, side, 0.5*r.atr, 0.0, ix, np.nan))
            df = sim_rows(C, rows, eprice=True)
            dfs.append(add_event_cost(C, df, np.ones(len(df)) if df is not None else []))
        yield f'E2|{unit}|w{w}|{mode}', 'E2', unit, dict(w=w, mode=mode), concat(dfs)
    for ev, mode, filt in itertools.product(('CPI', 'NFP'), ('follow', 'fade'), ('any', 'big')):
        days = ev_days(ev); dfs = []
        for s in syms:
            C = ctxs[s]; f = C.f.dropna(subset=['pcash']); rows = []
            for d, r in f.iterrows():
                if d not in days: continue
                io = int(r.io); ei = io + 1; ix = int(r.ix)
                if ix <= ei or C.t[ei] - C.t[io] != pd.Timedelta(minutes=15): continue
                mv = C.o[io] - r.pcash
                if mv == 0 or (filt == 'big' and abs(mv) < 0.3*r.atr): continue
                side = int(np.sign(mv)) * (1 if mode == 'follow' else -1)
                rows.append((ei, side, 0.5*r.atr, 0.0, ix, np.nan))
            dfs.append(sim_rows(C, rows, eprice=True))
        yield f'E3|{unit}|{ev}|{mode}|{filt}', 'E3', unit, dict(ev=ev, mode=mode, filt=filt), concat(dfs)

def run(unit, stress):
    mult = 5.0 if stress else 3.0
    if unit == 'US2':
        ctxs = {s: ICtx(s, stress) for s in ('US500', 'US30')}; ds, vs = '2018-01-01', '2021-01-01'
    else:
        ctxs = {s: SCtx(s, stress) for s in US13}; ds, vs = '2015-01-01', '2022-01-01'
    run_search.VS = pd.Timestamp(vs)
    for k in ('E1', 'E2', 'E3'): run_search.DSTART[k] = ds
    rows, T = [], {}
    for vid, fam, u, p, df in gens(ctxs, unit, mult):
        r, keep = evaluate(fam, df, B=37.5)
        rows.append(dict(vid=vid, fam=fam, sym=u, **{f'p_{k}': v for k, v in p.items()}, **r)); T[vid] = keep
    tag = 'stress' if stress else 'base'
    pd.DataFrame(rows).to_csv(f'out/ledger_B13_{unit}_{tag}.csv', index=False); pickle.dump(T, open(f'out/trades_B13_{unit}_{tag}.pkl', 'wb'))
if __name__ == '__main__': run(sys.argv[1], len(sys.argv) > 2 and sys.argv[2] == 'stress')
