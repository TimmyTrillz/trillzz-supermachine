"""Single-process synthetic fixture. No broker, terminal, network or account access."""
from math import isfinite
from risk_engine import Position
class Paper:
    def __init__(self,store):
        self.store=store
        self.a,self.acted,self.bars,self.note=store.load()
        self.failed=False
    def persist(self):
        try:
            self.store.save(self.a,self.acted,self.bars)
        except Exception:
            self.failed=True
            self.a.halted='paper storage failure'
            return False
        return True
    def scripted(self,key,side,t):
        # Artificial pre-sized fixture only. Never substitute this for order admission.
        if self.failed or self.a.halted or self.a.frozen or self.a.open or key in self.acted or side not in (1,-1):return False
        self.acted.add(key)
        if not self.persist():return False
        p=Position(key,'EURUSD',side,0.1,1.1,1.099 if side>0 else 1.101,t,100000,entry_fee=0.70)
        self.a.on_open(p,t)
        return self.persist()
    def tick(self,key,t,bid,ask,online=True,fresh=True,executable=True):
        p=self.a.open.get(key)
        if p is None or t<p.opened or not online or not fresh:return None
        if not all(type(x) in (int,float) and isfinite(x) and x>0 for x in (bid,ask)) or ask<bid:return None
        mark=bid if p.side==1 else ask
        if not p.stop_pending and p.side*(mark-p.stop)>0:return None
        p.stop_pending=True
        if not executable:
            self.persist()
            return None
        # A protective exit does not consult the discretionary timer.
        px=round(mark-p.side*0.00003,5)
        net=self.a.on_close(key,px,t,costs=0.70)
        self.persist()
        return px,round(net,2)
