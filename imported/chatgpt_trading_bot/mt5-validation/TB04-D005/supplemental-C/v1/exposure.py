"""Account-wide and correlated-currency exposure + fail-closed input checks (Search D, TB-EXEC-004). Mirrors EA v0.14.
Currency accounting: an FX position long BBBQQQ with stop risk r adds +r to BBB and -r to QQQ (short: the reverse).
Two longs EURUSD and GBPUSD = -2r USD: one USD bet, so it is capped by max_ccy_risk."""
from dataclasses import dataclass
import math
# Research subset only. Use authorised, verified broker metadata for any future universe.
FX=frozenset("EUR GBP USD JPY CHF AUD NZD CAD".split())
def finite(*x):
    return all(type(n) in (int,float) and math.isfinite(n) for n in x)


@dataclass
class ExposureLimits:
    max_ccy_risk: float=75.0        # |net $ stop-risk per currency| (2 trades at $37.50 in the same currency direction)
    max_notional_usd: float=50000.0 # gross notional across all positions (10x on $5k; FundedNext allows more)
    max_spread_pips: float=3.0      # fail closed above this live spread
    max_symbol_positions: int=1

def legs(symbol, side, risk):
    if not isinstance(symbol,str) or side not in (-1,1) or not finite(risk) or risk<0: return None
    s=symbol.upper()
    if s[:3] not in FX or s[3:] not in FX or s[:3]==s[3:]: return None
    if len(s)!=6 or not s.isalpha(): return None
    return {s[:3]: side*risk, s[3:]: -side*risk}

def ccy_exposure(positions):
    """positions: iterable of (symbol, side, risk_usd). Returns {ccy: net risk}."""
    out={}
    for sym,side,r in positions:
        lg=legs(sym,side,r)
        if lg is None: continue
        for c,v in lg.items(): out[c]=out.get(c,0.0)+v
    return out

def fail_closed(bid, ask, pip, vpp, commission_side, contract_size, lim):
    """Return a reason string if any cost/conversion input is missing or implausible, else None."""
    if not finite(bid,ask,pip,vpp,contract_size,lim.max_spread_pips) or pip<=0: return 'fail closed: invalid quote or specification'
    if not finite(commission_side): return 'fail closed: commission unknown'
    if bid is None or ask is None or bid<=0 or ask<=0: return 'fail closed: no quote'
    if ask<bid: return 'fail closed: crossed quote'
    if vpp is None or vpp<=0: return 'fail closed: no pip-value conversion'
    if contract_size is None or contract_size<=0: return 'fail closed: no contract size'
    if commission_side is None or commission_side<0: return 'fail closed: commission unknown'
    if (ask-bid)/pip>lim.max_spread_pips: return f'fail closed: spread {(ask-bid)/pip:.1f} pips > {lim.max_spread_pips}'
    return None

def exposure_check(open_positions, symbol, side, risk, price, vpp, lots, open_notional_usd, lim):
    """open_positions: list of (symbol, side, risk). Returns reason or None."""
    if not finite(price,vpp,lots,open_notional_usd,risk,lim.max_ccy_risk,lim.max_notional_usd) or min(price,vpp,lots,risk)<=0 or open_notional_usd<0: return 'fail closed: invalid exposure'
    open_positions=list(open_positions)
    if any(legs(s,d,r) is None for s,d,r in open_positions): return 'fail closed: unrecognised existing leg'
    if not isinstance(symbol,str): return 'fail closed: invalid symbol'
    symbol=symbol.upper()
    open_positions=[(s.upper(),d,r) for s,d,r in open_positions]
    if legs(symbol,side,risk) is None: return 'fail closed: not an FX pair (currency accounting unavailable)'
    if sum(1 for s,_,_ in open_positions if s==symbol)>=lim.max_symbol_positions: return 'symbol already open'
    ex=ccy_exposure(list(open_positions)+[(symbol,side,risk)])
    for c in (symbol[:3],symbol[3:]):
        if abs(ex.get(c,0.0))>lim.max_ccy_risk+1e-9: return f'currency exposure {c} {ex[c]:+.2f} > {lim.max_ccy_risk}'
    if open_notional_usd+lots*price*vpp>lim.max_notional_usd: return 'max notional'
    return None
