import itertools, pickle, sys, numpy as np, pandas as pd
from zoneinfo import ZoneInfo
from data import *
import run_search
from run_search import evaluate
from families2 import Ctx, concat
from families3 import sim_rows
stress = len(sys.argv) > 1 and sys.argv[1] == 'stress'
NY = ZoneInfo('America/New_York'); FX7 = ['EURUSD','GBPUSD','AUDUSD','NZDUSD','USDJPY','USDCAD','USDCHF']
cal = pd.read_csv('/mnt/project-files/strategy-research/data/US_EVENT_CALENDAR_2010_2024.csv')
EV = {}
for e, (hh, mm) in (('NFP', (8, 30)), ('CPI', (8, 30)), ('FOMC', (14, 0))):
    EV[e] = pd.DatetimeIndex([pd.Timestamp(x.year, x.month, x.day, hh, mm, tz=NY).tz_convert('UTC').tz_localize(None) for x in pd.to_datetime(cal[cal.event == e].date)])
ctxs = {s: Ctx(s, stress) for s in FX7}
run_search.DSTART['N'] = '2010-01-01'; run_search.VS = pd.Timestamp('2018-01-01')
mult = 5.0 if stress else 3.0; xslip_pips = 4.0 if stress else 2.0
rows = []; T = {}
for unit, d, stp, ex in itertools.product(('ALL', 'NFP', 'CPI', 'FOMC'), (0.1, 0.2, 0.3), ('opp', 'atr'), ('60m', 'eod')):
    evs = EV['NFP'].append(EV['CPI']).append(EV['FOMC']) if unit == 'ALL' else EV[unit]
    dfs = []
    for s, C in ctxs.items():
        tab = TABLE_PIPS[s]*pip(s); xs = xslip_pips*pip(s); rr = []; amb = []
        r0s = C.at(evs)
        for r0 in r0s[r0s > 0]:
            if r0 + 2 >= len(C.t) or not np.isfinite(C.atr[r0]): continue
            atr = C.atr[r0]; p0 = C.o[r0]; up = p0 + d*atr; dn = p0 - d*atr
            cap = C.at([C.t[r0].normalize() + pd.Timedelta(hours=19, minutes=45)])[0]
            if cap <= r0 + 1: continue
            hit = None
            for j in (r0, r0 + 1):
                hu = C.h[j] + mult*tab >= up; hd = C.l[j] <= dn
                if hu and hd: hit = ('amb', j); break
                if hu: hit = (1, j); break
                if hd: hit = (-1, j); break
            if hit is None: continue
            side, j = hit
            sd = 2*d*atr if stp == 'opp' else 0.5*atr
            if side == 'amb':
                amb.append((j, sd)); continue
            ep = (max(up, C.o[j] + mult*tab) + xs) if side > 0 else (min(dn, C.o[j]) - xs)
            xi = min(int(C.t.searchsorted(C.t[j] + pd.Timedelta(minutes=60))), cap) if ex == '60m' else cap
            if xi <= j: continue
            rr.append((j, side, sd, 0.0, xi, ep))
        df = sim_rows(C, rr, eprice=True)
        if amb:   # ambiguous both-sides bars: full stop loss + costs
            a = np.array(amb); ii = a[:, 0].astype(int)
            A = C.sim(ii, np.ones(len(ii), int), a[:, 1], np.zeros(len(ii)), ii + 1)
            A['pnl_u'] = -A['risk_u']; df = concat([df, A])
        dfs.append(df)
    vid = f'N|{unit}|d{d}|{stp}|{ex}'
    r, keep = evaluate('N', concat(dfs), B=37.5)
    rows.append(dict(vid=vid, fam='N', sym=unit, **r)); T[vid] = keep
tag = 'stress' if stress else 'base'
pd.DataFrame(rows).to_csv(f'out/ledger_B22_{tag}.csv', index=False); pickle.dump(T, open(f'out/trades_B22_{tag}.pkl', 'wb'))
print(pd.DataFrame(rows)[['vid','nD','mRD','tD','nV','mRV','tV','yrsV']].round(3).to_string())
