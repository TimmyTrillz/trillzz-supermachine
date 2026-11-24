"""Three preregistered AUDUSD tick ideas, same execution/cost/risk harness.

Uses the ONE KNOWN development tape from 2026-11-23 MetaQuotes-Demo only.
Its full-day result cannot be out-of-sample alpha evidence. Do not optimize
parameters from its outcomes or access protected older periods to rescue it.
No broker/MT5 API, no orders, no future indicators, no funded deployment.
"""
import argparse
from bisect import bisect_left
from collections import Counter
import csv
from dataclasses import dataclass
from decimal import Decimal as D, InvalidOperation
from hashlib import sha256
import json
from pathlib import Path
from statistics import median

SOURCE_HASH = "170539b7a5028daa3e37f8db6fd8541cb42c7ca8e03073a97daead01b73d0900"
DAY_START_MS = 1795392000000  # frozen 2026-11-23 server epoch; actual UTC mapping not verified
DAY_END_MS = DAY_START_MS + 86400000
EXPECTED_TICKS = 261385
HEADER = ["time_ms","bid","ask","bid_update","ask_update","available"]
PIP = D(".0001")
UNIT = D("1000")
FEE_USD = D(".14")
STOP_PIPS = D("40")
RESERVE_GAP_PIPS = D("20")
SPREAD_GATE_PIPS = D(".8")
ENTRY_DELAY_MS = 1000
ENTRY_WAIT_MS = 10000
FILL_SLIPS = (D(0),D(1),D(2))
GRID = D(".0010")  # 10 AUDUSD pips
REGIME_ANTI = D("-.35")
MAX_NOTIONAL = D("1000")
MAX_RISK = D("12.50")
MAX_DAILY_LOSS = D("50")
EQUITY_FLOOR = D("4850")


@dataclass(frozen=True)
class Tick:
    t: int
    bid: D
    ask: D

    @property
    def mid(self):
        return (self.bid+self.ask)/2

    @property
    def spread(self):
        return (self.ask-self.bid)/PIP


@dataclass
class Bar:
    index: int
    op: D
    hi: D
    lo: D
    close: D
    count: int
    spread: D


@dataclass(frozen=True)
class Signal:
    mechanism: str
    at_ms: int
    direction: int
    hold_minutes: int


def source_sha(path):
    h=sha256()
    with Path(path).open("rb") as f:
        for c in iter(lambda:f.read(1024*1024), b""):
            h.update(c)
    return h.hexdigest()


def load_ticks(path, *, expected_sha=SOURCE_HASH, expected_count=EXPECTED_TICKS):
    path=Path(path)
    if source_sha(path).lower()!=expected_sha.lower():
        raise ValueError("private source SHA256 mismatch; reject substituted data")
    rows=[]
    old=None
    with path.open(newline="",encoding="utf-8-sig") as f:
        rd=csv.DictReader(f,delimiter=";")
        if rd.fieldnames!=HEADER:
            raise ValueError("native tick tape header mismatch")
        for n,row in enumerate(rd,2):
            if None in row or any(v is None or not v.strip() for v in row.values()):
                raise ValueError(f"invalid row {n}")
            try:
                raw=row["time_ms"]
                if raw!=str(int(raw)):
                    raise ValueError()
                t=int(raw); b=D(row["bid"]); a=D(row["ask"])
                flags=[int(row[k]) for k in HEADER[3:]]
            except (InvalidOperation,ValueError,TypeError,KeyError):
                raise ValueError(f"invalid numeric row {n}") from None
            if not DAY_START_MS<=t<DAY_END_MS:
                raise ValueError(f"out of registered development date at row {n}")
            if old is not None and t<old:
                raise ValueError(f"backwards timestamp at row {n}")
            if not (b.is_finite() and a.is_finite() and b>0 and a>b
                    and all(x in (0,1) for x in flags) and flags[2]==1):
                raise ValueError(f"invalid quote/flags row {n}")
            rows.append(Tick(t,b,a))
            old=t
    if len(rows)!=expected_count:
        raise ValueError(f"count mismatch {len(rows)} vs {expected_count}")
    return rows


def minute_bars(ticks):
    buckets={}
    for q in ticks:
        k=(q.t-DAY_START_MS)//60000
        m=q.mid
        if k not in buckets:
            buckets[k]=Bar(k,m,m,m,m,1,q.spread)
        else:
            a=buckets[k]
            a.hi=max(a.hi,m);a.lo=min(a.lo,m)
            a.close=m;a.count+=1;a.spread=q.spread
    return buckets


def discover(bars):
    """All signals computed ONLY from complete prior minute bars."""
    sigs=[]
    seen=Counter()
    for k in sorted(bars):
        b=bars[k]
        prev=bars.get(k-1)
        if prev is None or b.spread>SPREAD_GATE_PIPS:
            continue
        decision=DAY_START_MS+(k+1)*60000
        if decision+16*60000>=DAY_END_MS:
            continue
        # A: price exceeds predetermined 10-pip barrier and closes BACK inside
        # the previous side by >=1 pip, not a 20-day/D1 breakout.
        upper=(b.hi//GRID)*GRID
        lower=((b.lo//GRID)+1)*GRID
        fail_up=b.hi>=upper+PIP and b.close<=upper-PIP and prev.close<upper
        fail_down=b.lo<=lower-PIP and b.close>=lower+PIP and prev.close>lower
        if fail_up!=fail_down and b.spread<=D(".6"):
            sigs.append(Signal("barrier_failed_acceptance",decision,-1 if fail_up else 1,15))
            seen["barrier_failed_acceptance"]+=1
        # B: negative one-minute return autocorrelation, as a short-horizon
        # variance-ratio / microstructure noise check rather than old pressure.
        indices=list(range(k-12,k+1))
        if all(j in bars for j in indices):
            returns=[bars[j].close-bars[j-1].close for j in range(k-11,k+1)]
            denominator=sum((x*x for x in returns),D(0))
            signed=sum((returns[i]*returns[i-1] for i in range(1,len(returns))),D(0))
            last=returns[-1]
            if denominator>0 and signed/denominator<=REGIME_ANTI and abs(last)>=PIP:
                sigs.append(Signal("anti_persistence_regime",decision,-1 if last>0 else 1,5))
                seen["anti_persistence_regime"]+=1
        # C: quote ARRIVAL INTENSITY jump, not signed Bid/Ask change pressure.
        # n=number of observed callbacks, NOT volume. Fixed intensity ratio 3x.
        if all(j in bars for j in range(k-10,k)):
            baseline=D(str(median([bars[j].count for j in range(k-10,k)])))
            drift=b.close-prev.close
            if (baseline>0 and D(b.count)>=baseline*3
                    and abs(drift)>=2*PIP and b.spread<=D(".6")):
                sigs.append(Signal("quote_arrival_acceleration",decision,1 if drift>0 else -1,15))
                seen["quote_arrival_acceleration"]+=1
    return sigs,dict(seen)


def fill_price(q, direction, slip):
    if direction==1:
        return q.ask+slip*PIP
    return q.bid-slip*PIP


def liquidation_price(q,direction,slip):
    if direction==1:
        return q.bid-slip*PIP
    return q.ask+slip*PIP


def evaluate(ticks, sigs, mechanism, slip, *, reverse=False):
    """One virtual position/account per candidate & friction scenario.

    Entry at first actual tick >= signal +1 sec, <= signal +10 sec.
    40 pip hard stop checked on EVERY subsequent real tick, fill at adverse
    actual executable quote, not presumed stop price. Exit at first tick on/after
    5/15-min hold or stop, if available; unresolved means NO fabricated P/L.
    """
    times=[q.t for q in ticks]
    chosen=sorted((s for s in sigs if s.mechanism==mechanism),key=lambda s:s.at_ms)
    rejected=Counter()
    trades=[]
    equity=D(5000);peak=equity;drawdown=D(0);daily_loss=D(0)
    risk_halt=False
    open_until=DAY_START_MS
    seen_signals=0
    risk_reserve=(STOP_PIPS+RESERVE_GAP_PIPS+slip*2+D("1.4"))*D(".10")
    if risk_reserve>MAX_RISK:
        raise ValueError("stress reservation above $12.50 cap")
    for s in chosen:
        seen_signals+=1
        if risk_halt:
            rejected["risk_halt"]+=1;continue
        if s.at_ms<open_until:
            rejected["overlap"]+=1;continue
        i=bisect_left(times,s.at_ms+ENTRY_DELAY_MS)
        if i>=len(ticks) or ticks[i].t>s.at_ms+ENTRY_WAIT_MS:
            rejected["no_delayed_entry"]+=1;continue
        enter=ticks[i]
        if enter.spread>SPREAD_GATE_PIPS:
            rejected["spread_gate"]+=1;continue
        side=-s.direction if reverse else s.direction
        p0=fill_price(enter,side,slip)
        if max(enter.ask+slip*PIP,enter.bid)*UNIT>MAX_NOTIONAL:
            rejected["notional"]+=1;continue
        trade_cap=min(MAX_RISK,equity*D(".0025"),MAX_DAILY_LOSS-daily_loss,equity-EQUITY_FLOOR)
        if risk_reserve>trade_cap:
            risk_halt=True;rejected["reserve_halt"]+=1;continue
        stop=p0-side*STOP_PIPS*PIP
        expiry=enter.t+s.hold_minutes*60000
        if expiry>=DAY_END_MS:
            rejected["expiry_beyond_day"]+=1;continue
        reason=None
        settle=None
        for k in range(i+1,len(ticks)):
            tick=ticks[k]
            close_side=liquidation_price(tick,side,slip)
            pnl=(close_side-p0)*side*UNIT-FEE_USD
            mark_loss=max(D(0),-pnl)
            if daily_loss+mark_loss>MAX_DAILY_LOSS or equity+pnl<EQUITY_FLOOR:
                risk_halt=True
                rejected["floating_risk_limit_observed"]+=1
            hit=side*(close_side-stop)<=0
            timed=tick.t>=expiry
            if hit or timed:
                reason="stop" if hit else "time"
                settle=(tick,pnl)
                break
            if tick.t>=DAY_END_MS-1:
                break
        if settle is None:
            risk_halt=True
            rejected["unresolved_exposure"]+=1
            open_until=DAY_END_MS
            break
        end,pnl=settle
        open_until=end.t
        equity+=pnl
        daily_loss+=max(D(0),-pnl)
        peak=max(peak,equity)
        drawdown=max(drawdown,peak-equity)
        if pnl< -risk_reserve or pnl< -trade_cap or daily_loss>MAX_DAILY_LOSS or equity<EQUITY_FLOOR:
            risk_halt=True
            rejected["risk_overrun"]+=1
        trades.append({"signal_ms":s.at_ms,"entry_ms":enter.t,"exit_ms":end.t,
                       "direction":side,"reason":reason,"pnl_usd":str(pnl),
                       "entry_spread_pips":str(enter.spread)})
    wins=[D(t["pnl_usd"]) for t in trades if D(t["pnl_usd"])>0]
    losses=[-D(t["pnl_usd"]) for t in trades if D(t["pnl_usd"])<0]
    net=sum(wins,D(0))-sum(losses,D(0))
    n=len(trades)
    return {
        "hypothesis":mechanism, "control":"reverse_direction" if reverse else "original",
        "slippage_pips_each_side":str(slip),
        "signals_seen":seen_signals,
        "eligible_settled_trades":n,
        "wins":len(wins),"losses":len(losses),
        "win_rate":str(D(len(wins))/n) if n else None,
        "net_usd":str(net),
        "mean_usd_per_trade":str(net/n) if n else None,
        "profit_factor":str(sum(wins,D(0))/sum(losses,D(0))) if losses else None,
        "max_realized_drawdown_usd":str(drawdown),
        "ending_virtual_equity_usd":str(equity),
        "risk_halted":risk_halt,
        "rejected":dict(rejected),
        "close_reasons":dict(Counter(t["reason"] for t in trades)),
        "roundtrip_fee_usd":str(FEE_USD),
        "stressed_pretrade_reserve_usd":str(risk_reserve),
        "first_five_development_trades":trades[:5],
    }


def batch(ticks):
    bars=minute_bars(ticks)
    signals,counts=discover(bars)
    names=("barrier_failed_acceptance","anti_persistence_regime","quote_arrival_acceleration")
    output=[evaluate(ticks,signals,name,slip,reverse=rev)
            for name in names for slip in FILL_SLIPS for rev in (False,True)]
    return {
        "status":"ONE_DAY_DEVELOPMENT_ONLY_NO_ALPHA",
        "source":"owner_private_2026_11_23_MetaQuotes_Demo_AUDUSD_tape",
        "source_sha256_expected":SOURCE_HASH,
        "source_clock_utc_verified":False,
        "raw_tick_count":len(ticks),
        "completed_minute_buckets":len(bars),
        "registered_hypothesis_counts":{name:counts.get(name,0) for name in names},
        "risk_model":"0.01 lot, $1000 notional, $12.50/0.25pct risk, $50 daily, $4850 floor, stop 40pip + gap reserve, one position per INDEPENDENT candidate account, no funded orders",
        "nonindependent_results_are_not_a_portfolio":True,
        "slippage_scenarios_not_separate_hypotheses":True,
        "data_day_count":1,
        "positive_oos_expectancy_validated":False,
        "funded_deployment":"NO_GO",
        "runs":output,
    }


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--callbacks",type=Path,required=True)
    p.add_argument("--expected-source-sha256",default=SOURCE_HASH)
    a=p.parse_args()
    if a.expected_source_sha256.lower()!=SOURCE_HASH:
        raise SystemExit("cannot override preregistered owner tape hash")
    raw=load_ticks(a.callbacks)
    print(json.dumps(batch(raw),indent=2))


if __name__=="__main__":
    main()
