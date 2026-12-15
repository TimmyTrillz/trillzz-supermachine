"""B23 frozen rule via Search B's own engine, per symbol (keeps sym), with an entry-delay option. Costs = fx_costs base (patched
exactly as shared/forward/forward_b.py). Used by the TB-EXEC-005 audit (PREREG_B23_AUDIT_20261215.md)."""
import sys, numpy as np, pandas as pd
sys.path.insert(0,'/mnt/project-files/strategy-research/higher-risk/code'); sys.path.insert(0,'/mnt/project-files/strategy-research/shared/costs')
import data, sim, fx_costs as F
tier='base'
for s in list(data.TABLE_PIPS):
    if s in F.SPREAD[tier]: data.TABLE_PIPS[s]=F.SPREAD[tier][s]
_s=sim.CostModel.slip; _f=sim.CostModel.fixed_usd
sim.CostModel.slip=lambda self,stop: (F.SLIP_SIDE[tier]+(F.STOP_EXTRA[tier] if stop else 0.0))*data.pip(self.sym) if self.sym in F.SPREAD[tier] else _s(self,stop)
sim.CostModel.fixed_usd=lambda self,price,spr: np.full_like(price,F.COMM_USD_RT[tier]/100.0) if self.sym in F.SPREAD[tier] else _f(self,price,spr)
import families
from families2 import Ctx
from families3 import sim_rows
from data import FX
B=37.5; K,H,SST=1.5,10,2.5
cal=pd.read_csv('/mnt/project-files/strategy-research/data/US_EVENT_CALENDAR_2010_2024.csv'); cal['date']=pd.to_datetime(cal.date)
usd_ev=set(cal.date)
CT={}
def ctx(s):
    if s not in CT:
        families.T0=pd.Timestamp('2010-01-01'); CT[s]=Ctx(s,False)
    return CT[s]
def trades(entry_off=pd.Timedelta(hours=1), syms=None):
    out=[]
    for s in (syms or FX):
        if 'USD' not in s: continue
        C=ctx(s); d=C.d; lab=d.index; mv=d.c.diff(); atr=d.atr.shift(1); rr=[]; meta=[]
        idx=np.nonzero((np.abs(mv.values)>=K*atr.values)&(lab>=pd.Timestamp('2010-01-01')))[0]
        for i in idx:
            if i+1>=len(d) or lab[i] not in usd_ev: continue
            side=int(np.sign(mv.iloc[i])); et=lab[i+1]+entry_off
            if i+1+H>=len(d): continue
            xt=lab[i+1+H]+pd.Timedelta(hours=1)
            ei=int(C.t.searchsorted(et)); xi=int(C.t.searchsorted(xt))
            if ei>=len(C.t) or xi>=len(C.t) or xi<=ei: continue
            if C.t[ei]-et>pd.Timedelta(hours=2): continue
            a=d.atr.iloc[i]
            if not np.isfinite(a): continue
            rr.append((ei,side,SST*a,0.0,xi,np.nan)); meta.append((lab[i],mv.iloc[i]/atr.iloc[i]))
        df=sim_rows(C,rr,eprice=True)
        if df is None or not len(df): continue
        df=df.reset_index(drop=True); df['sym']=s; df['event_date']=[m[0] for m in meta]; df['move_atr']=[m[1] for m in meta]
        out.append(df)
    df=pd.concat(out,ignore_index=True)
    df['u']=np.floor(B/df.risk_u.values+1e-9); df=df[df.u>0].copy(); df['R']=df.u*df.pnl_u/B
    return df.sort_values(['entry_t','sym']).reset_index(drop=True)
