"""Generate a separate test-only copy from the freshly built first candidate."""
from pathlib import Path
import sys, shutil
src,dst=map(Path,sys.argv[1:])
shutil.copytree(src,dst)
def edit(mod,a,b):
    f=dst/(mod+'.py')
    s=f.read_text()
    if s.count(a)!=1:raise ValueError(a)
    f.write_text(s.replace(a,b))
def risk(a,b):edit('risk_engine',a,b)
def state(a,b):edit('state_store',a,b)
risk('    def risk_usd(self)', '''    entry_fee: float=0.0
    stop_pending: bool=False
    def risk_usd(self)''')
risk('    boundary_unknown: bool=False','    boundary_unknown: bool=False\n    exact_cents: int=0')
risk('            q=prices.get(p.symbol)', '''            if p.stop_pending: return 0.0,'pending stop'
            q=prices.get(p.symbol)''')
risk('        self.roll(t); self.open[pos.id]=pos; self.last_trade=t','''        if pos.id in self.open or not finite(pos.entry_fee) or pos.entry_fee<0: raise ValueError('bad fill')
        self.roll(t); self.balance-=pos.entry_fee; self.open[pos.id]=pos; self.last_trade=t''')
risk('pnl=p.pnl(price)-costs; self.balance+=pnl;', 'pnl=p.pnl(price)-costs-p.entry_fee; self.balance+=pnl+p.entry_fee;')
risk('if secs==30 and cents: self.boundary_unknown=True','if secs==30 and cents: self.boundary_unknown=True; self.exact_cents+=cents')
risk('        elif self.positive_cents:', '        if self.positive_cents:')
state('version=2, frozen=', 'version=3, exact_cents=acc.exact_cents, frozen=')
state('version frozen positive_cents','version exact_cents frozen positive_cents')
state('d["version"]!=2','d["version"]!=3')
state('("positive_cents","quick_cents","closed","quick")','("positive_cents","quick_cents","exact_cents","closed","quick")')
state('if d["quick_cents"]>d["positive_cents"]','if d["boundary_unknown"]!=bool(d["exact_cents"]) or d["quick_cents"]+d["exact_cents"]>d["positive_cents"]')
state('("frozen","positive_cents","quick_cents","boundary_unknown")','("frozen","positive_cents","quick_cents","boundary_unknown","exact_cents")')
state('            x=_de_pos(v)','''            if not finite(v["entry_fee"]) or v["entry_fee"]<0 or type(v["stop_pending"])!=bool: raise ValueError("invalid paper state")
            x=_de_pos(v)''')
