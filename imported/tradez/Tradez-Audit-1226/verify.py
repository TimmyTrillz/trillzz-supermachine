import pandas as pd,numpy as np
v=pd.read_csv('VIX.csv',parse_dates=['DATE'],index_col='DATE').CLOSE.sort_index()
r=(v/v.rolling(20).median()).shift()
q=pd.read_csv('marks.csv',parse_dates=['date'])
old=q[q.symbol=='US500'].reset_index(drop=True)
new=pd.read_csv('usmarks.csv',parse_dates=['date'])
assert pd.read_csv('us.csv').sha256.tolist()==pd.read_csv('sources.csv').query('symbol=="US500"').sha256.tolist()
pd.testing.assert_frame_equal(old[~old.summer],new[~new.summer])
cols='date first signal entry move bid ask openmove'.split()
pd.testing.assert_frame_equal(old[cols],new[cols])
q=pd.concat([q[q.symbol=='USTEC'],new])
q.to_csv('v2_corrected.csv',index=False)
print('winter and entries verified')
print(q.groupby(['symbol','summer'])[['before','after']].median())
book=[];audit=[]
for d in r.loc['2023':'2024'].index:
 g=q[q.date==d].set_index('symbol')
 good=len(g)==2 and g[['first','signal','entry']].max().max()<60000
 audit.append([d,good,r[d]])
 if not good:continue
 n,p=g.loc['USTEC'],g.loc['US500']
 dip=int(r[d]<1 and p.move<-.002 and n.move<0)
 # independent trend after opening confirmation during elevated volatility
 trend=np.sign(p.openmove) if r[d]>=1.1 and max(n.opening,p.opening)<60000 and abs(p.openmove)>.004 and n.openmove*p.openmove>0 else 0
 # calendar month-end long, no directional filter
 calendar=int(d.is_month_end or (d+pd.offsets.BDay()).month!=d.month)
 for name,w in dict(dip=dip,trend=trend,calendar=calendar,portfolio=np.sign(dip+trend+calendar)).items():
    if not w:continue
    for cost in [1,2]:
        valid=p.exit<60000 and p.gap<=120000
        fee=.3*cost+(cost-1)*(p.ask-p.bid+p.A-p.B)/2
        pnl=.4*((p.B-p.ask if w>0 else p.bid-p.A)-fee)
        low=.4*((p.low-p.ask if w>0 else p.bid-p.high)-fee)
        book.append([d,name,cost,w,pnl if valid else np.nan,low if valid else np.nan])
a=pd.DataFrame(audit,columns=['date','ok','vix'])
a.to_csv('v2_coverage.csv',index=False)
print(a.groupby(a.date.dt.year).ok.agg(['sum','size']),a[a.date.dt.month==3].groupby(a.date.dt.year).ok.sum())
b=pd.DataFrame(book,columns=['date','rule','cost','side','net','low'])
b.to_csv('v2_ledger.csv',index=False)
res=[]
for key,g in b.groupby(['rule','cost',b.date.dt.year]):
 cash=days=phase=0;last=None;status='unfinished'
 for z in g.itertuples():
    if last and (z.date-last).days>30:status='gap';break
    if pd.isna(z.net):status='unresolved';break
    if z.low<=-200 or cash+z.low<=-400:status='loss';break
    cash+=z.net;days+=1;last=z.date
    if cash>=[400,200][phase] and days>=2:
        phase+=1;cash=days=0
        if phase==2:status='pass';break
 res.append([*key,len(g),g.net.isna().sum(),g.net.sum(),g.low.min(),(g.net.cumsum().shift(fill_value=0).cummax()-g.net.cumsum()).clip(lower=0).max(),phase,status])
f=pd.DataFrame(res,columns='rule cost year signals missing resolved_net low closeDD phases status'.split())
f.to_csv('v2_results.csv',index=False)
print(f.round(2).to_string(index=False))

