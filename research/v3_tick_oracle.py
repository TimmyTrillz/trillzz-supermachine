"""Read-only Python model for tester-only V3 quote validity semantics.

This is not a broker execution model. Simulated clock is tick timestamp epoch,
not independently measured UTC or network arrival latency.
"""
import argparse
import csv
from decimal import Decimal as D, InvalidOperation
import json
from pathlib import Path

PIP = D('0.0001')
UNITS = D('1000')
FEE = D('0.10')
RESERVE = D('6.20')
START = 1795132800000
TICK_FIELDS = ['time_ms','bid','ask','bid_update','ask_update','available']
LEDGER_FIELDS = ['event','tester_time','direction','price','pnl_usd','equity_usd','gross_daily_loss','bid','ask']


def parse_ticks(path):
    with Path(path).open(newline='', encoding='utf-8-sig') as f:
        reader=csv.DictReader(f,delimiter=';')
        if reader.fieldnames != TICK_FIELDS:
            raise ValueError('invalid tick CSV header')
        for index,row in enumerate(reader,2):
            if None in row or any(v is None or not v.strip() for v in row.values()):
                raise ValueError(f'bad tick row {index}')
            try:
                stamp=int(row['time_ms'])
                bid,ask=D(row['bid']),D(row['ask'])
                flags=tuple(int(row[k]) for k in TICK_FIELDS[3:])
            except (TypeError,ValueError,InvalidOperation):
                raise ValueError(f'bad numeric tick row {index}') from None
            if stamp < START or not (bid.is_finite() and ask.is_finite()):
                raise ValueError(f'bad or protected tick row {index}')
            if any(x not in (0,1) for x in flags):
                raise ValueError(f'invalid tick flags row {index}')
            yield (stamp,bid,ask,*flags)


def parse_signals(path):
    with Path(path).open(newline='',encoding='ascii') as f:
        output=[]
        for n,row in enumerate(csv.reader(f, delimiter=';'),1):
            if len(row)!=2: raise ValueError('bad signal row')
            try:
                sec=int(row[0]);side=int(row[1])
            except ValueError: raise ValueError('bad signal number') from None
            if side not in (-1,1) or sec<=0 or (output and sec<=output[-1][0]):
                raise ValueError('bad signal sequence')
            output.append((sec,side))
    return output


def run(ticks,signals,*,hold=1):
    if not 1<=hold<=12: raise ValueError('invalid hold hours')
    if any(s<=0 or v not in (-1,1) for s,v in signals) or any(a[0]>=b[0] for a,b in zip(signals,signals[1:])):
        raise ValueError('invalid signal sequence')
    equity=D(5000);daily_loss=D(0);day=None
    halted=False;quality_latched=False
    pos=None;cursor=0;last_stamp=0;last_bid_change=0;last_ask_change=0
    max_source_gap=0;old_change_flags=0;invalid_quotes=0;backward_clocks=0;suppressed=0
    out=[];last_seen_stamp=0
    def emit(event,now,side,price,pnl,bid,ask):
        out.append({'event':event,'tester_time':int(now),'direction':int(side),
                    'price':str(price),'pnl_usd':str(pnl),'equity_usd':str(equity),
                    'gross_daily_loss':str(daily_loss),'bid':str(bid),'ask':str(ask)})
    def quality_fault(event,now,bid,ask):
        nonlocal halted,quality_latched,suppressed
        halted=True
        if not quality_latched:
            quality_latched=True
            emit(event,now,pos[1] if pos else 0,0,0,bid,ask)
        else:
            suppressed+=1
    for stamp,bid,ask,bu,au,available in ticks:
        if stamp<START: raise ValueError('tick predates prospective boundary')
        now=stamp//1000
        last_seen_stamp=stamp
        if available and stamp<last_stamp:
            backward_clocks+=1
            quality_fault('clock_halt',now,bid,ask)
            continue
        if available:
            if last_stamp>0:
                max_source_gap=max(max_source_gap,stamp-last_stamp)
            last_stamp=stamp
        good=available and stamp>0 and bid.is_finite() and ask.is_finite() and bid>0 and ask>bid
        if not good:
            invalid_quotes+=1
            last_bid_change=last_ask_change=0
            quality_fault('quote_halt',now,bid,ask)
            continue
        if bu: last_bid_change=stamp
        if au: last_ask_change=stamp
        if ((last_bid_change>0 and stamp-last_bid_change>2000)
            or (last_ask_change>0 and stamp-last_ask_change>2000)):
            old_change_flags+=1
        key=(now-17*3600)//86400
        if key!=day:
            if day is not None and key<day:
                backward_clocks+=1
                quality_fault('clock_halt',now,bid,ask)
                continue
            day=key;daily_loss=D(0)
        if pos:
            opened,side,entry,cap=pos
            close_side=bid if side==1 else ask
            price=close_side-side*PIP
            pnl=(price-entry)*side*UNITS-FEE
            loss=max(D(0),-pnl)
            if not halted and (daily_loss+loss>D(50) or equity+pnl<D(4850)):
                halted=True
                emit('float_halt',now,side,price,pnl,bid,ask)
            stop=entry-side*40*PIP
            if side*(close_side-stop)<=0 or now-opened>=3600*hold:
                equity+=pnl
                daily_loss+=loss
                halted|=(loss>RESERVE or loss>cap or daily_loss>D(50) or equity<D(4850))
                emit('close_halt' if halted else 'close',now,side,price,pnl,bid,ask)
                pos=None
            continue
        if halted:continue
        while cursor<len(signals) and now-signals[cursor][0]>60:
            cursor+=1
        if cursor==len(signals) or now<signals[cursor][0]:continue
        _,side=signals[cursor];cursor+=1
        price=ask+PIP if side==1 else bid-PIP
        stop=price-side*40*PIP
        close_side=bid if side==1 else ask
        cap=min(D('12.50'),equity*D('.0025'))
        if (((now+3600*hold-17*3600)//86400)!=key
            or max(price,ask)*UNITS>D(1000)
            or side*(close_side-stop)<=0
            or RESERVE>min(cap,D(50)-daily_loss,equity-D(4850))):
            emit('rejected',now,side,price,0,bid,ask)
            continue
        emit('open',now,side,price,0,bid,ask)
        pos=(now,side,price,cap)
    if pos:
        emit('unresolved',last_seen_stamp//1000,pos[1],pos[2],0,0,0)
    return {'ledger':out,'diagnostics':{
        'invalid_quote_callbacks':invalid_quotes,
        'backward_clock_callbacks':backward_clocks,
        'repeated_fault_warnings_suppressed':suppressed,
        'valid_quotes_with_old_change_flag':old_change_flags,
        'max_observed_source_gap_ms':max_source_gap,
        'quality_fault_recorded':int(quality_latched),
        'halted':int(halted),
        'exposure_open':int(pos is not None),
        'pending_virtual_reserve_usd':str(RESERVE if pos else D(0)),
        'source_clock_is_utc':False}}


def compare(expected, native_csv, tolerance=D('0.000001')):
    with Path(native_csv).open(newline='', encoding='utf-8-sig') as f:
        reader=csv.DictReader(f,delimiter=';')
        if reader.fieldnames!=LEDGER_FIELDS:raise ValueError('invalid native ledger header')
        actual=list(reader)
    if len(actual)!=len(expected):raise ValueError(f'ledger event count differs {len(actual)} != {len(expected)}')
    for i,(a,b) in enumerate(zip(actual,expected),1):
        for k in LEDGER_FIELDS:
            if k=='event':
                if a[k]!=b[k]:raise ValueError(f'event {i}: {k} differs')
            else:
                try:
                    if abs(D(a[k])-D(str(b[k])))>tolerance:
                        raise ValueError(f'event {i}: {k} differs')
                except (InvalidOperation,TypeError):
                    raise ValueError(f'event {i}: invalid numeric {k}') from None
    return len(actual)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--callbacks',type=Path,required=True)
    p.add_argument('--signals',type=Path,required=True)
    p.add_argument('--ledger',type=Path)
    p.add_argument('--hold-hours',type=int,default=1)
    a=p.parse_args()
    result=run(parse_ticks(a.callbacks),parse_signals(a.signals),hold=a.hold_hours)
    if a.ledger:
        result['matched_native_ledger_events']=compare(result['ledger'],a.ledger)
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
