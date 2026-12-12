"""Batch 19 (PREREG_BATCH19_USDJPY_ORB_RETEST, sha cc1ec8cc): frozen F8 USDJPY S0 N2 long on unused 2010-14, base/stress, drift control."""
import sys, numpy as np, pandas as pd
sys.path.insert(0,'/mnt/project-files/strategy-research/higher-risk/code'); sys.path.insert(0,'/mnt/project-files/strategy-research/shared/costs')
import data, sim, fx_costs as F
from scipy import stats
OUT=[]; TR={}
def patch(tier):
    for s in list(data.TABLE_PIPS):
        if s in F.SPREAD[tier]: data.TABLE_PIPS[s]=F.SPREAD[tier][s]
    def slip(self, stop): return (F.SLIP_SIDE[tier]+(F.STOP_EXTRA[tier] if stop else 0.0))*data.pip(self.sym)
    def fixed(self, price, spr): return np.full_like(price, F.COMM_USD_RT[tier]/100.0)
    sim.CostModel.slip=slip; sim.CostModel.fixed_usd=fixed
def R_of(df,B=50.0):
    if len(df)==0: return pd.Series(dtype=float)
    u=np.floor(B/df.risk_u.values+1e-9); r=pd.Series(u*df.pnl_u.values/B,index=pd.DatetimeIndex(df.entry_t)); return r[u>0]
for tier in ('base','stress'):
    patch(tier)
    import importlib, families; importlib.reload(families)
    families.T0=pd.Timestamp('2010-01-01'); families.T_END=pd.Timestamp('2015-01-01')
    m,cm,d,atr=families.prep('USDJPY',False)
    for vid,fam,sym,p,df in families.f8('USDJPY',False):
        if not (p['S']==0 and p['N']==2 and p['stop']=='far' and p['side']==1 and p['M'] in (3,6) and p['tgt'] in (0.0,1.0,2.0)): continue
        TR[(tier,'rule',p['M'],p['tgt'])]=R_of(df)
    # drift control: long at 02:00 UTC every valid day, stop range low, same target/time exit
    t=m.index; o,h,l=m.o.values,m.h.values,m.l.values; sp=cm.path_spread(m); slip=cm.slip(False)
    days=pd.date_range('2010-01-01','2014-12-31',freq='D'); days=days[days.weekday<5]
    i0=t.searchsorted(days); i1=t.searchsorted(days+pd.Timedelta(hours=2)); ix=t.searchsorted(days+pd.Timedelta(hours=10))
    good=(i1-i0==8)&(ix<len(m))&(t[np.minimum(i0,len(m)-1)]==days)&((t[np.minimum(ix,len(m)-1)]-days)<=pd.Timedelta(hours=10))
    ei=[];sd=[];xi=[]
    for a,b,x in zip(i0[good],i1[good],ix[good]):
        rl=l[a:b].min(); e=o[b]+sp[b]+slip
        if e-rl>0: ei.append(b); sd.append(e-rl); xi.append(x)
    ei=np.array(ei); sd=np.array(sd); xi=np.array(xi)
    for T in (0.0,1.0,2.0):
        TR[(tier,'control',None,T)]=R_of(sim.simulate('USDJPY',m,cm,ei,np.ones(len(ei)),sd,T*sd,xi))
def st(r): return len(r),r.mean(),(r.mean()/r.std(ddof=1)*np.sqrt(len(r)) if len(r)>2 else np.nan),int((r.groupby(r.index.year).sum()>0).sum())
rows=[]
for M in (3,6):
    for T in (0.0,1.0,2.0):
        row=dict(M=M,T=T,primary=(M==3 and T==0.0))
        for tier in ('base','stress'):
            r=TR[(tier,'rule',M,T)]; c=TR[(tier,'control',None,T)]
            n,mu,tt,yp=st(r); cn,cmu,ct,_=st(c); w=stats.ttest_ind(r,c,equal_var=False)
            row.update({f'{tier}_n':n,f'{tier}_mR':mu,f'{tier}_t':tt,f'{tier}_pos_years':yp,f'{tier}_ctrl_n':cn,f'{tier}_ctrl_mR':cmu,f'{tier}_ctrl_t':ct,f'{tier}_diff_t':w.statistic,f'{tier}_p':2*(1-stats.norm.cdf(abs(tt)))})
        row['GO']=bool(row['base_mR']>0 and row['base_t']>=2 and row['stress_mR']>0 and row['base_diff_t']>=2 and row['base_pos_years']>=3)
        rows.append(row)
L=pd.DataFrame(rows)
p=L.base_p.values; o=np.argsort(p); holm=np.zeros(len(p),bool)
for k,i in enumerate(o):
    if p[i]<=0.05/(len(p)-k): holm[i]=True
    else: break
L['holm_base']=holm
L.to_csv('/mnt/project-files/strategy-research/search/LEDGER_BATCH19_USDJPY_ORB.csv',index=False)
pd.set_option('display.width',250); print(L.round(3).to_string())
r=TR[('base','rule',3,0.0)]; print('primary by year',r.groupby(r.index.year).agg(['size','mean']).round(3).to_dict())
