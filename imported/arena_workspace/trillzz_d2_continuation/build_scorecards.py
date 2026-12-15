from pathlib import Path
import pandas as pd,json
P=Path(__file__).resolve().parent
old=json.loads((P/'prior_d2/results.json').read_text());new=json.loads((P/'new_results.json').read_text());out=[]
for ledger,data in [(old['ledger'],old['results']),(new['ledger'],new['details'])]:
 for row in ledger:
  k=row['id'];b=data[k]['base'];s=data[k]['stress'];t=pd.read_csv((P/'prior_d2' if k in old['results'] else P)/f'{k}_base_trades.csv');t=t[t.status=='completed']
  obs=int(t.macro_observation_date.nunique()) if 'macro_observation_date' in t else len(t)
  out.append({'id':k,'description':row.get('mechanism'),'decision':row.get('status',row.get('verdict')),'completed_trades':b['trades'],'distinct_signal_dates_or_macro_observations':obs,'base_net_usd':b['net_usd'],'stress_net_usd':s['net_usd'],'base_mean_usd':b['mean_usd'],'base_mean_R':b['mean_nominal_R'],'base_PF':b['profit_factor'],'stress_PF':s['profit_factor'],'base_avg_win':b['avg_win_usd'],'base_avg_loss':b['avg_loss_usd'],'per_month':b['avg_trades_month'],'closed_DD_usd':b['max_closed_equity_dd_usd'],'floating_DD':'unobserved','censored':b['censored'],'missing_entry':b['missing_entry'],'daily_block_CI_lower':b['daily_mean_block_bootstrap_ci'][0],'daily_block_CI_upper':b['daily_mean_block_bootstrap_ci'][1],'2023_net':b['yearly']['2023']['net_usd'],'2024_net':b['yearly']['2024']['net_usd'],'coverage':'2023–2024 dev, bid OHLC, inferred clock, not independent','caveat':'features current-vintage where macro; not account qualified'})
pd.DataFrame(out).to_csv(P/'cumulative_d2_scorecards.csv',index=False)
