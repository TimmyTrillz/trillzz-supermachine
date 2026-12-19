import sys, pfc_backtest as P
from pfc_backtest import *
zero = '--zero' in sys.argv
if zero:
    for k in P.SPECS: P.SPECS[k]=replace(P.SPECS[k],comm_per_lot_side=0.0,comm_pct_side=0.0)
def go(label, syms=('EURUSD','GBPUSD','USDJPY','XAUUSD'), a='2015-01-01', b='2025-01-01', **kw):
    out=[]
    for s in syms:
        inp=Inputs(phase=2, max_stop_pct=100, daily_stop_pct=100, dd_risk_mult=1.0, **kw)
        acc,_=run([s],inp,a,b,int(a[:4])-1,int(b[:4])-1 if b.endswith('01-01') else int(b[:4]))
        m=metrics(acc,a,b); out.append(f"{s}:PF{m['pf']} n{m['trades']} w{m['win_pct']}")
    print(label, ' | '.join(out), flush=True)
