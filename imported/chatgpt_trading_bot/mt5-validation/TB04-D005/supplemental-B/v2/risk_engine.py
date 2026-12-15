"""Central risk engine for a FundedNext Stellar Lite $5K bot: reference implementation (Python), to be ported to MQL5.
Paper/demo use only. It places no orders; the strategy layer asks it before each entry and it answers allow/size/reason,
and it tells the strategy layer when to flatten (kill switch) or when a keep-alive trade is due.

Firm rules (help.fundednext.com 17253939, 2026-12-12): daily loss <= $200 (4% of initial) from the server-day start,
realized + floating, net; static floor $4,600 on balance and equity; >= 2 trading days per phase (non-zero P&L);
60 days without a trade deactivates; Quick Strike profit share measured per cycle; funded: max 3% risk open.
Internal limits are stricter (buffers) so the bot stops before the firm does.
"""
from dataclasses import dataclass, field
import datetime as dt, math
from exposure import finite

def server_day(t_utc, offset_hours=None):
    """MT5 server day (UTC+2 winter / UTC+3 US-DST summer, the MetaQuotes convention; FundedNext should be checked)."""
    if offset_hours is None:
        y=t_utc.year
        mar=dt.datetime(y,3,8)+dt.timedelta(days=(6-dt.datetime(y,3,8).weekday())%7)   # 2nd Sunday March
        nov=dt.datetime(y,11,1)+dt.timedelta(days=(6-dt.datetime(y,11,1).weekday())%7)  # 1st Sunday Nov
        offset_hours=3 if mar+dt.timedelta(hours=7)<=t_utc<nov+dt.timedelta(hours=6) else 2
    return (t_utc+dt.timedelta(hours=offset_hours)).date()

@dataclass
class Limits:
    initial: float=5000.0; floor: float=4600.0; daily: float=200.0
    floor_buffer: float=50.0        # stop new risk this far above the floor
    daily_buffer: float=40.0        # new entries only if worst-case day loss stays <= daily - buffer
    kill_buffer: float=20.0         # flatten everything if today's loss reaches daily - kill_buffer
    risk_per_trade: float=25.0; max_open: int=2; max_open_risk: float=75.0
    min_hold_s: int=60              # Quick Strike: never close a trade inside 30 s; we use 60 s
    keepalive_days: int=50          # place a minimum trade if no trade for this many days (rule: 60)
    no_entry_utc_hours: tuple=(20,21,22,23,0)   # rollover window (spread artefacts)
    week_open_block_h: int=4        # no entries in the first 4 h of the week
    friday_cutoff_utc: int=19       # no new entries after Friday 19:00 UTC
    commission_side: float=7.0      # $ per lot per side (D 0.13: included in sizing)
    slip_price: float=0.00003       # entry slippage in price units (0.3 pip EURUSD)
    stop_slip_price: float=0.00005  # extra loss past the stop (gap/tick)
    min_risk: float=10.0            # below this room above floor+buffer the account is frozen

@dataclass
class Position:
    id: str; symbol: str; side: int; lots: float; entry: float; stop: float; opened: dt.datetime
    value_per_point_per_lot: float  # $ per 1.0 price move per 1 lot
    entry_fee: float=0.0
    stop_pending: bool=False
    def risk_usd(self): return abs(self.entry-self.stop)*self.value_per_point_per_lot*self.lots
    def pnl(self, price): return self.side*(price-self.entry)*self.value_per_point_per_lot*self.lots

@dataclass
class Account:
    lim: Limits=field(default_factory=Limits)
    balance: float=5000.0; day: object=None; day_start_balance: float=5000.0
    open: dict=field(default_factory=dict); trading_days: set=field(default_factory=set)
    last_trade: dt.datetime=None; closed: int=0; quick: int=0; halted: str=None; frozen: str=None

    # One Account per cycle. Do not infer cycle boundaries from server midnight.
    positive_cents: int=0
    quick_cents: int=0
    boundary_unknown: bool=False
    exact_cents: int=0

    def roll(self, t):
        d=server_day(t)
        if d!=self.day: self.day=d; self.day_start_balance=max(self.balance, self.day_start_balance if self.day is None else self.balance)
    def equity(self, prices): return self.balance+sum(p.pnl(prices[p.symbol]) for p in self.open.values())
    def day_loss(self, prices): return self.day_start_balance-self.equity(prices)

    def size(self, entry, stop, vpp, min_lot=0.01, lot_step=0.01, max_lot=100.0, risk=None):
        L=self.lim
        if risk is None: risk=L.risk_per_trade
        if (not finite(entry,stop,vpp,risk,min_lot,lot_step,max_lot,L.commission_side,L.slip_price,L.stop_slip_price)
            or min(entry,stop,vpp,risk,min_lot,lot_step)<=0 or max_lot<min_lot or entry==stop
            or min(L.commission_side,L.slip_price,L.stop_slip_price)<0): return 0.0,'invalid sizing inputs' 
        per_lot=(abs(entry-stop)+L.slip_price+L.stop_slip_price)*vpp+2*L.commission_side   # D 0.13: costs included
        if per_lot<=0: return 0.0, 'zero stop distance'
        lots=math.floor(risk/per_lot/lot_step+1e-9)*lot_step
        if lots<min_lot: return 0.0, f'min lot risks ${min_lot*per_lot:.2f} > ${risk:.2f}'
        return min(lots,max_lot), 'ok'

    def can_enter(self, t, entry, stop, vpp, prices, **kw):
        """Returns (lots, reason). lots == 0 means do not trade."""
        self.roll(t); L=self.lim
        if self.halted: return 0.0, f'halted: {self.halted}'
        if self.frozen: return 0.0,'frozen'
        if not finite(self.balance,self.day_start_balance): return 0.0,'invalid account'
        for p in self.open.values():
            if p.stop_pending: return 0.0,'pending stop'
            q=prices.get(p.symbol)
            if not finite(q,p.lots,p.value_per_point_per_lot) or min(q,p.lots,p.value_per_point_per_lot)<=0: return 0.0,'missing mark'
            if p.side*(q-p.stop)<=0: return 0.0,'stop unresolved'
        eq=self.equity(prices)
        if not finite(eq) or self.day_start_balance-eq>=L.daily-L.kill_buffer or eq<=L.floor+L.kill_buffer/2: return 0.0,'equity guard'
        h=t.hour; wd=t.weekday()
        if h in L.no_entry_utc_hours: return 0.0,'rollover window'
        if (wd==6) or (wd==0 and h<L.week_open_block_h+ (0 if wd else 0) and h<4): return 0.0,'week-open block'
        if wd==4 and h>=L.friday_cutoff_utc: return 0.0,'Friday cutoff'
        if wd==5: return 0.0,'weekend'
        if len(self.open)>=L.max_open: return 0.0,'max open positions'
        lots,why=self.size(entry,stop,vpp,**kw)
        if not lots: return 0.0, why
        new_risk=kw.get('risk') or L.risk_per_trade
        worst_open=sum(max(0.0,-p.pnl(p.stop)) for p in self.open.values())   # loss if every open trade hits its stop from entry
        float_now=sum(p.pnl(prices[p.symbol]) for p in self.open.values())
        if worst_open+new_risk>L.max_open_risk: return 0.0,'max open risk'
        # worst case today: realized today + loss of all open trades to stop + new trade to stop
        realized_today=self.day_start_balance-self.balance
        if realized_today+worst_open+new_risk>L.daily-L.daily_buffer: return 0.0,'daily loss guard'
        room=self.balance-worst_open-(L.floor+L.floor_buffer)
        if new_risk>room:
            if room>=L.min_risk:
                k={**kw,'risk':room}; lots,why=self.size(entry,stop,vpp,**k)
                return (lots,'ok (shrunk to floor room)') if lots else (0.0,why)
            if not self.open: self.frozen=f'balance {self.balance:.2f} leaves ${room:.2f} above floor+buffer'
            return 0.0,'floor guard'
        return lots,'ok'

    def on_open(self, pos, t):
        if pos.id in self.open or not finite(pos.entry_fee) or pos.entry_fee<0: raise ValueError('bad fill')
        self.roll(t); self.balance-=pos.entry_fee; self.open[pos.id]=pos; self.last_trade=t
    def can_close(self, pid, t):
        p=self.open[pid]; return (t-p.opened).total_seconds()>=self.lim.min_hold_s
    def on_close(self, pid, price, t, costs=0.0):
        self.roll(t); p=self.open.pop(pid); pnl=p.pnl(price)-costs-p.entry_fee; self.balance+=pnl+p.entry_fee; self.closed+=1; self.last_trade=t
        secs=(t-p.opened).total_seconds()
        cents=max(0,round(pnl*100))
        self.positive_cents+=cents
        if secs<0: self.halted='negative duration'
        if secs==30 and cents: self.boundary_unknown=True; self.exact_cents+=cents
        if secs<30:
            self.quick+=1
            self.quick_cents+=cents
        if abs(pnl)>1e-9: self.trading_days.add(server_day(t))
        if self.balance<self.lim.floor: self.halted='floor breached'
        if self.frozen and self.balance-(self.lim.floor+self.lim.floor_buffer)>=self.lim.min_risk: self.frozen=None
        return pnl
    def check(self, t, prices):
        """Call on every tick/bar. Returns list of actions: 'FLATTEN_ALL', 'KEEPALIVE_DUE'."""
        self.roll(t); L=self.lim; acts=[]
        if self.open and (self.day_loss(prices)>=L.daily-L.kill_buffer or self.equity(prices)<=L.floor+L.kill_buffer/2):
            acts.append('FLATTEN_ALL')
        if self.last_trade and (t-self.last_trade).days>=L.keepalive_days and not self.halted: acts.append('KEEPALIVE_DUE')
        if self.boundary_unknown:
            acts.append('QUICK_STRIKE_REVIEW')
        if self.positive_cents:
            if 5*self.quick_cents>=self.positive_cents: acts.append('QUICK_STRIKE_WARNING')
            if 10*self.quick_cents>=3*self.positive_cents: acts.append('QUICK_STRIKE_THRESHOLD')
        return acts
