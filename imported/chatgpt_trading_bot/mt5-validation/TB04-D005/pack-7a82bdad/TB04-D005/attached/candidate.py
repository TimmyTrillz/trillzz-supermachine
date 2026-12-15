"""Build a throw-away copy of the pinned Python reference, offline only."""
import hashlib,sys
from pathlib import Path
source=Path(sys.argv[1])
out=Path(sys.argv[2])
out.mkdir(exist_ok=False)
for row in Path(__file__).with_name('inputs.sha256').read_text().splitlines():
    expected,path=row.split()
    name=Path(path).name
    if not name.endswith('.py'): continue
    raw=(source/name).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=expected: raise ValueError(name)
    (out/name).write_bytes(raw)
def change(file,a,b):
    p=out/(file+'.py')
    s=p.read_text()
    if s.count(a)!=1: raise ValueError(a)
    p.write_text(s.replace(a,b))
def risk(a,b):change('risk_engine',a,b)
def state(a,b):change('state_store',a,b)
def exposure(a,b):change('exposure',a,b)
exposure('from dataclasses import dataclass','''from dataclasses import dataclass
import math
# Research subset only. Use authorised, verified broker metadata for any future universe.
FX=frozenset("EUR GBP USD JPY CHF AUD NZD CAD".split())
def finite(*x):
    return all(type(n) in (int,float) and math.isfinite(n) for n in x)
''')
exposure('    s=symbol.upper()', '''    if not isinstance(symbol,str) or side not in (-1,1) or not finite(risk) or risk<0: return None
    s=symbol.upper()
    if s[:3] not in FX or s[3:] not in FX or s[:3]==s[3:]: return None''')
exposure('    if bid is None', '''    if not finite(bid,ask,pip,vpp,contract_size,lim.max_spread_pips) or pip<=0: return 'fail closed: invalid quote or specification'
    if not finite(commission_side): return 'fail closed: commission unknown'
    if bid is None''')
exposure('    if legs(symbol,side,risk) is None:', '''    if not finite(price,vpp,lots,open_notional_usd,risk,lim.max_ccy_risk,lim.max_notional_usd) or min(price,vpp,lots,risk)<=0 or open_notional_usd<0: return 'fail closed: invalid exposure'
    open_positions=list(open_positions)
    if any(legs(s,d,r) is None for s,d,r in open_positions): return 'fail closed: unrecognised existing leg'
    if not isinstance(symbol,str): return 'fail closed: invalid symbol'
    symbol=symbol.upper()
    open_positions=[(s.upper(),d,r) for s,d,r in open_positions]
    if legs(symbol,side,risk) is None:''')
risk('Quick Strike (closed < 30 s) must stay < 30% of trades','Quick Strike profit share measured per cycle')
risk('import datetime as dt, math','import datetime as dt, math\nfrom exposure import finite')
risk('    def roll(self, t):','''    # One Account per cycle. Do not infer cycle boundaries from server midnight.
    positive_cents: int=0
    quick_cents: int=0
    boundary_unknown: bool=False

    def roll(self, t):''')
risk('        risk=risk or self.lim.risk_per_trade; L=self.lim','''        L=self.lim
        if risk is None: risk=L.risk_per_trade
        if (not finite(entry,stop,vpp,risk,min_lot,lot_step,max_lot,L.commission_side,L.slip_price,L.stop_slip_price)
            or min(entry,stop,vpp,risk,min_lot,lot_step)<=0 or max_lot<min_lot or entry==stop
            or min(L.commission_side,L.slip_price,L.stop_slip_price)<0): return 0.0,'invalid sizing inputs' ''')
risk('        h=t.hour; wd=t.weekday()', '''        if self.frozen: return 0.0,'frozen'
        if not finite(self.balance,self.day_start_balance): return 0.0,'invalid account'
        for p in self.open.values():
            q=prices.get(p.symbol)
            if not finite(q,p.lots,p.value_per_point_per_lot) or min(q,p.lots,p.value_per_point_per_lot)<=0: return 0.0,'missing mark'
            if p.side*(q-p.stop)<=0: return 0.0,'stop unresolved'
        eq=self.equity(prices)
        if not finite(eq) or self.day_start_balance-eq>=L.daily-L.kill_buffer or eq<=L.floor+L.kill_buffer/2: return 0.0,'equity guard'
        h=t.hour; wd=t.weekday()''')
risk('        if (t-p.opened).total_seconds()<30: self.quick+=1','''        secs=(t-p.opened).total_seconds()
        cents=max(0,round(pnl*100))
        self.positive_cents+=cents
        if secs<0: self.halted='negative duration'
        if secs==30 and cents: self.boundary_unknown=True
        if secs<30:
            self.quick+=1
            self.quick_cents+=cents''')
risk("        if self.closed and self.quick/self.closed>=0.25: acts.append('QUICK_STRIKE_WARNING')",'''        if self.boundary_unknown:
            acts.append('QUICK_STRIKE_REVIEW')
        elif self.positive_cents:
            if 5*self.quick_cents>=self.positive_cents: acts.append('QUICK_STRIKE_WARNING')
            if 10*self.quick_cents>=3*self.positive_cents: acts.append('QUICK_STRIKE_THRESHOLD')''')
state('from risk_engine import Account, Position, Limits','from risk_engine import Account, Position, Limits\nfrom exposure import finite,legs')
state('d=dict(version=1,','''d=dict(version=2, frozen=acc.frozen,positive_cents=acc.positive_cents,quick_cents=acc.quick_cents,boundary_unknown=acc.boundary_unknown,''')
state('json.dump(d,f)','json.dump(d,f,allow_nan=False)')
state('        with open(p) as f: return json.load(f)','''        with open(p) as f: d=json.load(f)
        keys=set("version frozen positive_cents quick_cents boundary_unknown balance day day_start_balance open trading_days last_trade closed quick halted acted last_bar".split())
        if not isinstance(d,dict) or set(d)!=keys or d["version"]!=2: raise ValueError("unknown state")
        if not finite(d["balance"],d["day_start_balance"]): raise ValueError("invalid cash")
        if any(type(d[k])!=int or d[k]<0 for k in ("positive_cents","quick_cents","closed","quick")): raise ValueError("bad counts")
        if d["quick_cents"]>d["positive_cents"] or d["quick"]>d["closed"] or type(d["boundary_unknown"])!=bool: raise ValueError("invalid totals")
        if not all(d[k] is None or isinstance(d[k],str) for k in ("frozen","halted")): raise ValueError("invalid flags")
        if not isinstance(d["acted"],list) or not all(isinstance(k,str) for k in d["acted"]) or not isinstance(d["last_bar"],dict): raise ValueError("bad signal state")
        if d["day"] is not None: dt.date.fromisoformat(d["day"])
        if d["last_trade"] is not None: dt.datetime.fromisoformat(d["last_trade"])
        for x in d["trading_days"]: dt.date.fromisoformat(x)
        for k,v in d["open"].items():
            x=_de_pos(v)
            if x.id!=k or k not in d["acted"] or legs(x.symbol,x.side,0) is None: raise ValueError("bad identity")
            vals=(x.lots,x.entry,x.stop,x.value_per_point_per_lot)
            if not finite(*vals) or min(vals)<=0: raise ValueError("invalid position")
        return d''')
state("        acc.balance=d['balance'];",'''        for k in ("frozen","positive_cents","quick_cents","boundary_unknown"): setattr(acc,k,d[k])
        acc.balance=d['balance'];''')
state('        elif abs(mine[k]-broker_positions[k])>1e-9:',"""        elif not finite(mine[k],broker_positions[k]) or min(mine[k],broker_positions[k])<=0: bad.append('invalid volume')
        elif abs(mine[k]-broker_positions[k])>1e-9:""")
state('    if quote_age_s is None',"""    if not finite(quote_age_s) or quote_age_s<0 or now<bar_close: return False,'invalid clock',False
    if quote_age_s is None""")
