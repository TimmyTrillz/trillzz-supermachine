"""C28B (PREREG 4f35d843) frozen C28 USD6_k2.5_H3_follow on 1999-2009 FRED H.10 noon rates. Usage: python c28b.py <usdfund_dir> <h10_dir>"""
import sys, numpy as np, pandas as pd
TAB={'EURUSD':1.0,'AUDUSD':1.2,'GBPUSD':1.4,'NZDUSD':1.6,'USDCAD':1.6,'USDCHF':1.6}
MAP={'EURUSD':'DEXUSEU','GBPUSD':'DEXUSUK','AUDUSD':'DEXUSAL','NZDUSD':'DEXUSNZ','USDCAD':'DEXCAUS','USDCHF':'DEXSZUS'}
def fred(f):
    d=pd.read_csv(f); d.columns=['date','v']; return pd.Series(pd.to_numeric(d.v,errors='coerce').values,index=pd.to_datetime(d.date))
U,H=sys.argv[1],sys.argv[2]
S=(fred(f'{U}/fred_DCPF3M.csv')-fred(f'{U}/fred_DTB3.csv')).dropna(); dS=S-S.shift(5); z=(dS/dS.rolling(250,min_periods=120).std().shift(1)).dropna()
sig=[(t+pd.offsets.BDay(2),int(np.sign(v))) for t,v in z.items() if abs(v)>=2.5 and '1999-01-01'<=str(t.date())<='2009-12-31']
print('signal days',len(sig))
rows=[]
for p,sid in MAP.items():
    px=fred(f'{H}/fred_{sid}.csv').dropna(); px=px[(px.index>='1998-06-01')&(px.index<='2010-01-31')]
    atr=px.diff().abs().rolling(20).mean().shift(1)*1.25; busy=pd.Timestamp('1900')
    for te,usd in sig:
        ie=px.index.searchsorted(te)
        if ie>=len(px) or px.index[ie]<=busy or px.index[ie]>pd.Timestamp('2009-12-31'): continue
        ix=ie+3
        if ix>=len(px): continue
        a=atr.iloc[ie]
        if not a>0: continue
        e,x=px.iloc[ie],px.iloc[ix]; side=usd if p.startswith('USD') else -usd
        pip=1e-4; nights=int(np.busday_count(px.index[ie].date(),px.index[ix].date()))
        for st in (0,1):
            m1,m2=(1.5,0.5) if st else (1.0,0.3)
            cost=(TAB[p]*m1+2*m2+1.4+0.5*nights*(1.5 if st else 1))*pip
            rows.append(dict(pair=p,entry=px.index[ie],day=te,stress=st,G=side*(x-e)/(1.5*a),R=(side*(x-e)-cost)/(1.5*a)))
        busy=px.index[ix]
L=pd.DataFrame(rows); L.to_csv(sys.argv[3] if len(sys.argv)>3 else 'C28B_ledger.csv',index=False)
for name,sub in (('USD6',L),('EURUSD',L[L.pair=='EURUSD'])):
    b=sub[sub.stress==0]; s=sub[sub.stress==1]; d=b.groupby('day').R.sum(); t=d.mean()/d.std()*np.sqrt(len(d))
    top=d.sort_values(ascending=False); yrs=b.groupby(b.entry.dt.year).R.sum().reindex(range(1999,2010),fill_value=0)
    ok=(b.R.mean()>0)&(s.R.mean()>0)&(t>=2)&(top.iloc[5:].sum()>0)&((yrs>0).sum()>=6)
    print(name,'legs',len(b),'days',len(d),'meanR',round(b.R.mean(),4),'gross',round(b.G.mean(),4),'stress',round(s.R.mean(),4),'day-t',round(t,2),
          'sum',round(b.R.sum(),2),'minus top5',round(top.iloc[5:].sum(),2),'yrs+',int((yrs>0).sum()),yrs.round(1).to_dict(),'PASS' if ok else 'FAIL')
