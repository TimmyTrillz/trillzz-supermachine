import pickle, sys, numpy as np, pandas as pd
from zoneinfo import ZoneInfo
from data import *
import run_search, families
from run_search import evaluate
from families2 import Ctx, concat
from families3 import sim_rows
tag = sys.argv[1] if len(sys.argv) > 1 else 'base'
P = '/mnt/project-files/strategy-research/data/cb_rates_20261212/'
md = pd.read_csv(P + 'cb_meeting_dates.csv'); md = md[md.type.isin(['scheduled_or_listed'])]; md['d'] = pd.to_datetime(md.date)
ev = []
for d in md[md.bank == 'RBA'].d:
    if d.year < 2010: continue
    r = d + pd.Timedelta(days=14); r = r - pd.Timedelta(days=(r.weekday() - 1) % 7)       # Tuesday on/before +14d
    ev.append(('RBA', pd.Timestamp(r.year, r.month, r.day, 11, 30, tz=ZoneInfo('Australia/Sydney'))))
for d in md[md.bank == 'BoE'].d:
    if d.year < 2010 or d > pd.Timestamp('2015-07-09'): continue
    r = d + pd.Timedelta(days=14); r = r - pd.Timedelta(days=(r.weekday() - 2) % 7)       # Wednesday on/before +14d
    ev.append(('BoE', pd.Timestamp(r.year, r.month, r.day, 9, 30, tz=ZoneInfo('Europe/London'))))
PAIR = dict(RBA='AUDUSD', BoE='GBPUSD')
families.T0 = pd.Timestamp('2010-01-01'); ctxs = {p: Ctx(p, False) for p in PAIR.values()}
run_search.DSTART['R'] = '2010-01-01'; run_search.VS = pd.Timestamp('2018-01-01')
EV = []
for b, t in ev:
    C = ctxs[PAIR[b]]; t0 = t.tz_convert('UTC').tz_localize(None); t1 = t0 + pd.Timedelta(minutes=90)
    if t0 > pd.Timestamp('2024-12-31'): continue
    i0 = int(C.t.searchsorted(t0)); i1 = int(C.t.searchsorted(t1))
    if i1 >= len(C.t) or C.t[i0] - t0 > pd.Timedelta(minutes=15) or C.t[i1] - t1 > pd.Timedelta(minutes=30): continue
    a = C.atr[i0]
    if np.isfinite(a): EV.append((b, t0, i0, i1, C.o[i1] - C.o[i0], a))
EV = pd.DataFrame(EV, columns=['bank', 't0', 'i0', 'i1', 'm', 'a'])
print('events', EV.groupby('bank').size().to_dict(), EV.groupby('bank').t0.agg(['min', 'max']).to_dict())
rows = []; T = {}
for H in (2, 6):
    dfs = []
    for b, p in PAIR.items():
        C = ctxs[p]; rr = []; busy = -1
        for e in EV[(EV.bank == b) & (np.abs(EV.m) >= 0.15 * EV.a)].itertuples():
            ei = e.i1; cap = int(C.t.searchsorted(C.t[ei].normalize() + pd.Timedelta(hours=19, minutes=45)))
            xi = min(int(C.t.searchsorted(C.t[ei] + pd.Timedelta(hours=H))), cap)
            if ei <= busy or xi >= len(C.t) or xi <= ei: continue
            rr.append((ei, int(np.sign(e.m)), 0.5 * e.a, 0.0, xi, np.nan)); busy = xi
        dfs.append(sim_rows(C, rr, eprice=True))
    vid = f'CBM|F|q0.15|H{H}'; df = concat(dfs)
    r, keep = evaluate('R', df, B=37.5)
    R = keep.R.values; y = keep.entry_t.dt.year; ym = keep.groupby(y).R.mean()
    rows.append(dict(vid=vid, n=len(R), mR=R.mean(), t=R.mean() / R.std(ddof=1) * np.sqrt(len(R)), yrs_pos=f'{(ym > 0).sum()}/{len(ym)}', **r)); T[vid] = keep
    print(vid, keep.groupby('sym').R.agg(['count', 'mean']).round(3).to_dict() if 'sym' in keep else '')
pd.DataFrame(rows).to_csv(f'out/ledger_B29_{tag}.csv', index=False); pickle.dump(T, open(f'out/trades_B29_{tag}.pkl', 'wb'))
print(pd.DataFrame(rows)[['vid','n','mR','t','yrs_pos','nD','mRD','nV','mRV']].round(3).to_string())
