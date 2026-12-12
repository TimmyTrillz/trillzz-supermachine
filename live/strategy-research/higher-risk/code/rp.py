"""Reprice B's FX batch with shared fx_costs v2 tier: python rp.py TIER SCRIPT [args...]. Writes to /home/claude/hr/rp_TIER/out/."""
import sys, os, runpy, numpy as np
H = '/home/claude/hr'; sys.path.insert(0, H); sys.path.insert(0, '/mnt/project-files/strategy-research/shared/costs')
tier, script = sys.argv[1], sys.argv[2]
import data, sim, families2, importlib
F = importlib.import_module(os.environ.get("FXC", "fx_costs"))   # FXC=fx_costs_v2_20261212 pins v2
_sim = families2.Ctx.sim
def _simsym(self, *a, **k):
    df = _sim(self, *a, **k); df['sym'] = self.sym; return df
families2.Ctx.sim = _simsym          # adds a sym column to trade lists (no effect on results)
if tier == 'orig': F.SPREAD['orig'] = {}
for s in list(data.TABLE_PIPS):
    if s in F.SPREAD[tier]: data.TABLE_PIPS[s] = F.SPREAD[tier][s]
_slip = sim.CostModel.slip; _fix = sim.CostModel.fixed_usd
def slip(self, stop):
    if self.sym in F.SPREAD[tier]: return (F.SLIP_SIDE[tier] + (F.STOP_EXTRA[tier] if stop else 0.0)) * data.pip(self.sym)
    return _slip(self, stop)
def fixed(self, price, spr):
    if self.sym in F.SPREAD[tier]: return np.full_like(price, F.COMM_USD_RT[tier] / 100.0)
    return _fix(self, price, spr)
sim.CostModel.slip = slip; sim.CostModel.fixed_usd = fixed
d = f'{H}/rp_{tier}'; os.makedirs(d + '/out', exist_ok=True); os.chdir(d)
import run_search; run_search.OUT = d + '/out/'
sys.argv = [script] + sys.argv[3:]
runpy.run_path(f'{H}/{script}', run_name='__main__')
