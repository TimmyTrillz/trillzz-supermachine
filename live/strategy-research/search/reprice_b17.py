"""Re-run batch 17 (weekly FX carry/momentum/value composites) with shared fx_costs tiers patched into core.SPEC.
Keeps lane A's extra rollover/week-open spread floor (+2 x table spread at entry). Output LEDGER_BATCH17_REPRICE_<tier>.csv."""
import sys
sys.path.insert(0,'/mnt/project-files/strategy-research/shared/costs'); import fx_costs as F, core
tier=sys.argv[1]
for s,sp in core.SPEC.items():
    if s in F.SPREAD[tier]:
        p=F.pip(s); sp['tab']=F.SPREAD[tier][s]*p; sp['slip']=F.SLIP_SIDE[tier]*p; sp['sx']=F.STOP_EXTRA[tier]*p
        if sp['com'] is not None: sp['com']=F.comm_pips(s,tier)*p
src=open('/mnt/project-files/strategy-research/search/search_b17.py').read()
src=src.replace("LEDGER_BATCH17_FX_XS.csv",f"LEDGER_BATCH17_REPRICE_{tier}.csv").replace("/tmp/b17_trades.pkl",f"/tmp/b17_trades_{tier}.pkl")
src=src.replace("pd.set_option('display.width',250); print(L.round(3).to_string())","")
exec(compile(src,'search_b17_reprice','exec'))
