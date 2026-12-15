"""Three registered development screens; no protected price inputs."""
from pathlib import Path
import sys,json,hashlib,os
import pandas as pd,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent/'prior_d2'))
import execution_d1
from execution_d1 import load,day_history,prev_weekday,simulate_signal,PIP
execution_d1.ROOT=Path(os.environ.get('BASELINE_DIR',str(Path(__file__).resolve().parent/'baseline_data')))
from run_d2 import summarize
P=Path(__file__).resolve().parent
IDs=['D2-06','D2-07','D2-08']
DESC={'D2-06':'Daily post-fix inventory unwinding','D2-07':'Copper terms-of-trade shock','D2-08':'US initial-claims labor shock'}
def read_macro(s):
 p=P/'new_macro'/f'{s}.csv'
 if not p.exists():return None
 x=pd.read_csv(p,parse_dates=['observation_date']);x[s]=pd.to_numeric(x[s],errors='coerce');x=x.dropna().set_index('observation_date')[[s]]
 if x.index.max()>pd.Timestamp('2024-12-31') or not x.index.is_monotonic_increasing or x.index.has_duplicates:raise ValueError('macro out of bounds or malformed')
 return x

def signal_macro(data,day,kind):
 if data is None:return None
 if kind=='D2-07':lag,stale,lo,hi=60,100,25,35
 elif kind=='D2-08':lag,stale,lo,hi=14,24,5,9
 else:raise ValueError(kind)
 d=pd.Timestamp(day);a=data.loc[data.index<=d-pd.Timedelta(days=lag)]
 if len(a)<2:return None
 t,pt=a.index[-1],a.index[-2]
 if (d-t).days>stale or not lo<=(t-pt).days<=hi:return None
 v,p=float(a.iloc[-1,0]),float(a.iloc[-2,0]);delta=v/p-1 if kind=='D2-07' else v-p
 threshold=.05 if kind=='D2-07' else 25000
 side=(1 if delta>=threshold else -1 if delta<=-threshold else 0)
 return {'side':side,'feature_value':delta,'macro_observation_date':str(t.date()),'macro_previous_date':str(pt.date())}

def build(aud,copper,claims):
 _,atr=day_history(aud);events=[];missing={'no_atr':0,'macro_unavailable':{'D2-07':0,'D2-08':0}}
 for day in sorted(set(aud.index.date)):
  if day.year not in (2023,2024) or day.weekday()>=5:continue
  prev=prev_weekday(day)
  if prev not in atr:missing['no_atr']+=1;continue
  midnight=pd.Timestamp(day)
  events.append({'branch':'D2-06','date':str(day),'entry_time':midnight+pd.Timedelta(hours=18,minutes=15),'end_time':midnight+pd.Timedelta(hours=22),'side':1,'atr':atr[prev]})
  for key,src in [('D2-07',copper),('D2-08',claims)]:
   v=signal_macro(src,day,key)
   if v is None:missing['macro_unavailable'][key]+=1;continue
   if v['side']:
    events.append({'branch':key,'date':str(day),'entry_time':midnight+pd.Timedelta(hours=10),'end_time':midnight+pd.Timedelta(hours=18),'atr':atr[prev],**v})
 return events,missing

def main():
 data={s:read_macro(s) for s in ('PCOPPUSDM','ICSA')};aud=load('AUDUSD');events,missing=build(aud,*data.values());result={};ledger=[];annual=[];monthly=[]
 for k in IDs:
  source_missing=(k=='D2-07' and data['PCOPPUSDM'] is None) or (k=='D2-08' and data['ICSA'] is None)
  if source_missing:ledger.append({'id':k,'mechanism':DESC[k],'status':'BLOCKED_DATA','completed':False});continue
  es=[x for x in events if x['branch']==k];result[k]={}
  for mode,spread,slip in [('base',1.5*PIP,.1*PIP),('stress',3*PIP,.2*PIP)]:
   df=pd.DataFrame([simulate_signal(e,aud,spread,slip) for e in es])
   if df.empty:df=pd.DataFrame(columns=['date','status','net_usd','exit_reason','nominal_stop_risk_usd'])
   df.to_csv(P/f'{k}_{mode}_trades.csv',index=False);res=summarize(df)
   if len(df):
    d=df[df.status=='completed'];res['distinct_feature_observation_dates']=int(d.macro_observation_date.nunique()) if 'macro_observation_date' in d.columns else len(d)
    res['max_event_concentration_usd']=round(float(d.groupby('macro_observation_date').net_usd.sum().max()),4) if 'macro_observation_date' in d.columns and len(d) else None
    res['fixed_round_trip_cost_proxy_usd']=round(spread/PIP*.1+2*slip/PIP*.1+.07,4)
    res['fixed_path_break_even_gross_proxy_usd']=res['fixed_round_trip_cost_proxy_usd']
    res['gross_predictive_edge_usd_per_trade_proxy']=round(res['mean_usd']+res['fixed_round_trip_cost_proxy_usd'],4) if res['mean_usd'] is not None else None
    res['gross_predictive_edge_warning']='fixed round-trip proxy; limit-target fills and spread-influenced triggers vary; not separately observed gross executions'
   result[k][mode]=res
   for y,q in res['yearly'].items():annual.append({'id':k,'mode':mode,'year':y,**q})
   for m,val in res['monthly'].items():monthly.append({'id':k,'mode':mode,'month':m,'net_usd':val})
  b=result[k]['base'];s=result[k]['stress']
  if not b['trades']:verdict='INCONCLUSIVE_NO_COMPLETED_TRADES'
  elif b['net_usd']<=0 or s['net_usd']<=0:verdict='REJECT_DEV'
  elif b['trades']<40 or min(b['yearly'][y]['trades'] for y in ('2023','2024'))<15 or min(b['yearly'][y]['net_usd'] for y in ('2023','2024'))<=0 or b['censored'] or b['missing_entry'] or b['daily_mean_block_bootstrap_ci'][0]<=0:verdict='INCONCLUSIVE'
  else:verdict='PRELIM_RESEARCH_ONLY'
  ledger.append({'id':k,'mechanism':DESC[k],'completed':True,'status':verdict,'signals':b['signals'],'trades':b['trades'],'distinct_feature_observation_dates':b.get('distinct_feature_observation_dates'),'base_net':b['net_usd'],'stress_net':s['net_usd'],'mean_usd':b['mean_usd'],'mean_R':b['mean_nominal_R'],'profit_factor':b['profit_factor'],'trades_per_month':b['avg_trades_month'],'closed_drawdown_usd':b['max_closed_equity_dd_usd'],'floating_drawdown':'NOT_OBSERVED','censored':b['censored'],'missing_entry':b['missing_entry'],'daily_CI':b['daily_mean_block_bootstrap_ci']})
 (P/'new_results.json').write_text(json.dumps({'spec_sha256':hashlib.sha256((P/'02_FROZEN_NEW_SCREENS.md').read_bytes()).hexdigest(),'missing':missing,'ledger':ledger,'details':result},indent=2))
 pd.DataFrame(ledger).to_csv(P/'new_ledger.csv',index=False);pd.DataFrame(annual).to_csv(P/'new_yearly.csv',index=False);pd.DataFrame(monthly).to_csv(P/'new_monthly.csv',index=False)
 print(json.dumps({'missing':missing,'ledger':ledger},indent=2))
if __name__=='__main__':main()
