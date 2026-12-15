from pathlib import Path
import pandas as pd
import numpy as np
import zipfile,hashlib
out=Path(__file__).parent
root=Path.home()/'OneDrive/Documents/ChatGPT/bot/multiasset400/opening-range/histdata'
symbols=['NSXUSD','SPXUSD','XAUUSD']
months=sorted(set.intersection(*[{f.stem[-6:] for f in root.glob(s+'_*.zip')} for s in symbols]))
print(months,flush=True)
v=pd.read_csv(out/'VIX.csv',parse_dates=['DATE'],index_col='DATE').CLOSE.sort_index()
regime=(v/v.rolling(20).median()).shift(1)
def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()
sources={'VIX.csv':digest(out/'VIX.csv')}
rows=[]
for month in months:
    for sym in symbols:
        path=root/f'{sym}_{month}.zip'
        sources[path.name]=digest(path)
        with zipfile.ZipFile(path) as z:
            with z.open(next(n for n in z.namelist() if n.endswith('.csv'))) as f:
                tape=pd.read_csv(f,header=None,names=['stamp','bid','ask','vol'],usecols=[0,1,2])
        stamp=tape.stamp.str.slice(9,15).astype(int)
        keep=(stamp>=100000)&(stamp<=150100)
        tape=tape.loc[keep].copy()
        tape['clock']=stamp[keep]
        for day,g in tape.groupby(tape.stamp.str[:8]):
            date=pd.Timestamp(day)
            if date not in regime.index or not g.stamp.is_monotonic_increasing:continue
            if (g.ask<g.bid).any() or (g.bid<=0).any():continue
            marks=[g[(g.clock>=t)&(g.clock<t+60)] for t in [100000,115900,120000,150000]]
            if any(x.empty for x in marks):continue
            a,b,c,d=[x.iloc[0] for x in marks]
            held=g[(g.clock>=120000)&(g.clock<150000)]
            if held.stamp.str[:13].nunique()!=180:continue
            rows.append([date,sym,(b.bid+b.ask)/(a.bid+a.ask)-1,c.bid,c.ask,d.bid,d.ask,held.bid.min(),held.ask.max(),regime[date]])
    print(month,len(rows),flush=True)
pd.Series(sources).to_csv(out/'hashes.csv')
q=pd.DataFrame(rows,columns=['date','symbol','move','bid','ask','exitbid','exitask','low','high','vixratio'])
q.to_csv(out/'observations.csv',index=False)
book=[]
for date,g in q.groupby('date'):
    if len(g)!=3:continue
    n,s,x=[g.set_index('symbol').loc[k] for k in symbols]
    direction=np.sign(n.move)
    aligned=n.move*s.move>0
    elevated=n.vixratio>=1.1
    momentum=direction if aligned and abs(n.move)>.002 and not elevated else 0
    haven=1 if elevated and s.move<0 and x.move>0 else 0
    spread=np.sign(n.move-s.move) if abs(n.move-s.move)>.002 else 0
    for rule,weights in {'momentum':[momentum,0,0],'gold':[0,0,haven],'relative':[spread,-spread,0],'balanced':[momentum,0,haven],'diversified':[momentum,-spread,haven]}.items():
        if not any(weights):continue
        for stress in [1,2]:
            net=worst=0
            for side,leg,units,slip in zip(weights,[n,s,x],[0.2,0.4,1],[0.5,0.15,0.1]):
                if not side:continue
                fee=units*(stress*2*slip+(leg.ask*.000016 if leg is x else 0))
                net+=units*(leg.exitbid-leg.ask if side>0 else leg.bid-leg.exitask)-fee
                worst+=units*(leg.low-leg.ask if side>0 else leg.bid-leg.high)-fee
            book.append([date,rule,stress,net,min(net,worst)])
b=pd.DataFrame(book,columns=['date','rule','stress','net','worst'])
b.to_csv(out/'ledger.csv',index=False)
results=[]
for (rule,cost,year),g in b.groupby(['rule','stress',b.date.dt.year]):
    cash=days=phase=0
    last=None
    status='unfinished'
    for row in g.itertuples():
        if last is not None and (row.date-last).days>30:
            status='inactivity_or_data_gap'
            break
        if row.worst<=-200 or cash+row.worst<=-400:
            status='loss_limit'
            break
        cash+=row.net
        last=row.date
        days+=1
        if cash>=[400,200][phase] and days>=2:
            phase+=1
            cash=days=0
            if phase==2:
                status='passed'
                break
    results.append([rule,cost,year,len(g),g.net.sum(),g.worst.min(),phase,status])
r=pd.DataFrame(results,columns=['rule','cost','year','days','full_window_net','worst_mark','phases','status'])
r.to_csv(out/'results.csv',index=False)
print(r.round(2).to_string(index=False))

