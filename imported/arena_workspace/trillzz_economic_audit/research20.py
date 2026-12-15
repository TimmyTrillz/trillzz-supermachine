"""D2-20 research only: violates internal notional policy. Never submits orders."""
from pathlib import Path
import hashlib,json,os
import numpy as np,pandas as pd
import engine_reference as ref
P=Path(__file__).resolve().parent
DATA=Path(os.environ.get('TRILLZZ_DATA_DIR',str(P/'data')))
ref.ROOT=DATA
SYMS=['AUDUSD','EURUSD','GBPUSD','NZDUSD'];PIP=.0001;UNITS=1000
EXPECTED='8f5f1533bb8858e5fbc7470b84e9eaa61bcb9c761a13f4d041c50c6a3f6ef0b7'
def verify():
 assert hashlib.sha256((P/'01_FROZEN_RESEARCH.md').read_bytes()).hexdigest()==EXPECTED,'frozen spec changed'
 assert hashlib.sha256((P/'engine_reference.py').read_bytes()).hexdigest()=='46db0a195eeed6a8f9e955cc97f72def439526ecbb609c4f9c62e5f53d84b780'

def rank(dfs,day):
 a=pd.Timestamp(day)-pd.Timedelta(days=4)+pd.Timedelta(hours=18);b=a-pd.Timedelta(days=7);r={}
 for s in SYMS:
  if a not in dfs[s].index or b not in dfs[s].index:return None
  r[s]=float(np.log(dfs[s].loc[a,'open_bid']/dfs[s].loc[b,'open_bid']))
 order=sorted(SYMS,key=lambda s:(r[s],s))
 return order[-1],order[0],r

def rollover(exit_t,entry_t):
 n=0;t=entry_t.normalize()+pd.Timedelta(days=1)
 while t<=exit_t:
  n+=3 if t.dayofweek==3 else 1;t+=pd.Timedelta(days=1)
 return n

def sim(df,event,spread,slip,overnight):
 t=pd.Timestamp(event['entry_time']);end=pd.Timestamp(event['end_time']);side=event['side'];atr=event['atr'];r=event.copy()
 if t not in df.index:r['status']='no_entry_bar';return r
 bid=float(df.loc[t,'open_bid']);entry=bid+(spread+slip if side==1 else -slip);stop=entry-side*atr;target=entry+side*2*atr
 r.update(entry_price=entry,notional_usd=entry*UNITS,nominal_stop_risk_usd=atr*UNITS+slip*UNITS+.07,spread_pips=spread/PIP,slip_pips=slip/PIP,stop=stop,target=target)
 when=t;px=None;reason=None
 while when<end:
  if when not in df.index:r.update(status='censored_missing_bar',censor_time=str(when));return r
  z=df.loc[when];o=float(z.open_bid)+(spread if side==-1 else 0);h=float(z.high_bid)+(spread if side==-1 else 0);l=float(z.low_bid)+(spread if side==-1 else 0)
  so=o<=stop if side==1 else o>=stop;to=o>=target if side==1 else o<=target;sh=l<=stop if side==1 else h>=stop;th=h>=target if side==1 else l<=target
  if so:px=o-side*slip;reason='stop_gap';break
  if to:px=target;reason='target_gap';break
  if sh and th:px=stop-side*slip;reason='stop_ambiguous';break
  if sh:px=stop-side*slip;reason='stop';break
  if th:px=target;reason='target';break
  when+=pd.Timedelta(minutes=15)
 if reason is None:
  if end not in df.index:r.update(status='censored_missing_exit',censor_time=str(end));return r
  px=float(df.loc[end,'open_bid'])+(spread if side==-1 else 0)-side*slip;reason='time';when=end
 n=rollover(when,t);fin=n*overnight*PIP*UNITS
 r.update(status='completed',exit_bar_time=str(when),exit_reason=reason,exit_price=px,rollover_units=n,financing_cost_usd=fin,net_usd=side*(px-entry)*UNITS-.07-fin)
 return r

def ci5(v):
 v=np.asarray(v,float);n=len(v)
 if n<20:return None
 rng=np.random.default_rng(7312);blocks=int(np.ceil(n/5));starts=rng.integers(0,n,size=(10000,blocks));idx=(starts[:,:,None]+np.arange(5))%n;sample=v[idx.reshape(10000,-1)[:,:n]].mean(axis=1)
 return list(map(lambda x:round(float(x),5),np.quantile(sample,[.025,.975])))

def main():
 verify();dfs={s:ref.load(s) for s in SYMS};atrs={s:ref.day_history(x)[1] for s,x in dfs.items()};events=[];missing={'rank_missing':0,'atr_missing':0,'known_end_beyond_2024':0};signals=[]
 for day in pd.date_range('2023-01-01','2024-12-31',freq='W-TUE'):
  start=day+pd.Timedelta(hours=10);end=day+pd.Timedelta(days=3,hours=18)
  if end>pd.Timestamp('2024-12-31 23:45'):missing['known_end_beyond_2024']+=1;continue
  rr=rank(dfs,day)
  if rr is None:missing['rank_missing']+=1;continue
  high,low,r=rr;prev=ref.prev_weekday(day.date())
  if prev not in atrs[high] or prev not in atrs[low]:missing['atr_missing']+=1;continue
  signals.append(dict(date=str(day.date()),winner=high,loser=low,**{f'return_{s}':r[s] for s in SYMS}))
  for sym,side in ((high,1),(low,-1)):
   events.append(dict(id='D2-20',date=str(day.date()),symbol=sym,side=side,entry_time=start,end_time=end,atr=atrs[sym][prev],rank_return=r[sym]))
 out=P/'outputs';out.mkdir(exist_ok=True);pd.DataFrame(signals).to_csv(out/'D2-20_signals.csv',index=False)
 summary={}; event_modes={}
 for mode,sp,sl,ov in [('base',1.5*PIP,.1*PIP,.1),('stress',3*PIP,.2*PIP,.3)]:
  rows=[sim(dfs[x['symbol']],x,sp,sl,ov) for x in events];leg=pd.DataFrame(rows);leg.to_csv(out/f'D2-20_{mode}_legs.csv',index=False)
  portfolios=[]
  for date,g in leg.groupby('date',sort=True):
   complete=len(g)==2 and (g.status=='completed').all();entry_filled=len(g)==2 and g.notional_usd.notna().all();gross=float(g.notional_usd.sum()) if entry_filled else None;bothrisk=float(g.nominal_stop_risk_usd.sum()) if entry_filled else None
   row={'date':date,'status':'completed' if complete else 'censored_or_no_entry','leg_count':len(g),'actual_policy_feasible':bool(entry_filled and gross<=1000 and (g.nominal_stop_risk_usd<=12.5).all()),'gross_notional_usd':gross,'initial_nominal_stop_risk_usd':bothrisk,'net_usd':float(g.net_usd.sum()) if complete else None,'R':float(g.net_usd.sum()/bothrisk) if complete else None}
   portfolios.append(row)
  port=pd.DataFrame(portfolios);port.to_csv(out/f'D2-20_{mode}_portfolio.csv',index=False);good=port[port.status=='completed'];v=good.net_usd.to_numpy();curve=np.r_[0,np.cumsum(v)];dd=float((np.maximum.accumulate(curve)-curve).max()) if len(curve) else 0
  byyear={str(y):{'completed':int(len(good[good.date.str.startswith(str(y))])),'net':round(float(good[good.date.str.startswith(str(y))].net_usd.sum()),4)} for y in (2023,2024)}
  summary[mode]={'signals':len(port),'completed_weeks':len(good),'incomplete_weeks':len(port)-len(good),'net_usd':round(float(v.sum()),4),'mean_usd':round(float(v.mean()),5) if len(v) else None,'mean_R':round(float(good.R.mean()),5) if len(good) else None,'net_CI_weekblock_95_per_portfolio':ci5(v),'closed_dd_usd':round(dd,4),'yearly':byyear,'actual_policy_feasible_events':int(port.actual_policy_feasible.sum()),'median_gross_notional_usd':round(float(port.gross_notional_usd.median()),2),'mean_initial_nominal_risk_usd':round(float(port.initial_nominal_stop_risk_usd.mean()),3)}
  event_modes[mode]=port
 base=summary['base'];stress=summary['stress'];year=base['yearly'];c=base['net_CI_weekblock_95_per_portfolio']
 decision='REJECT_DEV' if base['net_usd']<=0 or stress['net_usd']<=0 else ('INCONCLUSIVE' if base['completed_weeks']<40 or any(year[str(y)]['net']<=0 for y in (2023,2024)) or base['incomplete_weeks'] or c is None or c[0]<=0 else 'PRELIMINARY_RESEARCH_ONLY')
 raw=[]
 for signal in signals:
  t=pd.Timestamp(signal['date'])+pd.Timedelta(hours=10);end=t.normalize()+pd.Timedelta(days=3,hours=18);q={}
  for sym in (signal['winner'],signal['loser']):
   idx=pd.date_range(t,end,freq='15min')
   if not idx.isin(dfs[sym].index).all():break
   q[sym]=float(np.log(dfs[sym].loc[end,'open_bid']/dfs[sym].loc[t,'open_bid'])*10000)
  if len(q)==2:raw.append({'date':signal['date'],'winner':signal['winner'],'loser':signal['loser'],'winner_minus_loser_signed_bid_basis_points':q[signal['winner']]-q[signal['loser']]})
 raw=pd.DataFrame(raw);raw.to_csv(out/'D2-20_bid_predictive.csv',index=False)
 res={'id':'D2-20','decision':decision,'scenario':'NOT APPROVED; research only, gross-notional policy violated','missing':missing,'modes':summary,'predictive':{'complete_unstopped_weeks':len(raw),'mean_difference_bp':round(float(raw.winner_minus_loser_signed_bid_basis_points.mean()),5) if len(raw) else None,'five_week_ci_bp':ci5(raw.winner_minus_loser_signed_bid_basis_points) if len(raw) else None},'spec_sha256':EXPECTED}
 (out/'D2-20_summary.json').write_text(json.dumps(res,indent=2));print(json.dumps(res,indent=2))
if __name__=='__main__':main()
