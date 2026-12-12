import numpy as np, pandas as pd, itertools, pickle, sys
from data import *
from families import prep
import run_search
from run_search import evaluate
stress = len(sys.argv) > 1 and sys.argv[1] == 'stress'
m, cm, d, atr = prep('XAUUSD', stress)
t = m.index
fri = d[d.index.weekday == 4].c            # Friday closes (label = Friday)
atr_d = d.atr; ar = atr_d/atr_d.rolling(100, min_periods=50).mean()
mondays = pd.date_range('2010-01-04', '2024-12-30', freq='W-MON')
ei_all = t.searchsorted(mondays + pd.Timedelta(hours=7))
rows, trades = [], {}
run_search.DSTART['T'] = '2010-01-01'
for N, k, mode, vf in itertools.product((4, 13, 26, 52), (3, 5), ('ls', 'lo'), ('none', 'lowvol')):
    E, S, SD, X = [], [], [], []
    for mon, ei in zip(mondays, ei_all):
        if ei >= len(t) or t[ei] - (mon + pd.Timedelta(hours=7)) > pd.Timedelta(hours=2): continue
        past = fri[fri.index < mon]
        if len(past) < N + 1: continue
        r = past.iloc[-1]/past.iloc[-1-N] - 1
        side = 1 if r > 0 else -1
        if mode == 'lo' and side < 0: continue
        prev = d[d.index < mon]
        a = prev.atr.iloc[-1]; arv = ar[ar.index < mon].iloc[-1]
        if not np.isfinite(a): continue
        if vf == 'lowvol' and not (np.isfinite(arv) and arv < 1.2): continue
        xi = t.searchsorted(mon + pd.Timedelta(days=7, hours=7))
        if xi >= len(t): continue
        E.append(ei); S.append(side); SD.append(k*a); X.append(xi)
    from sim import simulate
    df = simulate('XAUUSD', m, cm, np.array(E), np.array(S), np.array(SD), np.zeros(len(E)), np.array(X))
    vid = f'T|XAU|N{N}|k{k}|{mode}|{vf}'
    r_, keep = evaluate('T', df)
    rows.append(dict(vid=vid, fam='T', sym='XAUUSD', p_N=N, p_k=k, p_mode=mode, p_vf=vf, **r_)); trades[vid] = keep
tag = 'stress' if stress else 'base'
L = pd.DataFrame(rows); L.to_csv(f'out/ledger_T_{tag}.csv', index=False); pickle.dump(trades, open(f'out/trades_T_{tag}.pkl', 'wb'))
pd.set_option('display.width', 250)
print(L[['vid','nD','inf50_D','inf25_D','mRD','tD','nV','mRV','tV','yrsV']].round(3).to_string())
