import numpy as np, pandas as pd, pickle, subprocess, sys
from scipy import stats
from select_hr import DIMS, CIRC, neighbours
OUT = 'out/'; F = ['H1','H2','H3','H5','H7']
DIMS.update({'H1': {'p_W':[1,4],'p_z':[2,3,4],'p_hold':[2,6]},
             'H2': {'p_w':[15,60],'p_filt':['any','big'],'p_hold':['1h','eod']},
             'H3': {'p_k':[0.5,0.75,1.0],'p_stop':['atr','pc'],'p_exit':['eod','2R'],'p_filt':['none','trend']},
             'H5': {'p_x':[0.05,0.15],'p_stop':[0.25,0.5],'p_tgt':['mid','1R']},
             'H7': {'p_S':[14,16],'p_win':[18,19]}})
L = pd.concat([pd.read_csv(OUT+f'ledger_{f}_base.csv') for f in F], ignore_index=True)
L['dpass'] = (L.nD >= 40) & (L.mRD > 0) & (L.tD >= 2.0)
print('variants', len(L), 'D-passers', int(L.dpass.sum()))
print(L.groupby('fam').agg(n=('vid','size'), dpass=('dpass','sum'), medD=('mRD','median'), bestD_t=('tD','max'), medV=('mRV','median')).round(3))
print(L[L.dpass][['vid','nD','mRD','tD','nV','mRV','tV','yrsV']].round(3).to_string())
L.to_csv(OUT+'ledger_b2_base.csv', index=False)
dp = L[L.dpass]
if len(dp):
    for fam, g in dp.groupby('fam'):
        open(f'/tmp/only_{fam}.txt','w').write('\n'.join(g.vid))
        subprocess.run(['python3','run_b2.py',fam,'stress',f'/tmp/only_{fam}.txt'], check=True, capture_output=True)
    S = pd.concat([pd.read_csv(OUT+f'ledger_{f}_stress.csv') for f in dp.fam.unique()])[['vid','mRV']].rename(columns={'mRV':'mRV_stress'})
    dp = dp.merge(S, on='vid')
    dp['pV'] = 1 - stats.t.cdf(dp.tV, dp.nV - 1)
    m = len(dp); order = np.argsort(dp.pV.values); thr = np.zeros(m, bool)
    ranks = np.arange(1, m+1); ps = dp.pV.values[order]
    ok = ps <= 0.10*ranks/m; kmax = ranks[ok].max() if ok.any() else 0
    thr[order[:kmax]] = True; dp['bh'] = thr
    nb = neighbours(L); dp['nbr'] = dp.vid.map(nb)
    dp['vpass'] = (dp.mRV > 0) & (dp.mRV_stress > 0) & dp.bh & (dp.nV >= 30) & (dp.yrsV >= 4)
    dp['robust'] = dp.vpass & (dp.nbr >= 0.6)
    print(dp[['vid','nD','tD','nV','mRV','mRV_stress','tV','pV','bh','yrsV','nbr','vpass','robust']].round(4).to_string())
    dp.to_csv(OUT+'b2_dpassers.csv', index=False)
