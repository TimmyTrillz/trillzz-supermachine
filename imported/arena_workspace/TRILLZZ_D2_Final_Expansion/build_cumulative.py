from pathlib import Path
import pandas as pd,json
from itertools import combinations
P=Path(__file__).resolve().parent
old=pd.read_csv(P/'data/prior_d2_scorecards.csv');rows=[]
for x in old.to_dict('records'):
 rows.append({'id':x['id'],'mechanism':x['description'],'decision':x['decision'],'trades':x['completed_trades'],'distinct_event_dates':x['distinct_signal_dates_or_macro_observations'],'base_net':x['base_net_usd'],'stress_net':x['stress_net_usd'],'base_per_trade':x['base_mean_usd'],'mean_R':x['base_mean_R'],'base_pf':x['base_PF'],'stress_pf':x['stress_PF'],'trades_per_month':x['per_month'],'closed_dd':x['closed_DD_usd'],'floating_dd':'UNKNOWN','censored':x['censored'],'missing_entry':x['missing_entry'],'base_2023':x['2023_net'],'base_2024':x['2024_net'],'coverage':'2023-24 dev; event dates not proven independent'})
for batch in ('batch_01','batch_02','batch_03','batch_04','batch_06'):
 for x in pd.read_csv(P/f'outputs/{batch}/ledger.csv').to_dict('records'):
  rows.append({'id':x['id'],'mechanism':x['mechanism'],'decision':x['decision'],'trades':x['completed_trades'],'distinct_event_dates':x['distinct_source_or_event_dates'],'base_net':x['base_net'],'stress_net':x['stress_net'],'base_per_trade':x['base_mean'],'mean_R':x['mean_R'],'base_pf':x['base_pf'],'stress_pf':x['stress_pf'],'trades_per_month':x['trades_per_month'],'closed_dd':x['base_closed_dd'],'floating_dd':'UNKNOWN','censored':x['censored'],'missing_entry':x['missing_entry'],'base_2023':x['base_2023'],'base_2024':x['base_2024'],'coverage':'2023-24 dev; event dates not proven independent'})
r=pd.DataFrame(rows);r.to_csv(P/'outputs/cumulative_d2_ledger.csv',index=False);print('count',len(r),'decisions',r.decision.value_counts().to_dict())
# Shared dates and actually overlapping closed-trade intervals; this is not portfolio P&L.
files={}
for d in ('batch_01','batch_02','batch_03','batch_04','batch_06'):
 for f in (P/'outputs'/d).glob('D2-*_base_trades.csv'):
  x=pd.read_csv(f);x=x[x.status=='completed'].copy();x['entry_time']=pd.to_datetime(x.entry_time);x['exit_bar_time']=pd.to_datetime(x.exit_bar_time);files[f.name[:5]]=x
out=[]
for (a,x),(b,y) in combinations(files.items(),2):
 common=set(x.date)&set(y.date); overlap=0
 for d in common:
  for xx in x[x.date==d].itertuples():
   for yy in y[y.date==d].itertuples():
    if xx.entry_time<=yy.exit_bar_time and yy.entry_time<=xx.exit_bar_time:overlap+=1
 out.append({'a':a,'b':b,'common_trade_dates':len(common),'possibly_overlapping_exit_bar_intervals':overlap,'warning':'M15 exit time is bar start; equal or overlapping bars conservatively count, not true tick overlap'})
pd.DataFrame(out).to_csv(P/'outputs/new_pair_overlap.csv',index=False)
