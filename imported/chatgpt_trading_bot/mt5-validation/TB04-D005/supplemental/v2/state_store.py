"""Restart-safe state + duplicate-order prevention for the TRZ risk engine (Search D, 2026-12-12). Paper/demo only.
- Every signal has an id: module|symbol|signal_bar_time (ISO). An id is acted on at most once, ever (persisted).
- State is written atomically (tmp file + os.replace) with a .bak copy of the previous good state.
- On start: load state (fallback to .bak if the main file is unreadable), then reconcile with broker positions
  (identified by magic number + comment = signal id). Any mismatch -> entries blocked until a human/operator clears it.
"""
import json, os, datetime as dt
from risk_engine import Account, Position, Limits
from exposure import finite,legs

def _ser_pos(p): d=p.__dict__.copy(); d['opened']=p.opened.isoformat(); return d
def _de_pos(d): d=d.copy(); d['opened']=dt.datetime.fromisoformat(d['opened']); return Position(**d)

def signal_id(module, symbol, bar_time): return f'{module}|{symbol}|{bar_time.isoformat()}'

class Store:
    def __init__(self, path): self.path=path; self.bak=path+'.bak'
    def save(self, acc, acted, last_bar):
        d=dict(version=3, exact_cents=acc.exact_cents, frozen=acc.frozen,positive_cents=acc.positive_cents,quick_cents=acc.quick_cents,boundary_unknown=acc.boundary_unknown, balance=acc.balance, day=str(acc.day) if acc.day else None, day_start_balance=acc.day_start_balance,
               open={k:_ser_pos(p) for k,p in acc.open.items()}, trading_days=sorted(str(x) for x in acc.trading_days),
               last_trade=acc.last_trade.isoformat() if acc.last_trade else None, closed=acc.closed, quick=acc.quick,
               halted=acc.halted, acted=sorted(acted), last_bar=last_bar)
        tmp=self.path+'.tmp'
        with open(tmp,'w') as f: json.dump(d,f,allow_nan=False); f.flush(); os.fsync(f.fileno())
        if os.path.exists(self.path): os.replace(self.path,self.bak)
        os.replace(tmp,self.path)
    def _read(self, p):
        with open(p) as f: d=json.load(f)
        keys=set("version exact_cents frozen positive_cents quick_cents boundary_unknown balance day day_start_balance open trading_days last_trade closed quick halted acted last_bar".split())
        if not isinstance(d,dict) or set(d)!=keys or d["version"]!=3: raise ValueError("unknown state")
        if not finite(d["balance"],d["day_start_balance"]): raise ValueError("invalid cash")
        if any(type(d[k])!=int or d[k]<0 for k in ("positive_cents","quick_cents","exact_cents","closed","quick")): raise ValueError("bad counts")
        if d["boundary_unknown"]!=bool(d["exact_cents"]) or d["quick_cents"]+d["exact_cents"]>d["positive_cents"] or d["quick"]>d["closed"] or type(d["boundary_unknown"])!=bool: raise ValueError("invalid totals")
        if not all(d[k] is None or isinstance(d[k],str) for k in ("frozen","halted")): raise ValueError("invalid flags")
        if not isinstance(d["acted"],list) or not all(isinstance(k,str) for k in d["acted"]) or not isinstance(d["last_bar"],dict): raise ValueError("bad signal state")
        if d["day"] is not None: dt.date.fromisoformat(d["day"])
        if d["last_trade"] is not None: dt.datetime.fromisoformat(d["last_trade"])
        for x in d["trading_days"]: dt.date.fromisoformat(x)
        for k,v in d["open"].items():
            if not finite(v["entry_fee"]) or v["entry_fee"]<0 or type(v["stop_pending"])!=bool: raise ValueError("invalid paper state")
            x=_de_pos(v)
            if x.id!=k or k not in d["acted"] or legs(x.symbol,x.side,0) is None: raise ValueError("bad identity")
            vals=(x.lots,x.entry,x.stop,x.value_per_point_per_lot)
            if not finite(*vals) or min(vals)<=0: raise ValueError("invalid position")
        return d
    def load(self, lim=None):
        """Returns (acc, acted:set, last_bar:dict, note). New account if no state exists."""
        d=None; note='fresh'
        for p,tag in ((self.path,'main'),(self.bak,'backup')):
            if os.path.exists(p):
                try: d=self._read(p); note=tag; break
                except Exception: note=f'{tag} unreadable'
        acc=Account(lim=lim or Limits())
        if d is None:
            if note!='fresh': acc.halted='state unreadable: entries blocked'
            return acc,set(),{},note
        for k in ("frozen","positive_cents","quick_cents","boundary_unknown","exact_cents"): setattr(acc,k,d[k])
        acc.balance=d['balance']; acc.day=dt.date.fromisoformat(d['day']) if d['day'] else None; acc.day_start_balance=d['day_start_balance']
        acc.open={k:_de_pos(v) for k,v in d['open'].items()}; acc.trading_days={dt.date.fromisoformat(x) for x in d['trading_days']}
        acc.last_trade=dt.datetime.fromisoformat(d['last_trade']) if d['last_trade'] else None; acc.closed=d['closed']; acc.quick=d['quick']; acc.halted=d['halted']
        if note=='backup': acc.halted=acc.halted or 'restored from backup: reconcile before trading'
        return acc,set(d['acted']),d['last_bar'],note

def reconcile(acc, broker_positions):
    """broker_positions: {signal_id: lots} for this EA's magic number. Returns list of mismatches; blocks entries if any."""
    mine={k:p.lots for k,p in acc.open.items()}; bad=[]
    for k in set(mine)|set(broker_positions):
        if k not in broker_positions: bad.append(f'{k}: in state, not at broker (closed while offline?)')
        elif k not in mine: bad.append(f'{k}: at broker, not in state (orphan)')
        elif not finite(mine[k],broker_positions[k]) or min(mine[k],broker_positions[k])<=0: bad.append('invalid volume')
        elif abs(mine[k]-broker_positions[k])>1e-9: bad.append(f'{k}: lots {mine[k]} vs broker {broker_positions[k]}')
    if bad: acc.halted='reconcile mismatch: '+'; '.join(bad)
    return bad

def try_enter(acc, acted, sid, t, entry, stop, vpp, prices, symbol, side, **kw):
    """Idempotent entry: refuses an id already acted on, or a second open position on the same symbol."""
    if sid in acted: return 0.0,'duplicate signal id'
    if any(p.symbol==symbol for p in acc.open.values()): return 0.0,'symbol already open'
    lots,why=acc.can_enter(t,entry,stop,vpp,prices,**kw)
    acted.add(sid)   # acted on = decided (taken or refused); a refused signal is never retried later at a worse price
    if lots: acc.on_open(Position(sid,symbol,side,lots,entry,stop,t,vpp),t)
    return lots,why

def entry_allowed_now(online, quote_age_s, bar_close, now, max_quote_age_s=300, max_late_min=60):
    """Mirror of EA 0.12 checks: no entry while disconnected, on a stale/missing quote, or for a signal too late after its
    bar close (e.g. after a restart). Returns (ok, reason, mark_acted)."""
    if not online: return False,'disconnected',False
    if not finite(quote_age_s) or quote_age_s<0 or now<bar_close: return False,'invalid clock',False
    if quote_age_s is None or quote_age_s>max_quote_age_s: return False,'stale quote',False
    if (now-bar_close).total_seconds()>max_late_min*60: return False,'signal too late',True
    return True,'ok',False
