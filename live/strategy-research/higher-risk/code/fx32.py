import pickle, sys, numpy as np, pandas as pd
from zoneinfo import ZoneInfo
from data import *
import run_search, families
from run_search import evaluate
from families2 import Ctx, concat
from families3 import sim_rows
tag = sys.argv[1] if len(sys.argv) > 1 else 'base'
NY = ZoneInfo('America/New_York'); FX7 = ['EURUSD','GBPUSD','AUDUSD','NZDUSD','USDJPY','USDCAD','USDCHF']
cal = pd.read_csv('/mnt/project-files/strategy-research/data/US_EVENT_CALENDAR_2010_2024.csv')
F = pd.to_datetime(cal[cal.event == 'FOMC'].date).sort_values()
CTRL = sorted(set(d - pd.offsets.BDay(k) for d in F for k in range(1, 8)) - set(F))
families.T0 = pd.Timestamp('2010-01-01'); ctxs = {p: Ctx(p, False) for p in FX7}
run_search.DSTART['R'] = '2010-01-01'; run_search.VS = pd.Timestamp('2018-01-01')
rows = []; T = {}
for S in (7, 1):
    for setname, days in (('FOMC', F), ('ctrl', CTRL)):
        dfs = []
        for p, C in ctxs.items():
            side = 1 if p.endswith('USD') else -1; rr = []
            for d in days:
                te = d + pd.Timedelta(hours=S)
                tx = pd.Timestamp(d.year, d.month, d.day, 13, 45, tz=NY).tz_convert('UTC').tz_localize(None)
                ei, xi = C.at([te, tx])
                if ei < 0 or xi <= ei or not np.isfinite(C.atr[ei]): continue
                rr.append((ei, side, 0.75 * C.atr[ei], 0.0, xi, np.nan))
            dfs.append(sim_rows(C, rr, eprice=True))
        r, keep = evaluate('R', concat(dfs), B=37.5)
        ev = keep.groupby(keep.entry_t.dt.normalize()).R.mean(); y = ev.groupby(ev.index.year).mean()
        tE = ev.mean() / ev.std(ddof=1) * np.sqrt(len(ev))
        vid = f'PF|{setname}|S{S:02d}'
        rows.append(dict(vid=vid, n_trades=len(keep), n_events=len(ev), mR_event=ev.mean(), t_event=tE,
                         D=ev[ev.index < '2018'].mean(), V=ev[ev.index >= '2018'].mean(), yrs_pos=f'{(y > 0).sum()}/{len(y)}'))
        T[vid] = keep
pd.DataFrame(rows).to_csv(f'out/ledger_B32_{tag}.csv', index=False); pickle.dump(T, open(f'out/trades_B32_{tag}.pkl', 'wb'))
print(pd.DataFrame(rows).round(3).to_string())
