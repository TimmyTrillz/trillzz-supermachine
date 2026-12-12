"""Re-run Search B's HR FX near-break-even variants (old-cost D and V mean R > -0.06, nD >= 60) with B's own code, costs patched
to the shared fx_costs tiers (low/base/stress). Output to /home/claude/research/reprice (B's files untouched).
Patch: B's spread table (max(bar min spread, table)) -> tier spread; slippage -> tier slip/side (+ tier stop extra on stops);
commission -> $14/lot RT (base, stress) or $7 (low). Swap unchanged (B's model; these families are intraday, mostly no nights)."""
import sys, pickle, numpy as np, pandas as pd
sys.path.insert(0,'/mnt/project-files/strategy-research/higher-risk/code'); sys.path.insert(0,'/mnt/project-files/strategy-research/shared/costs')
import data, sim, fx_costs as F
tier=sys.argv[1]; fam=sys.argv[2]; mod=sys.argv[3] if len(sys.argv)>3 else 'run_search'; ledger=sys.argv[4] if len(sys.argv)>4 else 'SEARCH_LEDGER_3282.csv'; basket=sys.argv[5] if len(sys.argv)>5 else fam
for s in list(data.TABLE_PIPS):
    if s in F.SPREAD[tier]: data.TABLE_PIPS[s]=F.SPREAD[tier][s]
_slip=sim.CostModel.slip; _fix=sim.CostModel.fixed_usd
def slip(self, stop):
    if self.sym in F.SPREAD[tier]: return (F.SLIP_SIDE[tier]+(F.STOP_EXTRA[tier] if stop else 0.0))*data.pip(self.sym)
    return _slip(self, stop)
def fixed(self, price, spr):
    if self.sym in F.SPREAD[tier]: return np.full_like(price, F.COMM_USD_RT[tier]/100.0)
    return _fix(self, price, spr)
sim.CostModel.slip=slip; sim.CostModel.fixed_usd=fixed
import importlib, run_search
run_search.OUT=f'/home/claude/research/reprice/{tier}_'+('ALL_' if '--all' in sys.argv else '')
RS=importlib.import_module(mod); RS.OUT=run_search.OUT
L=pd.read_csv('/mnt/project-files/strategy-research/higher-risk/results/'+ledger)
FX=set(data.FX)|set(data.XFX10)|{'FX8','XFX10'}
near=L[((L.fam==fam)|(fam=='ANY'))&L.sym.isin(FX)&(L.mRD>-0.06)&(L.mRV>-0.06)&(L.nD>=60)] if '--all' not in sys.argv else L[((L.fam==fam)|(fam=='ANY'))&L.sym.isin(FX)]
print(fam,tier,'near variants',len(near),flush=True)
RS.run(basket, False, only=set(near.vid))
