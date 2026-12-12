import numpy as np, pandas as pd, json, itertools
from search_b3 import P, A, sim_sym, CUR
from search_pooled import portfolio, stats
FX7=list(CUR); IDX3=['US500','US30','DE40']
from runner import prep
from families import atr
for s in IDX3:
    if s not in P: P[s]=prep(s); A[s]=atr(P[s][0])
cal=pd.read_csv('/mnt/project-files/strategy-research/data/US_EVENT_CALENDAR_2010_2024.csv',parse_dates=['date'])
EV={e:set(cal[cal.event==e].date) for e in ('FOMC','NFP','CPI')}; EV['ALL']=EV['FOMC']|EV['NFP']|EV['CPI']
def usd_sign(s): return -CUR[s][1] if s in CUR else 1   # pair side that equals "USD long" (index: long)
def build(fam, ev, params):
    sigs={}
    for s in FX7+IDX3:
        d=P[s][0]; idx=d.index; is_ev=pd.Series(idx.isin(list(EV[ev])),index=idx)
        u=usd_sign(s); sig=pd.Series(0,index=idx)
        if fam=='E1':
            pre=is_ev.shift(-1,fill_value=False)       # signal on the bar before the event bar
            sig[pre]=params['dir']*u
        else:
            if fam=='E2':
                r=d.c.pct_change(); sd=r.rolling(60).std().shift(1)
                mv=r*(u)                                  # move in USD-long terms (index: own)
                big=mv.abs()>=params['t']*sd
                side=np.sign(mv)*(1 if params['mode']=='follow' else -1)
                m=is_ev&big
                sig[m]=(side[m]*u).astype(int)
            else:
                sig[is_ev]=params['dir']*u
        sigs[s]=sig
    return sigs
def run():
    rows=[]
    specs=[]
    for ev in EV:
        for dirn,T in itertools.product((1,-1),(1,3)): specs.append(('E1',ev,dict(dir=dirn),T))
        for t,mode,T in itertools.product((0,1,1.5),('follow','fade'),(1,3,5)): specs.append(('E2',ev,dict(t=t,mode=mode),T))
        for dirn,T in itertools.product((1,-1),(1,3,5)): specs.append(('E3',ev,dict(dir=dirn),T))
    for fam,ev,params,T in specs:
        sigs=build(fam,ev,params)
        for k in (2,3):
            for basket,mem,idx in (('FX7',FX7,False),('IDX3',IDX3,True)):
                r=dict(basket=basket,fam=fam,params=json.dumps({**params,'ev':ev,'k':k,'T':T},sort_keys=True))
                a,b,e=[pd.Timestamp(x).value for x in (('2017-01-01','2021-01-01','2025-01-01') if idx else ('2010-01-01','2018-01-01','2025-01-01'))]
                for st in (False,True):
                    acc=portfolio({s:sim_sym(s,sigs[s],k,0,T,st) for s in mem})
                    et=np.array([x[0] for x in acc]); R=np.array([x[2] for x in acc])
                    for pn,(x,y) in zip('DV',((a,b),(b,e))):
                        msk=(et>=x)&(et<y) if len(et) else np.zeros(0,bool)
                        n,mu,t=stats(R[msk]) if len(et) else (0,np.nan,np.nan); tag=f'{pn}_{"s" if st else "b"}'
                        r[tag+'_n']=n; r[tag+'_mR']=mu; r[tag+'_t']=t
                        if not st and pn=='V' and n:
                            ys=pd.Series(R[msk]).groupby(pd.to_datetime(et[msk]).year).sum(); r['V_pos_years']=int((ys>0).sum())
                rows.append(r)
    return pd.DataFrame(rows)
if __name__=='__main__':
    L=run(); L.to_csv('ledger_b5.csv',index=False); print(len(L)); print(L.groupby(['basket','fam'])[['D_b_n','D_b_mR','V_b_mR']].median().round(3))
