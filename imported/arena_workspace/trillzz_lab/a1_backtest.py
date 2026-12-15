"""A1 diagnostic. Only OPUS clean 2022–2024 AUDUSD; no holdout loaded."""
from pathlib import Path
import pandas as pd
import json, hashlib
ROOT=Path('/home/user/uploads'); OUT=Path('/home/user/trillzz_lab')
PIP=0.0001; LOT_UNITS=1000; FEE=0.07

def exit_path(bars, entry_bid, side, atr, spread, slip):
    """Return actual entry, exit and net, with pessimistic gap and same-bar treatment.
    bars: 16 [(open,high,low)] then 14:00 [(open,high,low)]; prices are bid.
    """
    assert len(bars)==17 and side in (-1,1)
    entry=entry_bid+(spread+slip if side==1 else -slip)
    stop=entry-side*atr; target=entry+side*atr; ambiguous=False
    for o,h,l in bars[:16]:
        # Buying closes at bid, selling closes at ask.
        copen=o+(spread if side==-1 else 0)
        chi=h+(spread if side==-1 else 0)
        clo=l+(spread if side==-1 else 0)
        stop_open=(copen<=stop if side==1 else copen>=stop)
        target_open=(copen>=target if side==1 else copen<=target)
        stop_hit=(clo<=stop if side==1 else chi>=stop)
        target_hit=(chi>=target if side==1 else clo<=target)
        if stop_open: px=copen-side*slip; reason='stop_gap'; break
        if target_open: px=target; reason='target_gap_no_improvement'; break
        if stop_hit and target_hit: ambiguous=True; px=stop-side*slip; reason='stop_ambiguous'; break
        if stop_hit: px=stop-side*slip; reason='stop'; break
        if target_hit: px=target; reason='target'; break
    else:
        px=bars[16][0]+(spread if side==-1 else 0)-side*slip; reason='time'
    net=side*(px-entry)*LOT_UNITS-FEE
    return {'entry_price':entry,'exit_price':px,'net_usd':net,'exit_reason':reason,'ambiguous':ambiguous}

def load():
    files=sorted(ROOT.glob('OPUS_CLEAN_BASELINE*AUDUSD*PART_*.csv'))
    if len(files)!=3: raise RuntimeError('Expected 3 baseline AUDUSD parts')
    d=pd.concat([pd.read_csv(f,parse_dates=['broker_time'],date_format='%Y.%m.%d %H:%M:%S') for f in files],ignore_index=True)
    if d.broker_time.max()>pd.Timestamp('2024-12-31 23:45:00'): raise RuntimeError('Holdout data prohibited')
    if d.broker_time.duplicated().any() or not d.broker_time.is_monotonic_increasing: raise RuntimeError('bad timestamps')
    return d.set_index('broker_time')

def make_days(d):
    groups={}
    for date, g in d.groupby(d.index.date,sort=True):
        if date.weekday()>=5: continue
        diffs=g.index.to_series().diff().dropna()
        if len(g)<92 or (diffs!=pd.Timedelta(minutes=15)).any() or g.index[0].time()>pd.Timestamp('01:00').time() or g.index[-1].time()!=pd.Timestamp('23:45').time(): continue
        groups[date]={'open':float(g.open_bid.iloc[0]),'close':float(g.close_bid.iloc[-1]),'high':float(g.high_bid.max()),'low':float(g.low_bid.min())}
    dates=list(groups); tr=[]
    for i,day in enumerate(dates):
        row=groups[day]
        if i:
            p=groups[dates[i-1]]['close'];tr.append(max(row['high']-row['low'],abs(row['high']-p),abs(row['low']-p)))
        else:tr.append(None)
    return groups,dates,tr

def run(d, spread, slip):
    groups,dates,tr=make_days(d); events=[]
    all_days=sorted(set(d.index.date))
    for day in all_days:
        if day.year not in (2023,2024) or day.weekday()>=5:continue
        # require immediately preceding calendar weekday (Friday for Monday)
        prev=(pd.Timestamp(day)-pd.Timedelta(days=3 if day.weekday()==0 else 1)).date()
        if prev not in groups: continue
        ix=dates.index(prev)
        if ix<20:continue
        atr=sum(tr[ix-19:ix+1])/20
        body=groups[prev]['close']-groups[prev]['open']
        if abs(body)<0.75*atr:continue
        side=-1 if body>0 else 1
        entry_t=pd.Timestamp(day)+pd.Timedelta(hours=10)
        ts=pd.date_range(entry_t,periods=17,freq='15min')
        e={'date':str(day),'prev_date':str(prev),'prev_body_pips':body/PIP,'atr_pips':atr/PIP,'side':'BUY' if side==1 else 'SELL'}
        if not ts.isin(d.index).all():e['status']='incomplete_path_skipped';events.append(e);continue
        bid=float(d.loc[entry_t,'open_bid']); entry=bid+(spread+slip if side==1 else -slip)
        e['notional_usd']=entry*LOT_UNITS
        e['nominal_stop_risk_usd']=atr*LOT_UNITS+slip*LOT_UNITS+FEE
        if e['notional_usd']>1000 or e['nominal_stop_risk_usd']>12.5:e['status']='risk_skipped';events.append(e);continue
        bars=[tuple(map(float,d.loc[t,['open_bid','high_bid','low_bid']])) for t in ts]
        e.update(exit_path(bars,bid,side,atr,spread,slip));e['status']='completed';events.append(e)
    return pd.DataFrame(events)

def summary(events):
    res={}
    for year in (2023,2024,'all'):
        a=events if year=='all' else events[events.date.str.startswith(str(year))]
        t=a[a.status=='completed']; p=t.net_usd
        gp=float(p[p>0].sum());gl=float(-p[p<0].sum())
        cum=p.cumsum(); dd=(pd.concat([pd.Series([0]),cum.reset_index(drop=True)],ignore_index=True).cummax()-pd.concat([pd.Series([0]),cum.reset_index(drop=True)],ignore_index=True)).max() if len(p) else 0
        res[str(year)]={'triggered':len(a),'completed':len(t),'skipped_incomplete':int((a.status=='incomplete_path_skipped').sum()),'skipped_risk':int((a.status=='risk_skipped').sum()),'net_usd':round(float(p.sum()),4),'mean_usd':round(float(p.mean()),4) if len(p) else None,'win_pct':round(float((p>0).mean()*100),2) if len(p) else None,'gross_profit':round(gp,4),'gross_loss':round(gl,4),'profit_factor':round(gp/gl,4) if gl else None,'max_closed_equity_dd_usd':round(float(dd),4),'ambiguous':int(t.ambiguous.sum()) if len(t) else 0,'worst_trade_usd':round(float(p.min()),4) if len(p) else None,'best_trade_usd':round(float(p.max()),4) if len(p) else None}
    return res

if __name__=='__main__':
    data=load(); base=run(data,1.5*PIP,0.1*PIP); stress=run(data,3*PIP,0.2*PIP)
    base.to_csv(OUT/'a1_base_events.csv',index=False);stress.to_csv(OUT/'a1_stress_events.csv',index=False)
    result={'spec_sha256':hashlib.sha256((OUT/'01_RESEARCH_SPEC.md').read_bytes()).hexdigest(),'base':summary(base),'stress':summary(stress)}
    (OUT/'a1_results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
