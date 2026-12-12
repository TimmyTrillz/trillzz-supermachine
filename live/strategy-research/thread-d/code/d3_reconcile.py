"""TB-EXEC-003: reconcile Search A's 6.33% (best 1-yr near-miss, v3) with Search D's 11.5% (D1 bot, dsim).
Same engine (shared challenge_sim v3), same assumptions, same bootstrap seed, plus paired monthly-start replays."""
import sys, pickle, json, numpy as np, pandas as pd
sys.path.insert(0,'/mnt/project-files/strategy-research/thread-c/code'); import c2
from families import atr
sys.path.insert(0,'/mnt/project-files/strategy-research/shared'); import challenge_sim as CS
sys.path.insert(0,'.'); import d1, d2, dsim
from multiprocessing import Pool
B='/mnt/project-files/strategy-research/thread-d'; SRC='/mnt/project-files/strategy-research/data/mt5_newsymbols'
K={'K2_PEAD':3,'K3_BRK100':3,'CTL_MON':3,'K3_BRK200':3}
def add_mae(L):
    L=L.copy(); L['mae']=np.nan; L['side']=1.0
    for s in L[L.comp.isin(list(K))].sym.unique():
        d=c2.load(SRC,s); A=atr(d); idx={t:i for i,t in enumerate(d.index)}; lo=d.l.values; hi=d.h.values; o=d.o.values
        gap=(d.o-d.c.shift(1)).values
        for r in L[(L.sym==s)&L.comp.isin(list(K))].itertuples():
            i=idx.get(r.entry); j=idx.get(r.exit)
            if i is None or j is None or i<1: continue
            side=1 if r.comp!='K2_PEAD' else int(np.sign(gap[i-1])) or 1
            sd=K[r.comp]*A.values[i-1]; worst=(lo[i:j+1].min()-o[i]) if side>0 else (o[i]-hi[i:j+1].max())
            L.at[r.Index,'mae']=min(0.0,worst/sd,r.R); L.at[r.Index,'side']=side
    return L
def stream(comps,cost,mo=4):
    t=d1.combine(comps,cost,'2022-01-01','2025-01-01',mo); return t[['entry','exit','R','mae','sym']]
def v3(tr,n,keep,mo,mae=True,seed=0):
    t=tr if mae else tr.assign(mae=np.nan)
    s=CS.bootstrap(t[['entry','exit','R','mae']],37.5,365,n,seed,maxopen=mo,keepalive=keep,floating='auto' if mae else 'none')
    return {k:s[k] for k in ('n_sims','p1_pass','p2_cond_pass','combined_pass','combined_ci','breach','inactive','halted','unresolved','median_days_to_funded')}
def replay(tr,keep,mo,mae=True):
    t=(tr if mae else tr.assign(mae=np.nan))[['entry','exit','R','mae']]
    starts=pd.date_range('2022-01-01','2023-12-01',freq='MS')
    r=CS.replay(t,37.5,starts,365,maxopen=mo,keepalive=keep,floating='auto' if mae else 'none'); return r[['start','result']]
def job(a):
    name,tr,mo,eng,n,keep,mae=a
    if eng=='v3': out=v3(tr,n,keep,mo,mae)
    else:
        b=dsim.boot(tr.assign(sym=tr.sym if 'sym' in tr else 'x')[['entry','exit','R','sym']],d2.RULES['F37.5'],lambda r: mo,365,n,0,keep=keep,ka_cost_R=0.25/37.5)
        out=dict(n_sims=b['N'],p1_pass=b['p1_pass'],p2_cond_pass=b['p2_cond'],combined_pass=b['pass_'],breach=b['breach'],inactive=b['inactive'])
    rp=replay(tr,keep,mo,mae) if eng=='v3' else None
    return dict(cand=name,engine=eng,n_boot=n,keepalive=keep,mae=mae,maxopen=mo,trades=len(tr),**out,
                replay_pass=f"{int((rp.result=='PASS').sum())}/{len(rp)}" if rp is not None else '',
                replay_detail=json.dumps(dict(zip(rp.start.dt.strftime('%Y-%m'),rp.result))) if rp is not None else '')
if __name__=='__main__':
    d1.L=add_mae(d1.L); d1.L.to_csv(f'{B}/components/ALL_components_with_mae.csv',index=False)
    cand=pickle.load(open('/tmp/nearmiss_cand_v3.pkl','rb'))
    wm=cand['A US13 weekly momentum N120|max5'][0]; wm=wm[(wm.entry>='2022-01-01')&(wm.entry<'2025-01-01')].copy(); wm['mae']=np.minimum(wm.mae,np.minimum(wm.R,0))
    D1F=stream(['K1_GAPFOLLOW','E1_PREFOMC','K2_PEAD','K3_BRK100'],'base'); CTL=stream(['CTL_MON'],'base'); KEPT=stream(['K1_GAPFOLLOW','E1_PREFOMC'],'base')
    J=[('A weekly mom N120 max5',wm,5,'v3',300,True,True),('A weekly mom N120 max5',wm,5,'v3',1000,True,True),
       ('A weekly mom N120 max5',wm,5,'v3',1000,True,False),('A weekly mom N120 max5',wm,5,'dsim',1000,True,False),
       ('D1 full bot',D1F,4,'v3',1000,True,True),('D1 full bot',D1F,4,'v3',1000,True,False),('D1 full bot',D1F,4,'dsim',1000,True,False),
       ('D1 full bot',D1F,4,'v3',1000,False,True),
       ('CTL always-long US13',CTL,4,'v3',1000,True,True),('CTL always-long US13',CTL,4,'v3',1000,True,False),('CTL always-long US13',CTL,4,'dsim',1000,True,False),
       ('D1 kept K1+E1',KEPT,4,'v3',1000,True,True),('D1 kept K1+E1',KEPT,4,'v3',1000,True,False)]
    with Pool(4) as p: R=pd.DataFrame(p.map(job,J))
    R.to_csv(f'{B}/results/D3_RECONCILE_A_vs_D.csv',index=False); pd.set_option('display.width',300)
    print(R.drop(columns=['replay_detail']).round(3).to_string())
