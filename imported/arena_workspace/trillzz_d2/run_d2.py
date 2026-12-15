"""D2 development screens. Does not touch protected 2025+ FX data or connect to MT5."""
from pathlib import Path
import json,hashlib
import pandas as pd
import numpy as np
from execution_d1 import load,day_history,prev_weekday,simulate_signal,PIP
P=Path(__file__).resolve().parent
IDS=['D2-01','D2-02','D2-03','D2-04','D2-05']
DESC={'D2-01':'Front-end Treasury yield shock','D2-02':'Treasury curve steepening shock','D2-03':'US equity selloff / risk-off','D2-04':'Equity implied-volatility term backwardation','D2-05':'US inflation-breakeven increase'}

def macro_load(s):
 x=pd.read_csv(P/'macro_data'/f'{s}.csv',parse_dates=['observation_date']);x[s]=pd.to_numeric(x[s],errors='coerce');x=x.dropna().set_index('observation_date')[[s]]
 if len(x) and x.index.max()>pd.Timestamp('2024-12-31'):raise ValueError('protected data detected')
 if x.index.has_duplicates or not x.index.is_monotonic_increasing:raise ValueError('macro timestamps malformed')
 return x

def lagged(df,day):
 """No observation newer than d-4 calendar days; earliest age <=8; prior gap <=4."""
 now=pd.Timestamp(day);allowed=df.loc[df.index<=now-pd.Timedelta(days=4)]
 if len(allowed)<2:return None
 current=allowed.iloc[-1]; prior=allowed.iloc[-2];t=allowed.index[-1];pt=allowed.index[-2]
 if (now-t).days>8 or (t-pt).days>4:return None
 return current,prior,t,pt

def build_signals(aud,series):
 hist,atr=day_history(aud);dates=sorted(set(aud.index.date));events=[];blocked={'missing_prior_atr':0,'missing_macro':{k:0 for k in IDS}}
 S={k:series[k] for k in ['DGS2','DGS10','SP500','VIXCLS','VXVCLS','T10YIE']}
 shapes={
 'D2-01':S['DGS2'],
 'D2-02':S['DGS2'].join(S['DGS10'],how='inner'),
 'D2-03':S['SP500'],
 'D2-04':S['VIXCLS'].join(S['VXVCLS'],how='inner'),
 'D2-05':S['T10YIE']}
 for d in dates:
  if d.year not in (2023,2024) or d.weekday()>=5:continue
  prev=prev_weekday(d)
  if prev not in atr:blocked['missing_prior_atr']+=1;continue
  for key in IDS:
   src=lagged(shapes[key],d)
   if src is None:blocked['missing_macro'][key]+=1;continue
   cur,prior,ct,pt=src;side=0;value=0.
   if key=='D2-01':
    value=cur.DGS2-prior.DGS2;side=-1 if value>=.05 else (1 if value<=-.05 else 0)
   elif key=='D2-02':
    value=(cur.DGS10-cur.DGS2)-(prior.DGS10-prior.DGS2);side=-1 if value>=.05 else 0
   elif key=='D2-03':
    value=cur.SP500/prior.SP500-1;side=-1 if value<=-.01 else 0
   elif key=='D2-04':
    value=cur.VIXCLS/cur.VXVCLS if cur.VXVCLS else float('nan');side=-1 if value>1.05 else 0
   elif key=='D2-05':
    value=cur.T10YIE-prior.T10YIE;side=1 if value>=.05 else 0
   if side:
    dt=pd.Timestamp(d);events.append({'branch':key,'date':str(d),'entry_time':dt+pd.Timedelta(hours=10),'end_time':dt+pd.Timedelta(hours=18),'side':side,'atr':atr[prev],'macro_observation_date':str(ct.date()),'macro_previous_date':str(pt.date()),'feature_value':value})
 return events,blocked

def bstrap_daily(x):
 # All weekdays incl zero-trade days. Nonoverlapping? moving blocks wrap; descriptive only.
 n=len(x);L=5;rng=np.random.default_rng(54261); blocks=np.array([np.take(x,np.arange(i,i+L)%n) for i in range(n)])
 idx=rng.integers(0,n,size=(10000,(n+L-1)//L));samples=blocks[idx].reshape(10000,-1)[:,:n]
 return [round(float(v),6) for v in np.quantile(samples.mean(axis=1),[.025,.975])]

def summarize(df):
 complete=df[df.status=='completed'].copy();out={}
 vals=complete.net_usd.to_numpy(float);wins=vals[vals>0];losses=vals[vals<0];n=len(vals)
 cum=np.r_[0.,np.cumsum(vals)];dd=float((np.maximum.accumulate(cum)-cum).max())
 streak=peak=0
 for z in vals:
  streak=streak+1 if z<0 else 0;peak=max(streak,peak)
 perday=pd.Series(0.,index=pd.bdate_range('2023-01-01','2024-12-31'))
 if n:
  dv=complete.assign(day=pd.to_datetime(complete.date)).groupby('day').net_usd.sum();perday.loc[dv.index]=dv.values
 y={};m={}
 for year in [2023,2024]:
  q=complete[complete.date.str.startswith(str(year))];y[str(year)]={'trades':len(q),'net_usd':round(float(q.net_usd.sum()),4)}
 for date,value in perday.resample('ME').sum().items():m[date.strftime('%Y-%m')]=round(float(value),4)
 # D1 exit model charges $0.07 fee and compares risk nominally from execution entry.
 gross=float(wins.sum());loss=float(-losses.sum())
 risk_ratio=float(np.mean(complete.net_usd/complete.nominal_stop_risk_usd)) if n else None
 out={'signals':len(df),'trades':n,'risk_skips':int((df.status=='risk_skipped').sum()),'missing_entry':int((df.status=='no_entry_bar').sum()),'censored':int(df.status.str.startswith('censored').sum()),'net_usd':round(float(vals.sum()),4),'gross_gain_usd':round(gross,4),'gross_loss_usd':round(loss,4),'profit_factor':round(gross/loss,4) if loss else None,'win_pct':round(float((vals>0).mean()*100),2) if n else None,'mean_usd':round(float(vals.mean()),4) if n else None,'avg_win_usd':round(float(wins.mean()),4) if len(wins) else None,'avg_loss_usd':round(float(losses.mean()),4) if len(losses) else None,'mean_nominal_R':round(risk_ratio,4) if n else None,'max_closed_equity_dd_usd':round(dd,4),'max_floating_equity_dd_usd':None,'closed_losing_streak':peak,'worst_trade_usd':round(float(vals.min()),4) if n else None,'avg_trades_month':round(n/24,3),'yearly':y,'monthly':m,'worst_month':min(m,key=m.get),'worst_month_pnl':min(m.values()),'daily_mean_block_bootstrap_ci':bstrap_daily(perday.to_numpy()),'fixed_path_extra_cost_headroom_usd_per_trade':round(float(vals.mean()),4) if n and vals.mean()>0 else 0.,'fixed_path_cost_headroom_warning':'proxy only; varying costs change exit path', 'exit_counts':complete.exit_reason.value_counts().to_dict() if n else {}}
 return out

def main():
 aud=load('AUDUSD');series={s:macro_load(s) for s in ['DGS2','DGS10','SP500','VIXCLS','VXVCLS','T10YIE']}
 events,blocked=build_signals(aud,series);results={};ledger=[]
 for k in IDS:
  signal=[e for e in events if e['branch']==k];results[k]={}
  for mode,sp,sl in [('base',1.5*PIP,.1*PIP),('stress',3*PIP,.2*PIP)]:
   rows=[simulate_signal(x,aud,sp,sl) for x in signal]; df=pd.DataFrame(rows)
   if df.empty:df=pd.DataFrame(columns=['date','status','net_usd','exit_reason','nominal_stop_risk_usd'])
   df.to_csv(P/f'{k}_{mode}_trades.csv',index=False);results[k][mode]=summarize(df)
  b=results[k]['base'];s=results[k]['stress']
  if b['trades']==0: verdict='INCONCLUSIVE_NO_COMPLETED_TRADES'
  elif b['net_usd']<=0 or s['net_usd']<=0:verdict='REJECT_DEV'
  elif b['trades']<40 or min(b['yearly'][y]['trades'] for y in ['2023','2024'])<15 or min(b['yearly'][y]['net_usd'] for y in ['2023','2024'])<=0 or b['censored'] or b['missing_entry'] or b['daily_mean_block_bootstrap_ci'][0]<=0:verdict='INCONCLUSIVE'
  else:verdict='RESEARCH_ONLY'
  ledger.append({'id':k,'mechanism':DESC[k],'completed':True,'verdict':verdict,'base_trades':b['trades'],'base_net_usd':b['net_usd'],'stress_net_usd':s['net_usd'],'base_pf':b['profit_factor'],'base_mean_usd':b['mean_usd'],'avg_trades_month':b['avg_trades_month'],'ci95_daily_low':b['daily_mean_block_bootstrap_ci'][0],'ci95_daily_high':b['daily_mean_block_bootstrap_ci'][1],'eligible_final_holdout':False,'broker_costs_verified':False})
 out={'spec_sha256':hashlib.sha256((P/'01_FROZEN_D2_SPEC.md').read_bytes()).hexdigest(),'input_exclusions':blocked,'ledger':ledger,'results':results}
 (P/'results.json').write_text(json.dumps(out,indent=2));pd.DataFrame(ledger).to_csv(P/'completed_trial_ledger.csv',index=False)
 print(json.dumps({'input_exclusions':blocked,'ledger':ledger},indent=2))
if __name__=='__main__':main()
