"""Illustrative 0.01 lot/step, 1:100 margin: NOT APPROVED and not broker metadata."""
import math
from pathlib import Path
import pandas as pd
rows=[]
for sym,p in [('AUDUSD',.65),('NZDUSD',.60),('EURUSD',1.10),('GBPUSD',1.25)]:
 for stop in [30,60,120]:
  for budget in [5,12.5,25]:
   per=.1*stop+.08;steps=math.floor((budget+1e-9)/per);lot=steps*.01;notional=steps*1000*p;r=steps*per
   rows.append(dict(symbol=sym,illustrative_bid=p,stop_pips=stop,budget_usd=budget,min_lot_assumed=.01,calculated_lot=lot,estimated_risk_usd=round(r,2),notional_usd=round(notional,2),margin_at_100_to_1_usd=round(notional/100,2),under_internal_1000_notional=(lot>0 and notional<=1000),min_lot_feasible_for_budget=(steps>=1),not_approved=True))
p=Path(__file__).resolve().parent/'outputs';p.mkdir(exist_ok=True);pd.DataFrame(rows).to_csv(p/'lot_feasibility_scenarios.csv',index=False)
