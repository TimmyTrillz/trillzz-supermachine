"""Frozen final expansion, offline development data only. No trading or holdout."""
from pathlib import Path
import hashlib,json
import pandas as pd,numpy as np
import factory
from factory import engine,PIP
P=Path(__file__).resolve().parent
RBA=['2023-02-07','2023-03-07','2023-04-04','2023-05-02','2023-06-06','2023-07-04','2023-08-01','2023-09-05','2023-10-03','2023-11-07','2023-12-05','2024-02-06','2024-03-19','2024-05-07','2024-06-18','2024-08-06','2024-09-24','2024-11-05','2024-12-10']
def check_lock():
 c='candidates/batch_06_final.json'; lock=json.loads((P/'candidates/batch_06_lock.json').read_text()); spec=lock['spec']
 assert hashlib.sha256((P/c).read_bytes()).hexdigest()==lock['candidate_sha256']
 assert hashlib.sha256((P/spec).read_bytes()).hexdigest()==lock['spec_sha256']
 return json.loads((P/c).read_text()),spec,c

def rba_time(s):return pd.Timestamp(s+' 14:30',tz='Australia/Sydney').tz_convert('Europe/London').tz_localize(None)+pd.Timedelta(hours=2)

def rba_value(a,n,t):
 ts=pd.date_range(t,periods=2,freq='15min')
 if not (ts.isin(a.index).all() and ts.isin(n.index).all()):return None
 return float(np.log(a.loc[ts[-1],'close_bid']/a.loc[ts[0],'open_bid'])-np.log(n.loc[ts[-1],'close_bid']/n.loc[ts[0],'open_bid']))

def cot_value(cot,a,day,atr):
 t=pd.Timestamp(day)-pd.Timedelta(days=8)
 if t not in cot.index:return None
 loc=cot.index.get_loc(t)
 if not isinstance(loc,(int,np.integer)) or loc==0:return None
 pt=cot.index[loc-1]
 if not 5<=(t-pt).days<=9:return None
 cur,old=cot.iloc[loc],cot.iloc[loc-1];oi=float(cur.Open_Interest_All)
 if oi<=0:return None
 tt=t+pd.Timedelta(hours=10);pp=pt+pd.Timedelta(hours=10)
 if tt not in a.index or pp not in a.index:return None
 x=((cur.Lev_Money_Positions_Long_All-cur.Lev_Money_Positions_Short_All)-(old.Lev_Money_Positions_Long_All-old.Lev_Money_Positions_Short_All))/oi
 move=float(a.loc[tt,'open_bid']-a.loc[pp,'open_bid'])
 return float(x),move,str(t.date()),str(pt.date())

def make_events(a,n,cot):
 _,aa=engine.day_history(a);_,na=engine.day_history(n)
 ev={'D2-18':[],'D2-19':[]};missing={k:{'no_atr':0,'no_feature':0,'no_trigger':0} for k in ev}
 for ds in RBA:
  day=pd.Timestamp(ds).date();prev=engine.prev_weekday(day);k='D2-18';t=rba_time(ds)
  if prev not in na:missing[k]['no_atr']+=1;continue
  v=rba_value(a,n,t)
  if v is None:missing[k]['no_feature']+=1;continue
  side=1 if v>=.001 else -1 if v<=-.001 else 0
  if not side:missing[k]['no_trigger']+=1;continue
  entry=t+pd.Timedelta(minutes=30)
  ev[k].append(dict(branch=k,date=ds,entry_time=entry,end_time=entry+pd.Timedelta(hours=2),side=side,atr=na[prev],event_type='RBA',feature_value=v,cluster_date=ds,prior_observation_date=''))
 for d in sorted(set(a.index.date)):
  if d.year not in (2023,2024) or d.weekday()!=2:continue
  k='D2-19';prev=engine.prev_weekday(d)
  if prev not in aa:missing[k]['no_atr']+=1;continue
  v=cot_value(cot,a,d,aa[prev])
  if v is None:missing[k]['no_feature']+=1;continue
  flow,move,ct,pt=v
  if flow<.03 or move<aa[prev]:missing[k]['no_trigger']+=1;continue
  entry=pd.Timestamp(d)+pd.Timedelta(hours=10)
  ev[k].append(dict(branch=k,date=str(d),entry_time=entry,end_time=entry+pd.Timedelta(hours=8),side=-1,atr=aa[prev],event_type='CFTC_lev_hot',feature_value=flow,price_change_pips=move/PIP,cluster_date=ct,prior_observation_date=pt))
 return ev,missing

def predictive(es,df):
 rows=[]
 for x in es:
  t=x['entry_time'];end=x['end_time'];ts=pd.date_range(t,end,freq='15min')
  if not ts.isin(df.index).all():continue
  b=float(df.loc[t,'open_bid']);e=float(df.loc[end,'open_bid'])
  rows.append({'date':x['date'],'cluster_date':x['cluster_date'],'signed_forward_bid_pips':x['side']*(e-b)/PIP,'entry_time':t,'end_time':end})
 q=pd.DataFrame(rows); ci=None
 if len(q)>=10:
  z=q.groupby('cluster_date').signed_forward_bid_pips.mean().to_numpy();rng=np.random.default_rng(1781);ci=[round(float(x),3) for x in np.quantile(rng.choice(z,(10000,len(z)),replace=True).mean(axis=1),[.025,.975])]
 return q,{'signals':len(es),'complete_fixed_horizon':len(q),'missing_fixed_horizon':len(es)-len(q),'signed_mean_bid_pips':round(float(q.signed_forward_bid_pips.mean()),4) if len(q) else None,'cluster_bootstrap_95_pips_unadjusted':ci,'warning':'post-signal bid movement; no null control, no causality, no stops or costs, ignores multiplicity'}

def main():
 cs,spec,cfg=check_lock();a=engine.load('AUDUSD');n=engine.load('NZDUSD');cot=pd.read_csv(P/'data/cot_aud_2022_2024.csv',parse_dates=['Report_Date_as_YYYY-MM-DD']).sort_values('Report_Date_as_YYYY-MM-DD').set_index('Report_Date_as_YYYY-MM-DD');assert cot.index.max()<=pd.Timestamp('2024-12-31') and not cot.index.has_duplicates
 ev,missing=make_events(a,n,cot);out=P/'outputs/batch_06';out.mkdir(exist_ok=True,parents=True);pred={}
 for c in cs:
  k=c['id'];d=n if k=='D2-18' else a;factory.evaluate([c],{k:ev[k]},missing,d,out/('_'+k),spec,cfg)
  q,p=predictive(ev[k],d);q.to_csv(out/f'{k}_predictive_events.csv',index=False);pred[k]=p
  for f in (out/('_'+k)).glob(f'{k}_*_trades.csv'):f.replace(out/f.name)
 led=pd.concat([pd.read_csv(out/('_'+c['id'])/'ledger.csv') for c in cs],ignore_index=True);led.to_csv(out/'ledger.csv',index=False)
 (out/'predictive.json').write_text(json.dumps(pred,indent=2));(out/'exclusions.json').write_text(json.dumps(missing,indent=2));print(led.to_string(index=False));print(json.dumps(pred,indent=2));print(json.dumps(missing,indent=2))
if __name__=='__main__':main()
