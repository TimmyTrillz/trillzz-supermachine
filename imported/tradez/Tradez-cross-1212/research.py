from pathlib import Path
import pandas as pd
import numpy as np
import hashlib
root=Path.home()/'Documents/Codex/2026-11-25/new-chat/outputs/trillzz-autonomy-kit/data/evtradelabs/canonical'
out=Path(__file__).parent
data={}
sources=[]
for sym in ['AUDUSD','EURUSD','GBPUSD','USDJPY']:
    frames=[]
    for year in range(2015,2026):
        path=root/f'{sym}_{year}_M15.csv'
        sources.append((path.name,hashlib.sha256(path.read_bytes()).hexdigest()))
        frames.append(pd.read_csv(path,index_col=0,parse_dates=True))
    d=pd.concat(frames).sort_index()
    assert d.index.is_unique
    data[sym]=d
pd.DataFrame(sources,columns=['file','sha256']).to_csv(out/'sources.csv',index=False)
def field(name):
    return pd.DataFrame({k:v[name] for k,v in data.items()})
bid,ask=field('bid_open'),field('ask_open')
mid=(bid+ask)/2
sign=np.array([1,1,1,-1])
dates=mid.index[(mid.index.hour==8)&(mid.index.minute==0)&(mid.index.day_of_week<5)]
def sample(frame,offset):
    return frame.reindex(dates+pd.Timedelta(minutes=offset)).set_axis(dates)
returns=np.log(sample(mid,-15)/sample(mid,-375))*sign
vol=returns.rolling(40).std().shift(1)
z=returns/vol
rank=z.rank(axis=1,method='first')
pair=(rank==4).astype(int)-(rank==1).astype(int)
trend=np.log(sample(mid,-15)/sample(mid,-15).shift(20))*sign
common=z.mean(axis=1)
disperse=z.max(axis=1)-z.min(axis=1)
rules={'relative_reversion':-pair.mul(disperse>2,axis=0),
       'relative_momentum':pair.mul(disperse>2,axis=0),
       'laggard_catchup':np.sign(common).to_numpy()[:,None]*((z.abs()<0.5)&(trend.mul(common,axis=0)>0)).mul(common.abs()>0.65,axis=0),
       'trend_pullback':np.sign(trend)*((trend*z<0)&(z.abs()>1)),
       'broad_shock_fade':-np.sign(z).mul((z.abs()>1.25).sum(axis=1)>=3,axis=0)}
rules['blend_A']=rules['relative_reversion']+rules['laggard_catchup']
rules['blend_B']=rules['relative_momentum']+rules['trend_pullback']
rules['blend_C']=rules['broad_shock_fade']+rules['trend_pullback']+rules['laggard_catchup']
bo,ao,bc,ac=[sample(x,m) for x,m in [(bid,0),(ask,0),(bid,600),(ask,600)]]
low=sample(field('bid_low').rolling(40).min(),585)
high=sample(field('ask_high').rolling(40).max(),585)
valid=(low.notna()&high.notna()&(ao>=bo)&(ac>=bc)&z.notna()&trend.notna()).all(axis=1)
scale=pd.DataFrame(1000.,index=dates,columns=mid.columns)
scale['USDJPY']/=bc.USDJPY
summary=[]
paths=[]
for name,weights in rules.items():
    side=np.sign(weights.fillna(0))*sign
    active=side.ne(0).any(axis=1)&valid
    for fee in (0.09,0.19,0.34):
        net=((bc-ao)*side.clip(lower=0)+(bo-ac)*(-side).clip(lower=0))*scale-fee*side.abs()
        adverse=((low-ao)*side.clip(lower=0)+(bo-high)*(-side).clip(lower=0))*scale-fee*side.abs()
        daily=pd.DataFrame({'net':net.sum(axis=1),'worst':adverse.sum(axis=1),'legs':side.abs().sum(axis=1)})[active]
        daily.assign(rule=name,cost=fee).to_csv(out/f'{name}_{fee}.csv')
        for y in range(2019,2026):
            train=daily[(daily.index.year>=y-4)&(daily.index.year<y)]
            test=daily[daily.index.year==y]
            summary.append([name,fee,y,train.net.sum(),test.net.sum(),len(test)])
        later=daily[daily.index.year>=2019]
        for year in range(2019,2026):
            cash=phase=days=0
            last=None
            result='unfinished'
            for t,row in later[later.index.year>=year].iterrows():
                if last is not None and (t-last).days>30:
                    result='inactive'
                    break
                last=t
                if row.worst<=-200 or cash+row.worst<=-400:
                    result='loss_limit'
                    break
                cash+=row.net
                days+=1
                if days>=2 and cash>=[400,200][phase]:
                    phase+=1
                    if phase==2:
                        result='passed'
                        break
                    days=cash=0
            paths.append([name,fee,year,phase,result])
        print(name,fee,len(later),round(later.net.sum(),2),round(later.worst.min(),2))
pd.DataFrame(summary,columns=['rule','cost','year','prior4','test','days']).to_csv(out/'folds.csv',index=False)
p=pd.DataFrame(paths,columns=['rule','cost','start','phases','result'])
p.to_csv(out/'paths.csv',index=False)
print(p.groupby(['cost','result']).size(),p.phases.max(),valid.sum(),len(valid))

