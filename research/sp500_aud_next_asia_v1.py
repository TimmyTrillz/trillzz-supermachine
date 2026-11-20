#!/usr/bin/env python3
"""Frozen SPY US-session sign -> next Asian AUDUSD H1 replay, development only.

Preregistration GitHub commit 1616e1549bdfc1998de224c4c931303744a087a3.
Input is user supplied EV Bid/Ask archive, no synthetic quote data.
The SPY direction index is derived from pinned public data (SHA1 git blob below),
NOT verified issuer point-in-time market feed. Replay is NOT a FundedNext EA.
"""
from __future__ import annotations
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from collections import Counter, defaultdict
from decimal import Decimal
from hashlib import sha256, sha1
import argparse, csv, gzip, io, json, zipfile, math, statistics

FX_SHA256='89b51e8aaaeefa4155a718834fc254fb1ff48db4518d6c2b8b278fd07e84820e'
SPY_BLOB_SHA1='0caa31eb4e35edf6e8cb94a71624ec94582381a9'
SPY_COMMIT='4621dfc553a5fa52a2e7d6093072f292f0ec47fa'
PREREG='1616e1549bdfc1998de224c4c931303744a087a3'
START=date(2017,1,1)
PIP=0.0001
LOT_BASE=1000
CAP_USD=1000
STOP_PIPS=40
BUFFER_PIPS=20
SOURCE_SIGNALS=(
'00dqmio0ajnv2i0m8juc6003wi1s0bq1eki166nd460hvex0k01jkd341a26whx0m7hx2d00o1b4w072q135152ozl10zoeqi001roj9c0nl2bk50qnr82d00d9mxs05wa7lu0nbauje0hupmxw02v0fpc0t4u6f50m7yrs600dw4800aoku0w19iepsm0hxwtig01tk1fk0op1r0q0m8llj900fx4yo02mwm4h0rr9yxy0hv29us02lnb7k16gbuo913z94ye006k0gg0ac3sw1166dyxx0zp5ff801hp1s019i7apy08wh7l6000s3fk05wa6tc152qe520zlwtw801u6jk00nv318p13z7dra00nvoo0068rsoy0nbfeve0hx3bfo01h2kow0nb55vq13z7qga00n98cw072q77k152krvp0zp17l002v0itc0s0x8920m8jucq00d40uo0bg1ptt0149p950hv7vys02niqf40nv1wy218f6uu200nvpe807a7t360rr9yxl0zm11us01rofwg0nv3eo513z8sb900fx5k005yrtvl0nbauja0hulf8800nq5q816gc3d20m84qs900qdky8072q8010qna6ue0zodc4001qfgn4'
)
COUNTS={2017:199,2018:196,2019:199,2020:202}


def decode_signals(encoded=SOURCE_SIGNALS):
    if len(encoded) != 92*7: raise ValueError('SPY sign encoding length mismatch')
    out=[]
    for idx in range(92):
        word=int(encoded[idx*7:idx*7+7],36)
        if word>=4**16: raise ValueError('SPY sign encoding overflow')
        for j in range(16):
            d=idx*16+j
            if d>=1461: break
            code=(word//(4**(15-j)))%4
            if code not in (0,1,2): raise ValueError('illegal sign code')
            if code:
                day=START+timedelta(days=d)
                if (day.month,day.day) in ((1,1),(12,25),(12,26)):
                    raise ValueError('public holiday not excluded')
                out.append((datetime.combine(day,time(0),timezone.utc),1 if code==1 else -1))
    if dict(Counter(t.year for t,_ in out))!=COUNTS:
        raise ValueError('SPY source signal counts mismatch')
    return out


def validate_public_spy_csv(csv_bytes):
    expected=sha1(b'blob '+str(len(csv_bytes)).encode()+b'\0'+csv_bytes).hexdigest()
    if expected!=SPY_BLOB_SHA1:raise ValueError(f'SPY source git blob SHA1 mismatch: {expected}')
    rows=csv.DictReader(io.StringIO(csv_bytes.decode()))
    prev=None;days={}
    for r in rows:
        d=date.fromisoformat(r['Date']);close=float(r['SPY'])
        if not math.isfinite(close) or close<=0:raise ValueError('invalid SPY close')
        if date(2017,1,1)<=d<date(2021,1,1) and prev is not None and d.weekday()<4:
            nextday=d+timedelta(days=1)
            if (nextday.month,nextday.day) not in ((1,1),(12,25),(12,26)):
                if close!=prev:days[datetime.combine(nextday,time(0),timezone.utc)]=1 if close>prev else -1
        prev=close
    assert days==dict(decode_signals()),'Original CSV disagrees with committed derived signals'
    return {'source_blob_sha1':expected,'recomputed_signals':len(days)}


def load_fx(path):
    if sha256(Path(path).read_bytes()).hexdigest()!=FX_SHA256: raise ValueError('EV market source SHA256 mismatch')
    rows={}
    with zipfile.ZipFile(path) as z:
        for year in range(2017,2021):
            data=json.loads(gzip.decompress(z.read(f'AUDUSD/H1/{year}.json.gz')))
            for r in data:
                ts=datetime.fromtimestamp(int(r['ts']),timezone.utc)
                if ts.minute or ts.second:raise ValueError('unaligned H1 timestamps')
                q=tuple(float(r[f]) for f in ('o','h','l','c','ao','ah','al','ac'))
                if not (0<q[2]<=q[0]<=q[1] and q[2]<=q[3]<=q[1] and
                        0<q[6]<=q[4]<=q[5] and q[6]<=q[7]<=q[5]):
                    raise ValueError(f'bad market OHLC {ts}')
                if ts in rows:raise ValueError('duplicate H1 market hour')
                rows[ts]=q
    return rows


def coverage(signals,bars):
    """Calendar-only inspection; does not use future quote values or P/L."""
    missing_entries=[];bad_future=[];nonpositive=[]
    for at,_ in signals:
        if at not in bars:
            missing_entries.append(at.isoformat());continue
        if not 0<bars[at][0]<bars[at][4]:
            nonpositive.append(at.isoformat());continue
        lacking=[(at+timedelta(hours=k)).isoformat() for k in range(12) if at+timedelta(hours=k) not in bars]
        if lacking:bad_future.append({'entry':at.isoformat(),'missing_hours':lacking})
    return {'signals':len(signals),'no_open_quote':missing_entries,'nonpositive_spread':nonpositive,'future_hour_unresolved':bad_future}


def close_trade(bars, at, direction, entry, slip, fee, adverse):
    stop=entry-direction*40*PIP
    for i in range(12):
        hour=at+timedelta(hours=i)
        if hour not in bars:raise ValueError(f'held H1 bar absent: {hour.isoformat()}')
        b,h,l,c,ask,ah,al,ac=bars[hour]
        openopposite=b if direction>0 else ask
        extreme=l if direction>0 else ah
        if direction*(extreme-stop)<=0:
            if adverse:
                exit_price=extreme-direction*slip*PIP
            else:
                exit_price=(min(openopposite,stop) if direction>0 else max(openopposite,stop))-direction*slip*PIP
            pnl=direction*(exit_price-entry)*LOT_BASE-fee
            return round(pnl,9),(hour+timedelta(hours=1)).isoformat(),'stop'
    last=bars[at+timedelta(hours=11)]
    out=(last[3] if direction>0 else last[7])-direction*slip*PIP
    pnl=direction*(out-entry)*LOT_BASE-fee
    return round(pnl,9),(at+timedelta(hours=12)).isoformat(),'scheduled'


def performance(trades):
    won=[t['pnl_usd'] for t in trades if t['pnl_usd']>0]
    lost=[-t['pnl_usd'] for t in trades if t['pnl_usd']<0]
    equity=5000.;peak=equity;maxdd=0
    for t in trades:
        equity+=t['pnl_usd'];peak=max(peak,equity);maxdd=max(maxdd,peak-equity)
    total=sum(t['pnl_usd'] for t in trades)
    return {'trades':len(trades),'wins':len(won),'win_rate_pct':round(len(won)*100/len(trades),3) if trades else None,
            'net_usd':round(total,4),'expectancy_usd':round(total/len(trades),6) if trades else None,
            'profit_factor':round(sum(won)/sum(lost),5) if lost else None,
            'max_closed_drawdown_usd':round(maxdd,4),'final_equity_usd':round(equity,4)}


def replay(signals,bars,mode='rule',stressed=False,adverse=True,years=(2017,2020),governed=True):
    slips=2 if stressed else 1;fee=0.2 if stressed else 0.1
    equity=5000.;halt=None;first_target=None;peak=equity;maxdd=0.0
    accepted=[];blocked=Counter()
    for at,raw in signals:
        if not (years[0]<=at.year<=years[1]):continue
        if governed and halt:
            blocked['halted']+=1;continue
        q=bars.get(at)
        if q is None:blocked['missing_entry_quote']+=1;continue
        bid,_,_,_,ask,_,_,_=q
        if not (0<bid<ask):blocked['invalid_spread']+=1;continue
        direction={'rule':raw,'reverse':-raw,'always_long':1,'always_short':-1}[mode]
        entry=(ask if direction>0 else bid)+direction*slips*PIP
        if max(ask,entry)*LOT_BASE>CAP_USD+1e-9:
            blocked['notional_cap']+=1;continue
        reserve=(STOP_PIPS+BUFFER_PIPS+slips)*LOT_BASE*PIP+fee
        if governed and (reserve>min(12.5,0.0025*equity)+1e-9 or equity-reserve<4850):
            blocked['risk_budget']+=1;continue
        pnl,exit_at,why=close_trade(bars,at,direction,entry,slips,fee,adverse)
        equity+=pnl;peak=max(peak,equity);maxdd=max(maxdd,peak-equity)
        breach=pnl<-reserve-1e-9
        if first_target is None and equity>=5400:first_target=exit_at
        if governed and (breach or -pnl>50 or equity<4850):
            halt={'date':exit_at,'reason':'reserve_overrun' if breach else 'daily_loss' if -pnl>50 else 'equity_floor'}
        accepted.append({'entry':at.isoformat(),'exit':exit_at,'direction':direction,'raw_spy_signal':raw,'pnl_usd':pnl,
                         'equity_usd':round(equity,6),'reserve_usd':round(reserve,6),'exit_reason':why,'breach':breach})
    metrics=performance(accepted)
    metrics.update(accepted_per_year={str(y):sum(x['entry'].startswith(str(y)) for x in accepted) for y in range(years[0],years[1]+1)},
                   blocked=dict(blocked),halt=halt,first_target=first_target,peak_closed_equity_usd=round(peak,6),
                   max_closed_drawdown_usd=round(maxdd,6))
    return metrics,accepted


def diagnostic(signals,bars):
    allout={}
    for key in ['rule','reverse','always_long','always_short']:
        vals=defaultdict(list)
        for at,raw in signals:
            q=bars.get(at)
            if q is None:continue
            if not 0<q[0]<q[4]:continue
            end=at+timedelta(hours=11)
            if end not in bars:raise ValueError('future held hour missing')
            direction={'rule':raw,'reverse':-raw,'always_long':1,'always_short':-1}[key]
            last=bars[end]
            gross=direction*((last[3]+last[7]-q[0]-q[4])/2)*LOT_BASE
            net=direction*((last[3] if direction>0 else last[7])-(q[4] if direction>0 else q[0])-2*direction*PIP)*LOT_BASE-.10
            vals[str(at.year)].append((gross,net))
        sub={}
        for y,rows in vals.items():sub[y]={'count':len(rows),'gross_mid_usd':round(sum(a for a,b in rows),6),
                                      'after_cost_no_stop_usd':round(sum(b for a,b in rows),6)}
        v=[r for q in vals.values() for r in q]
        sub['all']={'count':len(v),'gross_mid_usd':round(sum(a for a,b in v),6),
                    'after_cost_no_stop_usd':round(sum(b for a,b in v),6),
                    'after_cost_no_stop_mean_usd':round(statistics.mean(b for a,b in v),6)}
        allout[key]=sub
    return allout


def main(argv=None):
    p=argparse.ArgumentParser();p.add_argument('ev_archive',type=Path);p.add_argument('--spy-csv',type=Path);
    p.add_argument('--output',type=Path,default=Path('.'));args=p.parse_args(argv)
    if args.spy_csv:validate_public_spy_csv(args.spy_csv.read_bytes())
    bars=load_fx(args.ev_archive);signals=decode_signals();check=coverage(signals,bars)
    if check['future_hour_unresolved']:
        raise RuntimeError('Unresolved future market coverage detected: '+json.dumps(check['future_hour_unresolved'][:12]))
    out={'classification':'previously inspected 2017-2020 development, provisional costs, SPY ex-post adjusted-close mirror',
        'source_spy_git_blob_sha1':SPY_BLOB_SHA1,'source_fx_sha256':FX_SHA256,'prereg_commit':PREREG,
        'signal_count_by_year':{str(y):COUNTS[y] for y in sorted(COUNTS)},'coverage':check,
        'scenarios':{},'annual':{},'all_signals_diagnostic':diagnostic(signals,bars)}
    ledgers={}
    for control in ['rule','reverse','always_long','always_short']:
        for stress in [False,True]:
            for adverse in [True,False]:
                for years in [(2017,2020),(2017,2018),(2019,2020)]:
                    key=f"{control}/{'stress' if stress else 'ordinary'}/{'adverse' if adverse else 'threshold'}/{years[0]}-{years[1]}"
                    summary,ledger=replay(signals,bars,control,stress,adverse,years)
                    out['scenarios'][key]=summary;ledgers[key]=ledger
                if control=='rule':
                    k=f"{'stress' if stress else 'ordinary'}/{'adverse' if adverse else 'threshold'}"
                    out['annual'][k]={str(y):replay(signals,bars,control,stress,adverse,(y,y))[0] for y in range(2017,2021)}
    first=out['scenarios']['rule/ordinary/adverse/2017-2018']
    second=out['scenarios']['rule/ordinary/adverse/2019-2020']
    stress1=out['scenarios']['rule/stress/adverse/2017-2018']
    stress2=out['scenarios']['rule/stress/adverse/2019-2020']
    controls=[out['scenarios'][f'{m}/ordinary/adverse/{lo}-{hi}'] for lo,hi in ((2017,2018),(2019,2020)) for m in ('reverse','always_long','always_short')]
    passes=all(x['expectancy_usd'] and x['expectancy_usd']>0 and not x['halt'] for x in (first,second,stress1,stress2))
    passes=passes and all(first['expectancy_usd']>x['expectancy_usd'] for x in controls[:3]) and all(second['expectancy_usd']>x['expectancy_usd'] for x in controls[3:])
    out['decision']='development_only_qualifies_for_review' if passes else 'reject_frozen'
    args.output.mkdir(parents=True,exist_ok=True)
    (args.output/'results.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
    with (args.output/'trade_ledgers.json.gz').open('wb') as fio:
        with gzip.GzipFile(filename='',fileobj=fio,mode='wb',mtime=0) as gz:
            gz.write(json.dumps(ledgers,sort_keys=True,separators=(',',':')).encode())
    for key in ('rule/ordinary/adverse/2017-2020','rule/stress/adverse/2017-2020',
                'rule/ordinary/threshold/2017-2020','rule/ordinary/adverse/2017-2018',
                'rule/ordinary/adverse/2019-2020'):
        row=out['scenarios'][key];print(key,row['trades'],row['net_usd'],row['profit_factor'],row['halt'])
    print('diagnostic',json.dumps(out['all_signals_diagnostic']['rule']['all']))
    print('decision',out['decision'])
    return out
if __name__=='__main__':main()
