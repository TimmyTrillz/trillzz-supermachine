import itertools, pickle, sys, numpy as np, pandas as pd
from zoneinfo import ZoneInfo
from data import *
import run_search, families
from run_search import evaluate
from families2 import Ctx, concat
from families3 import sim_rows
tag = sys.argv[1] if len(sys.argv) > 1 else 'base'
P = '/mnt/project-files/strategy-research/data/cb_rates_20261212/'
md = pd.read_csv(P + 'cb_meeting_dates.csv'); md = md[md.type.isin(['scheduled_or_listed', 'quarterly_assessment'])]
md = md[md.bank.isin(['ECB', 'BoE', 'SNB', 'RBA'])]; md['d'] = pd.to_datetime(md.date)
md = md[(md.d >= '2010-01-01') & (md.d <= '2024-12-31')]
PAIR = dict(ECB='EURUSD', BoE='GBPUSD', SNB='USDCHF', RBA='AUDUSD'); CUR = dict(ECB='EUR', BoE='GBP', SNB='CHF', RBA='AUD')
TZ = dict(ECB='Europe/Berlin', BoE='Europe/London', SNB='Europe/Zurich', RBA='Australia/Sydney')
def dtime(b, d):
    if b == 'ECB': hh, mm = ((13, 45) if d <= pd.Timestamp('2022-06-30') else (14, 15)); w = 105
    elif b == 'BoE': hh, mm, w = 12, 0, 90
    elif b == 'SNB': hh, mm, w = 9, 30, 90
    else: hh, mm, w = 14, 30, 90
    t0 = pd.Timestamp(d.year, d.month, d.day, hh, mm, tz=ZoneInfo(TZ[b])).tz_convert('UTC').tz_localize(None)
    return t0, t0 + pd.Timedelta(minutes=w)
families.T0 = pd.Timestamp('2010-01-01'); ctxs = {p: Ctx(p, False) for p in PAIR.values()}
run_search.DSTART['R'] = '2010-01-01'; run_search.VS = pd.Timestamp('2018-01-01')
EV = []
for b, d in zip(md.bank, md.d):
    C = ctxs[PAIR[b]]; t0, t1 = dtime(b, d)
    i0 = int(C.t.searchsorted(t0)); i1 = int(C.t.searchsorted(t1))
    if i0 >= len(C.t) or i1 >= len(C.t) or C.t[i0] - t0 > pd.Timedelta(minutes=15) or C.t[i1] - t1 > pd.Timedelta(minutes=30): continue
    a = C.atr[i0]
    if not np.isfinite(a): continue
    EV.append((b, d, i0, i1, C.o[i1] - C.o[i0], a))
EV = pd.DataFrame(EV, columns=['bank', 'd', 'i0', 'i1', 'm', 'a'])
print('events', EV.groupby('bank').size().to_dict(), 'UTC decision times sample:', [str(dtime(b, pd.Timestamp(x))[0]) for b, x in (('ECB','2015-01-22'),('ECB','2023-07-27'),('BoE','2016-08-04'),('SNB','2015-03-19'),('RBA','2019-06-04'))])
rows = []; T = {}
for dr, q, H in itertools.product(('F', 'R'), (0.15, 0.30), (2, 6)):
    dfs = []
    for b, p in PAIR.items():
        C = ctxs[p]; rr = []; busy = -1
        for e in EV[(EV.bank == b) & (np.abs(EV.m) >= q * EV.a)].itertuples():
            ei = e.i1 + (1 if tag == "late" else 0)
            cap = int(C.t.searchsorted(C.t[ei].normalize() + pd.Timedelta(hours=19, minutes=45)))
            xi = min(int(C.t.searchsorted(C.t[ei] + pd.Timedelta(hours=H))), cap)
            if ei <= busy or xi >= len(C.t) or xi <= ei: continue
            side = int(np.sign(e.m)) * (1 if dr == 'F' else -1)      # pair direction (USDCHF: pair up = CHF down; follow the pair move)
            rr.append((ei, side, 0.5 * e.a, 0.0, xi, np.nan)); busy = xi
        dfs.append(sim_rows(C, rr, eprice=True))
    vid = f'CBP|{dr}|q{q}|H{H}'
    r, keep = evaluate('R', concat(dfs), B=37.5)
    rows.append(dict(vid=vid, fam='CBP', sym='CB4', p_dir=dr, p_q=q, p_H=H, **r)); T[vid] = keep
pd.DataFrame(rows).to_csv(f'out/ledger_B28_{tag}.csv', index=False); pickle.dump(T, open(f'out/trades_B28_{tag}.pkl', 'wb'))
pd.set_option('display.width', 250)
print(pd.DataFrame(rows)[['vid','nD','mRD','tD','nV','mRV','tV','yrsV']].round(3).to_string())
