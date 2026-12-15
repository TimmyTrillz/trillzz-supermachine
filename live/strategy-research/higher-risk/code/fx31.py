import sys, os, re, glob, pickle, numpy as np, pandas as pd
from zoneinfo import ZoneInfo
from data import *
import run_search, families
from run_search import evaluate
from families2 import Ctx, concat
from families3 import sim_rows
tag = sys.argv[1] if len(sys.argv) > 1 else 'base'
B = '/mnt/project-files/strategy-research/thread-c'
ET = ZoneInfo('America/New_York'); MON = {m: i + 1 for i, m in enumerate(['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'])}
def news():   # copied from thread-c/code/c10.py (High impact, timed events)
    rows = []
    for f in sorted(glob.glob(f'{B}/data/ff_calendar/20*_*.csv')):
        y = int(os.path.basename(f).split('_')[0]); df = pd.read_csv(f, dtype=str, keep_default_na=False); lt = None; ld = None
        for r in df.itertuples():
            mm = re.match(r'([A-Za-z]{3})([A-Za-z]{3}) (\d+)', r.Date.strip())
            if not mm: continue
            d = (y, MON[mm.group(2)], int(mm.group(3))); t = r.Time.strip()
            if t == '' and ld == d: t = lt
            lt = t; ld = d; tm = re.match(r'(\d+):(\d+)(am|pm)', t or '')
            if not tm or not r.Impact.startswith('High'): continue
            h = int(tm.group(1)) % 12 + (12 if tm.group(3) == 'pm' else 0)
            rows.append((pd.Timestamp(year=d[0], month=d[1], day=d[2], hour=h, minute=int(tm.group(2)), tz=ET).tz_convert('UTC').tz_localize(None), r.Currency))
    return pd.DataFrame(rows, columns=['t', 'ccy'])
N = news(); N = N[N.t.dt.hour < 20]; N['day'] = N.t.dt.normalize()
NEWSDAY = set(zip(N.ccy, N.day))
print('High events', len(N), N.t.min(), N.t.max())
FX7 = ['EURUSD','GBPUSD','AUDUSD','NZDUSD','USDJPY','USDCAD','USDCHF']
families.T0 = pd.Timestamp('2010-01-01'); ctxs = {p: Ctx(p, False) for p in FX7}
run_search.DSTART['R'] = '2010-01-01'; run_search.VS = pd.Timestamp('2017-01-01')
END = pd.Timestamp('2023-04-01')
rows = []; T = {}
for k in (0.5, 0.8):
    for cond in ('quiet', 'news'):
        dfs = []; nq = 0
        for p, C in ctxs.items():
            rr = []
            for day in pd.date_range("2010-01-04", "2023-03-31", freq="B"):   # C.days starts 2015 (families2 import-time T0)
                if day >= END: break
                if day.weekday() >= 5: continue
                nd = ((p[:3], day) in NEWSDAY) or ((p[3:], day) in NEWSDAY)
                if (cond == 'quiet') == nd: continue
                i7 = C.at([day + pd.Timedelta(hours=7)])[0]; i8 = C.at([day + pd.Timedelta(hours=8)])[0]
                icap = C.at([day + pd.Timedelta(hours=19, minutes=45)])[0]
                if min(i7, i8, icap) < 0: continue
                a = C.atr[i7]
                if not np.isfinite(a): continue
                o7 = C.o[i7]; last = int(C.t.searchsorted(day + pd.Timedelta(hours=15, minutes=45)))
                for j in range(i8, min(last, icap - 1) + 1):
                    if C.t[j].normalize() != day: break
                    ext = C.c[j] - o7
                    if abs(ext) >= k * a:
                        side = -int(np.sign(ext)); ei = j + 1
                        if ei >= icap: break
                        tgt = abs(C.o[ei] - o7)       # distance to target from entry open
                        if side * (o7 - C.o[ei]) <= 0: break   # already back through o7 at entry: skip
                        rr.append((ei, side, 0.4 * a, tgt, icap, np.nan)); break
            nq += len(rr); dfs.append(sim_rows(C, rr, eprice=True))
        vid = f'QD|{cond}|k{k}'
        r, keep = evaluate('R', concat(dfs), B=37.5)
        ym = keep.groupby(keep.entry_t.dt.year).R.mean()
        rows.append(dict(vid=vid, counted=cond == 'quiet', yrs_pos=f'{(ym[ym.index >= 2017] > 0).sum()}/{(ym.index >= 2017).sum()}', **r)); T[vid] = keep
pd.DataFrame(rows).to_csv(f'out/ledger_B31_{tag}.csv', index=False); pickle.dump(T, open(f'out/trades_B31_{tag}.pkl', 'wb'))
pd.set_option('display.width', 250)
print(pd.DataFrame(rows)[['vid','nD','mRD','tD','nV','mRV','tV','yrs_pos']].round(3).to_string())
