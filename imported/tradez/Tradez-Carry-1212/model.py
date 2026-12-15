import pandas as pd,numpy as np
q=pd.read_csv('marks.csv',parse_dates=['date'])
assert (q.bid>0).all() and (q.ask>=q.bid).all() and q.lag_ms.between(0,59999).all()
s=['US500','XAUUSD','EURUSD']
b=q.pivot(index='date',columns='symbol',values='bid')[s].dropna()
a=q.pivot(index='date',columns='symbol',values='ask').loc[b.index,s]
p=(a+b)/2
vol=p.pct_change().rolling(20).std().shift().values
ret=p.pct_change(63).shift().values
P=p.values;D=p.index
steps=np.array([.1,1,1000])
slip=np.array([.15,.10,.00002])
rows=[];summary=[]
for name in ['trend','leaders','long','mix']:
 for c in [1,2]:
    pos=np.zeros(3);cash=np.zeros(3);last=P[0];prev=D[0]
    daily=[]
    for i,d in enumerate(D):
        target=pos.copy()
        if i>=64 and d.weekday()==0:
            risk=ret[i]/vol[i]
            lead=np.zeros(3);lead[risk.argmax()]=1;lead[risk.argmin()]=-1
            trend=np.sign(ret[i])
            w=dict(trend=trend,leaders=lead,long=np.ones(3),mix=(trend+lead)/2)[name]
            units=w*np.minimum(2000,10/vol[i])/last
            target=np.trunc(units/steps)*steps
            assert abs(target*last).sum()<=6000.001
        if i==len(D)-1:target=np.zeros(3)
        change=target-pos
        gross=pos*(P[i]-last)
        nights=np.zeros(3)
        for day in pd.date_range(prev,d,inclusive='left') if i else []:
            if day.weekday()<5:nights+=1+2*(np.array([4,2,2])==day.weekday())
        exposure=abs(pos*last)*nights/365
        swap=exposure*.04*c
        fee=abs(change)*np.array([0,P[i,1]*.000016,.00003])
        spread=abs(change)*(a.iloc[i].values-b.iloc[i].values)*.5*c
        slippage=abs(change)*slip*c
        cost=swap+fee+spread+slippage
        net=gross-cost
        cash-=change*P[i]+cost
        daily.append(net.sum())
        assert np.isclose(sum(daily),(cash+target*P[i]).sum(),atol=1e-7)
        for j,sym in enumerate(s):
            rows.append([name,c,d,sym,target[j],change[j],gross[j],spread[j],slippage[j],fee[j],swap[j],exposure[j],net[j]])
        pos=target;last=P[i];prev=d
    assert np.allclose(pos,0)
    x=pd.Series(daily,index=D)
    summary.append([name,c,x['2019'].sum(),x['2020'].sum(),x.sum(),(x.cumsum().cummax()-x.cumsum()).max(),x.sum()-x.groupby(D.to_period('M')).sum().max(),x.min()])
z=pd.DataFrame(rows,columns='rule cost date symbol units change gross spread slip fees swap exposure net'.split())
z.to_csv('ledger.csv',index=False)
r=pd.DataFrame(summary,columns='rule cost y19 y20 total dd exbest worstday'.split())
g=z.groupby(['rule','cost'])
r=r.join(g[['gross','spread','slip','fees','swap','exposure']].sum(),on=['rule','cost'])
r['carry_break_even_pct']=100*(r.total+r.swap)/r.exposure
r['orders']=r.set_index(['rule','cost']).index.map(g.change.apply(lambda x:(x!=0).sum()).to_dict())
r.to_csv('results.csv',index=False)
print(r.round(2).to_string(index=False))
print(z[z.cost==2].groupby(['rule','symbol']).net.sum().round(2))
