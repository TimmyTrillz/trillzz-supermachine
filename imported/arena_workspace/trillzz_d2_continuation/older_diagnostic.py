"""Pre-2023 FRED-noon association diagnostic. Not an executable trade backtest."""
from pathlib import Path
import pandas as pd,numpy as np,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent/'prior_d2'))
from run_d2 import lagged
P=Path(__file__).resolve().parent

def load(s):
 d=pd.read_csv(P/'older_data'/f'{s}_2017_2022.csv',parse_dates=['observation_date']);d[s]=pd.to_numeric(d[s],errors='coerce');d=d.dropna().set_index('observation_date')[[s]]
 if d.index.max()>pd.Timestamp('2022-12-31'):raise ValueError('post-2022 prohibited')
 return d

def main():
 fx=load('DEXUSAL');y2=load('DGS2');y10=load('DGS10');sp=load('SP500'); pair=y2.join(y10,how='inner'); rows=[];skip={'weekend_or_holiday':0,'missing_macro':0}
 for i,(day,row) in enumerate(fx.iterrows()):
  if day.year<2018 or day.year>2022 or i+1>=len(fx):continue
  tomorrow=fx.index[i+1]
  if (tomorrow-day).days!=1:skip['weekend_or_holiday']+=1;continue
  for kind,source in [('D2-02',pair),('D2-03',sp)]:
   w=lagged(source,day)
   if not w:skip['missing_macro']+=1;continue
   cur,old,obs,oldobs=w
   if kind=='D2-02':value=(cur.DGS10-cur.DGS2)-(old.DGS10-old.DGS2); signal=value>=.05
   else:value=cur.SP500/old.SP500-1;signal=value<=-.01
   if signal:
    nxt=fx.iloc[i+1].DEXUSAL; gross=1000*(float(row.DEXUSAL)-float(nxt));rows.append({'strategy':kind,'entry_noon_date':str(day.date()),'exit_noon_date':str(tomorrow.date()),'source_observation_date':str(obs.date()),'prior_observation_date':str(oldobs.date()),'feature':float(value),'indicative_entry':float(row.DEXUSAL),'indicative_exit':float(nxt),'gross_usd':gross,'fixed_cost_proxy_net_usd':gross-.24})
 df=pd.DataFrame(rows);df.to_csv(P/'older_signal_associations.csv',index=False);reports={}
 for k in ['D2-02','D2-03']:
  q=df[df.strategy==k]; g=q.groupby('source_observation_date')['fixed_cost_proxy_net_usd'].agg(['sum','count']);n=len(q);rng=np.random.default_rng(80061)
  if len(g):
   ids=rng.integers(0,len(g),(10000,len(g)));s=g['sum'].to_numpy()[ids].sum(axis=1);cnt=g['count'].to_numpy()[ids].sum(axis=1);ci=np.quantile(s/cnt,[.025,.975]).tolist()
  else:ci=None
  daily=pd.DataFrame(index=pd.bdate_range('2018-01-01','2022-12-30'),data={'sum':0.,'n':0.})
  if n:
   z=q.groupby(pd.to_datetime(q.entry_noon_date)).fixed_cost_proxy_net_usd.agg(['sum','count']);daily.loc[z.index,'sum']=z['sum'];daily.loc[z.index,'n']=z['count']
  L=5; N=len(daily); rng2=np.random.default_rng(54261);blocks=np.array([daily.iloc[np.arange(j,j+L)%N].to_numpy() for j in range(N)]); draws=rng2.integers(0,N,size=(10000,(N+L-1)//L));sample=blocks[draws].reshape(10000,-1,2)[:,:N,:].sum(axis=1);means=sample[:,0]/np.where(sample[:,1]>0,sample[:,1],np.nan);blockci=np.nanquantile(means,[.025,.975]).tolist()
  reports[k]={'signals':n,'five_day_block_bootstrap_95_mean':[round(float(v),4) for v in blockci],'distinct_macro_observation_dates':len(g),'gross_usd':round(float(q.gross_usd.sum()),4),'net_cost_proxy_usd':round(float(q.fixed_cost_proxy_net_usd.sum()),4),'net_per_event':round(float(q.fixed_cost_proxy_net_usd.mean()),4) if n else None,'event_cluster_bootstrap_95_mean':[round(float(x),4) for x in ci] if ci else None,'years':{str(y):{'n':int(len(v)),'gross_usd':round(float(v.gross_usd.sum()),4),'net_proxy':round(float(v.fixed_cost_proxy_net_usd.sum()),4)} for y,v in q.groupby(q.entry_noon_date.str[:4])}}
 out={'limitations':'RETROSPECTIVE ASSOCIATION, not an actual executable backtest. Noon fixing only; original execution, margin, stops, risk, intraday and swap not modeled; current-vintage macro. Earlier data are not chronologically forward validation.','input_exclusions':skip,'reports':reports}
 (P/'older_results.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
if __name__=='__main__':main()
