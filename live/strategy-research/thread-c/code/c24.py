"""C24 Tokyo pre-fix leg with tick-measured costs. PREREG_C24_TOKYO_PREFIX_TICKCOST_20261212.md (sha 06cdd430...).
Run only after shared/costs/FX_TICK_COSTS_BY_HOUR.csv exists with >= 5 trading days of hour-0 data."""
import numpy as np, pandas as pd, os, sys, math
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from c9 import load, mct
B=os.path.dirname(os.path.abspath(__file__))+'/..'; TICK=B+'/../shared/costs/FX_TICK_COSTS_BY_HOUR.csv'
JPY4=['USDJPY','EURJPY','GBPJPY','AUDJPY']; ENTRIES={'2345':(23,45,-1),'0000':(0,0,0),'0015':(0,15,0)}
def gotobi_days(days):
    days=pd.DatetimeIndex(days); s=set(days); out=set()
    for (y,m),g in pd.Series(days,index=days).groupby([days.year,days.month]):
        targets=[pd.Timestamp(y,m,d) for d in (5,10,15,20,25) if d<=g.index[-1].days_in_month]+[pd.Timestamp(y,m,1)+pd.offsets.MonthEnd(0)]
        for t in targets:
            while t.weekday()>=5: t-=pd.Timedelta(days=1)
            out.add(t)
    return out
def tick_costs():
    if not os.path.exists(TICK): sys.exit('WAIT: tick table not built yet')
    t=pd.read_csv(TICK); t['utc_hour']=t.utc_hour.astype(str)
    if (t[(t.utc_hour=='0')].n_seconds.max() or 0)<5*3600: sys.exit('WAIT: < 5 days of hour-0 ticks')
    return {(r.symbol,r.utc_hour):r for r in t.itertuples()}
if __name__=='__main__':
    TC=tick_costs(); rows=[]; os.makedirs(f'{B}/results/c24',exist_ok=True)
    data={p:load(p) for p in JPY4}; uj=data['USDJPY'][0].close
    for unit,pairs in (('USDJPY',['USDJPY']),('JPY4',JPY4)):
        for en,(h,m,dshift) in ENTRIES.items():
            for dayset in ('gotobi','other'):
                res={}
                for stress in (False,True):
                    out=[]
                    for p in pairs:
                        df,atr=data[p]; ts=df.index; days=pd.DatetimeIndex(sorted(set(ts.normalize()))); days=days[(days.weekday<5)&(days>='2015-01-01')]
                        G=gotobi_days(days); o=df.open
                        for d in days:
                            if (d in G)!=(dayset=='gotobi'): continue
                            te=d+pd.Timedelta(days=dshift,hours=h,minutes=m); tx=d+pd.Timedelta(minutes=45)
                            if te not in o.index or tx not in o.index: continue
                            a=atr.asof(d)
                            if not a>0: continue
                            pip=0.01; ke=(p,str(te.hour)); kx=(p,str(tx.hour))
                            if ke not in TC or kx not in TC: continue
                            q='spread_p90_pips' if stress else 'spread_p50_pips'
                            se=getattr(TC[ke],q); sx=getattr(TC[kx],q); sl=TC[ke].slip_side_pips if pd.notna(TC[ke].slip_side_pips) else (0.5 if stress else 0.3)
                            usdjpy=uj.asof(te); comm_pips=14.0/(100000*pip/usdjpy)/100 if False else 0.14/(1000*pip/usdjpy)  # $0.14 per 0.01 lot RT in pips
                            mid_move=(o[tx]-o[te])/pip+(sx-se)/2
                            cost=se+comm_pips+2*sl; stop=0.5*a/pip
                            out.append(dict(pair=p,entry=te,exit=tx,G=mid_move/stop,R=(mid_move-cost)/stop,gross_pips=mid_move,cost_pips=cost))
                    res[stress]=pd.DataFrame(out)
                b=res[False]; s=res[True]; v=f'{unit}_{en}_{dayset}'; b.to_csv(f'{B}/results/c24/C24_ledger_{v}.csv',index=False)
                D=b[b.entry<'2018-01-01']; V=b[b.entry>='2018-01-01']; Vs=s[s.entry>='2018-01-01']
                yrs=V.groupby(V.entry.dt.year).R.sum()
                r=dict(v=v,Dn=len(D),DmeanR=round(D.R.mean(),4),Vn=len(V),VmeanR=round(V.R.mean(),4),Vgross_pips=round(V.gross_pips.mean(),2),Vcost_pips=round(V.cost_pips.mean(),2),
                       Vt=round(mct(V),2),VsmeanR=round(Vs.R.mean(),4),Vyears_pos=int((yrs>0).sum()))
                r['p_raw']=0.5*math.erfc(r['Vt']/math.sqrt(2)); rows.append(r); print(r,flush=True)
    R=pd.DataFrame(rows); ps=R.p_raw.values; order=np.argsort(ps); mm=len(ps); adj=np.ones(mm); run_=0
    for rank,i in enumerate(order): run_=max(run_,min(1,(mm-rank)*ps[i])); adj[i]=run_
    R['p_holm']=adj; R.to_csv(f'{B}/results/C24_results.csv',index=False); print(R.to_string())
    # Gate 2: gotobi minus non-gotobi difference in V (Welch t on per-trade net R)
    for unit in ('USDJPY','JPY4'):
        for en in ENTRIES:
            g=pd.read_csv(f'{B}/results/c24/C24_ledger_{unit}_{en}_gotobi.csv',parse_dates=['entry']); o=pd.read_csv(f'{B}/results/c24/C24_ledger_{unit}_{en}_other.csv',parse_dates=['entry'])
            g=g[g.entry>='2018-01-01'].R; o=o[o.entry>='2018-01-01'].R
            t=(g.mean()-o.mean())/math.sqrt(g.var()/len(g)+o.var()/len(o))
            print(f'GATE2 {unit} {en}: gotobi-other diff {g.mean()-o.mean():+.4f} R, t {t:.2f}')
