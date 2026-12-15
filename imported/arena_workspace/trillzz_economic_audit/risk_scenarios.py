"""Illustrative Monte Carlo, NOT APPROVED for trading, no broker connection."""
from pathlib import Path
import json
import numpy as np,pandas as pd
P=Path(__file__).resolve().parent

def simulate(risk,exp,target,policy,paths=20000,days=250,trades_per_day=2,seed=5105):
 assert 0<=exp<=1 and risk>0 and policy in ('firm_only','internal_guards')
 rng=np.random.default_rng(seed);equity=np.zeros(paths);peak=np.zeros(paths);maxdd=np.zeros(paths);state=np.zeros(paths,dtype=np.int8);passday=np.zeros(paths,dtype=np.int16);failday=np.zeros(paths,dtype=np.int16)
 for day in range(1,days+1):
  daily=np.zeros(paths);paused=np.zeros(paths,bool)
  for _ in range(trades_per_day):
   active=(state==0)&~paused
   if not active.any():break
   # Draw all paths deterministically; iid +/- one nominal R with given NET expectation.
   step=np.where(rng.random(paths)<(1+exp)/2,risk,-risk);step[~active]=0;equity+=step;daily+=step;peak=np.maximum(peak,equity);maxdd=np.maximum(maxdd,peak-equity)
   fail=active&((equity<=-400)|(daily<=-200))
   if policy=='internal_guards':fail|=active&(equity<=-150)
   state[fail]=2;failday[fail]=day
   if policy=='internal_guards':paused|=(daily<=-50)
   success=(state==0)&(equity>=target)&(day>=2);state[success]=1;passday[success]=day
 return {'risk_usd':risk,'risk_pct_initial':risk/50,'net_expectancy_R':exp,'target_usd':target,'policy':policy,'days':days,'trades_per_day_max':trades_per_day,'paths':paths,'pass_probability':float(np.mean(state==1)),'shutdown_or_breach_probability':float(np.mean(state==2)),'unresolved_probability':float(np.mean(state==0)),'median_days_if_pass':float(np.median(passday[state==1])) if (state==1).any() else None,'median_max_closed_dd':float(np.median(maxdd)),'p95_max_closed_dd':float(np.quantile(maxdd,.95)),'seed':seed}

def main():
 rows=[]
 for risk in (5.,12.5,25.):
  for e in (0.,.1,.2):
   for target in (400.,200.):
    for pol in ('internal_guards','firm_only'):rows.append(simulate(risk,e,target,pol))
 out=P/'outputs';out.mkdir(exist_ok=True);pd.DataFrame(rows).to_csv(out/'risk_scenarios.csv',index=False)
 (out/'risk_assumptions.json').write_text(json.dumps({'hypothetical_not_approved':True,'account_start':5000,'fixed_risk_no_compounding':True,'distribution':'iid +/-1R with probability p=(1+assumed NET expectation)/2; costs already included in R outcome','max_trades_per_day':2,'max_days':250,'seed':5105,'paths':20000,'daily_breach':-200,'overall_firm_breach':-400,'internal_daily_pause':-50,'internal_overall_shutdown':-150,'positive_profit_target':True,'min_trading_days':2,'phase_reset':'each target modelled separately at initial 5000','not_modelled':['intra-trade floating equity','slippage gaps beyond 1R','news adjustment','variable spread','partial fills','weekends','serial dependence','correlated positions','account-specific size, leverage and terms','minimum lot quantization','market unavailability','minimum trading days for older accounts','reward payouts'], 'warning':'not calibrated to any tested strategy; distribution, independence and assumed edge dominate; no actual challenge success probabilities'},indent=2));print(pd.DataFrame(rows).to_string(index=False))
if __name__=='__main__':main()
