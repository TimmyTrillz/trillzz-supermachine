import numpy as np, pandas as pd, subprocess
from scipy import stats
from select_hr import DIMS, neighbours
DIMS.update({'H1': {'p_W':[1,4],'p_z':[2,3,4],'p_hold':[2,6]},
             'H3': {'p_k':[0.5,0.75,1.0],'p_stop':['atr','pc'],'p_exit':['eod','2R'],'p_filt':['none','trend']},
             'H5': {'p_x':[0.05,0.15],'p_stop':[0.25,0.5],'p_tgt':['mid','1R']}, 'H7': {'p_S':[14,16],'p_win':[18,19]},
             'I2': {'p_g':[0.1,0.25,0.5],'p_exit':['60m','fill','close']}, 'I3': {'p_R':[15,30,60],'p_stop':['far','mid'],'p_tgt':['1R','2R','close']},
             'I4': {'p_sig':[30,60],'p_win':[30,60]}, 'I5': {'p_et':['19:00','19:45'],'p_xt':['07:00','open'],'p_filt':['none','trend']}})
L = pd.concat([pd.read_csv(f'out/ledger_B6_{b}_base.csv') for b in ('XFX10','IDX4','US13')], ignore_index=True)
L['dpass'] = (L.nD >= 40) & (L.mRD > 0) & (L.tD >= 2.0)
pd.set_option('display.width', 250)
print('variants', len(L), 'D-passers', int(L.dpass.sum()))
print(L.groupby(['sym','fam']).agg(n=('vid','size'), dp=('dpass','sum'), medD=('mRD','median'), bestDt=('tD','max'), medV=('mRV','median'), nD=('nD','median'), nV=('nV','median')).round(3))
dp = L[L.dpass].copy()
print(dp[['vid','nD','mRD','tD','nV','mRV','tV','yrsV']].round(3).to_string())
L.to_csv('out/ledger_b6_base.csv', index=False)
if len(dp):
    S = []
    for b, g in dp.groupby('sym'):
        open(f'/tmp/only6_{b}.txt','w').write('\n'.join(g.vid))
        subprocess.run(['python3','run_b6.py',b,'stress',f'/tmp/only6_{b}.txt'], check=True, capture_output=True)
        S.append(pd.read_csv(f'out/ledger_B6_{b}_stress.csv')[['vid','mRV']].rename(columns={'mRV':'mRV_stress'}))
    dp = dp.merge(pd.concat(S), on='vid')
    dp['pV'] = 1 - stats.t.cdf(dp.tV, dp.nV - 1)
    m = len(dp); order = np.argsort(dp.pV.values); ranks = np.arange(1, m+1); ps = dp.pV.values[order]
    ok = ps <= 0.10*ranks/m; kmax = ranks[ok].max() if ok.any() else 0
    bh = np.zeros(m, bool); bh[order[:kmax]] = True; dp['bh'] = bh
    nb = neighbours(L); dp['nbr'] = dp.vid.map(nb)
    dp['vpass'] = (dp.mRV > 0) & (dp.mRV_stress > 0) & dp.bh & (dp.nV >= 30) & (dp.yrsV >= 2)
    dp['robust'] = dp.vpass & (dp.nbr >= 0.6)
    print(dp[['vid','nD','tD','nV','mRV','mRV_stress','tV','pV','bh','yrsV','nbr','vpass','robust']].round(4).to_string())
    dp.to_csv('out/b6_dpassers.csv', index=False)
