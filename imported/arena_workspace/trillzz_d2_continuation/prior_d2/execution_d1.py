"""Independent D1 research only; never connects to MT5; no post-2024 or R01 access."""
from pathlib import Path
import hashlib,json
import pandas as pd
import numpy as np
ROOT=Path('/home/user/uploads');OUT=Path(__file__).resolve().parent
PIP=0.0001;UNITS=1000;FEE=.07

def load(sym):
    files=sorted(ROOT.glob(f'OPUS_CLEAN_BASELINE*{sym}*PART_*.csv'))
    if len(files)!=3:raise ValueError('three baseline parts required')
    df=pd.concat([pd.read_csv(p,parse_dates=['broker_time'],date_format='%Y.%m.%d %H:%M:%S') for p in files],ignore_index=True)
    if df.broker_time.max()>pd.Timestamp('2024-12-31 23:45:00'):raise ValueError('holdout forbidden')
    if df.broker_time.duplicated().any() or not df.broker_time.is_monotonic_increasing:raise ValueError('timestamp error')
    return df.set_index('broker_time')

def day_history(df):
    groups={}
    for date,g in df.groupby(df.index.date,sort=True):
        if date.weekday()>=5:continue
        if len(g)<92 or (g.index.to_series().diff().dropna()!=pd.Timedelta(minutes=15)).any():continue
        if g.index[0].time()>pd.Timestamp('01:00').time() or g.index[-1].time()!=pd.Timestamp('23:45').time():continue
        groups[date]={'open':float(g.open_bid.iloc[0]),'close':float(g.close_bid.iloc[-1]),'high':float(g.high_bid.max()),'low':float(g.low_bid.min())}
    days=list(groups);tr=[None]
    for i in range(1,len(days)):
        v=groups[days[i]];prev=groups[days[i-1]]['close'];tr.append(max(v['high']-v['low'],abs(v['high']-prev),abs(v['low']-prev)))
    atr={days[i]:sum(tr[i-19:i+1])/20 for i in range(20,len(days))}
    return groups,atr

def prev_weekday(day):return (pd.Timestamp(day)-pd.Timedelta(days=3 if day.weekday()==0 else 1)).date()

def signal_inputs(d,gbp):
    ah,aa=day_history(d);gh,ga=day_history(gbp)
    dates=sorted(set(d.index.date)); events=[];missing={'missing_previous_day_or_atr':0,'missing_signal_hours':0,'missing_monday_open':0,'missing_week_inputs':0}
    for day in dates:
        if day.year not in (2023,2024) or day.weekday()>=5:continue
        prev=prev_weekday(day)
        if prev not in aa:
            missing['missing_previous_day_or_atr']+=1;continue
        atr=aa[prev]; midnight=pd.Timestamp(day)
        # B: end of 08:00-09:00 London = 11 broker
        if prev in ga:
            ts=pd.date_range(midnight+pd.Timedelta(hours=10),periods=4,freq='15min')
            if ts.isin(d.index).all() and ts.isin(gbp.index).all():
                gbody=float(gbp.loc[ts[-1],'close_bid']-gbp.loc[ts[0],'open_bid']);abody=float(d.loc[ts[-1],'close_bid']-d.loc[ts[0],'open_bid'])
                if abs(gbody)>=.3*ga[prev] and abs(abody)<=.1*atr:
                    events.append({'branch':'D1-B','date':str(day),'entry_time':midnight+pd.Timedelta(hours=11),'end_time':midnight+pd.Timedelta(hours=13),'side':1 if gbody>0 else -1,'atr':atr,'feature_1':gbody/PIP,'feature_2':abody/PIP})
            else: missing['missing_signal_hours']+=1
        # C: first Monday quote (data typically opens Monday server time)
        if day.weekday()==0:
            win=d.loc[(d.index>=midnight)&(d.index<midnight+pd.Timedelta(hours=5))]
            if len(win):
                first=win.iloc[0];t=win.index[0];gap=float(first.open_bid-ah[prev]['close'])
                if abs(gap)>=.25*atr:
                    entry=max(midnight+pd.Timedelta(hours=2,minutes=15),t+pd.Timedelta(minutes=15))
                    events.append({'branch':'D1-C','date':str(day),'entry_time':entry,'end_time':entry+pd.Timedelta(hours=2),'side':-1 if gap>0 else 1,'atr':atr,'feature_1':gap/PIP,'feature_2':str(t)})
            else:missing['missing_monday_open']+=1
        # F: Monday open to Thursday close, with all weekdays present
        if day.weekday()==4:
            monday=(midnight-pd.Timedelta(days=4)).date();days=[(pd.Timestamp(monday)+pd.Timedelta(days=i)).date() for i in range(4)]
            if all(x in ah for x in days):
                move=ah[days[-1]]['close']-ah[days[0]]['open']
                if abs(move)>=atr:
                    events.append({'branch':'D1-F','date':str(day),'entry_time':midnight+pd.Timedelta(hours=14),'end_time':midnight+pd.Timedelta(hours=18),'side':-1 if move>0 else 1,'atr':atr,'feature_1':move/PIP,'feature_2':''})
            else:missing['missing_week_inputs']+=1
    return events,missing

def simulate_signal(e,df,spread,slip):
    e=e.copy(); t=pd.Timestamp(e['entry_time']);end=pd.Timestamp(e['end_time']);side=e['side'];atr=e['atr'];level=.5*atr
    e.update({'spread_pips':spread/PIP,'slippage_pips_per_market_fill':slip/PIP,'fee_usd':FEE})
    if t not in df.index:e['status']='no_entry_bar';return e
    bid=float(df.loc[t,'open_bid']);entry=bid+(spread+slip if side==1 else -slip)
    e.update({'entry_price':entry,'notional_usd':UNITS*entry,'nominal_stop_risk_usd':level*UNITS+slip*UNITS+FEE})
    if e['notional_usd']>1000 or e['nominal_stop_risk_usd']>12.5:e['status']='risk_skipped';return e
    stop=entry-side*level;target=entry+side*level;when=t;reason=None;px=None;amb=False
    while when<end:
        if when not in df.index:e.update({'status':'censored_missing_bar','censor_time':when});return e
        row=df.loc[when];o=float(row.open_bid)+(spread if side==-1 else 0);h=float(row.high_bid)+(spread if side==-1 else 0);l=float(row.low_bid)+(spread if side==-1 else 0)
        so=o<=stop if side==1 else o>=stop;to=o>=target if side==1 else o<=target;sh=l<=stop if side==1 else h>=stop;th=h>=target if side==1 else l<=target
        if so:px=o-side*slip;reason='stop_gap';break
        if to:px=target;reason='target_gap';break
        if sh and th:px=stop-side*slip;reason='stop_ambiguous';amb=True;break
        if sh:px=stop-side*slip;reason='stop';break
        if th:px=target;reason='target';break
        when+=pd.Timedelta(minutes=15)
    if reason is None:
        if end not in df.index:e.update({'status':'censored_missing_exit','censor_time':end});return e
        px=float(df.loc[end,'open_bid'])+(spread if side==-1 else 0)-side*slip;reason='time';when=end
    e.update({'status':'completed','exit_bar_time':when,'exit_reason':reason,'ambiguous':amb,'exit_price':px,'net_usd':side*(px-entry)*UNITS-FEE})
    return e

def aggregate(df,year=None):
    d=df if year is None else df[df.date.str.startswith(str(year))]
    tr=d[d.status=='completed'];x=tr.net_usd.to_numpy(float) if len(tr) else np.array([])
    gp=float(x[x>0].sum());gl=float(-x[x<0].sum()); n=len(x); ci=None
    if n>=20:
        rng=np.random.default_rng(407);means=np.mean(rng.choice(x,size=(20000,n),replace=True),axis=1);ci=[round(float(y),4) for y in np.quantile(means,[.025,.975])]
    c=np.r_[0.,np.cumsum(x)];dd=float((np.maximum.accumulate(c)-c).max())
    return {'signals':len(d),'trades':n,'risk_skipped':int((d.status=='risk_skipped').sum()),'no_entry':int((d.status=='no_entry_bar').sum()),'censored':int(d.status.str.startswith('censored').sum()),'net':round(float(x.sum()),4),'mean':round(float(x.mean()),4) if n else None,'ci95_iid':ci,'profit_factor':round(gp/gl,4) if gl else None,'gross_profit':round(gp,4),'gross_loss':round(gl,4),'win_pct':round(float((x>0).mean()*100),2) if n else None,'max_closed_equity_dd':round(dd,4),'best':round(float(x.max()),4) if n else None,'worst':round(float(x.min()),4) if n else None,'exit_counts':tr.exit_reason.value_counts().to_dict() if n else {}}

def main():
    aud=load('AUDUSD');gbp=load('GBPUSD');events,missing=signal_inputs(aud,gbp)
    all_summaries={}; ledger=[]
    for branch in ['D1-B','D1-C','D1-F']:
        es=[x for x in events if x['branch']==branch]; all_summaries[branch]={}
        for model,sp,sl in [('base',1.5*PIP,.1*PIP),('stress',3*PIP,.2*PIP)]:
            rows=[simulate_signal(e,aud,sp,sl) for e in es]; df=pd.DataFrame(rows)
            if df.empty:df=pd.DataFrame(columns=['date','status','net_usd','exit_reason'])
            df.to_csv(OUT/f'{branch}_{model}_events.csv',index=False)
            summ={str(y):aggregate(df,y) for y in (2023,2024)};summ['all']=aggregate(df)
            all_summaries[branch][model]=summ
        b=all_summaries[branch]['base']['all'];s=all_summaries[branch]['stress']['all']
        verdict='INSUFFICIENT_EVENTS' if b['trades']<20 else ('REJECT_DEV' if b['net']<=0 or s['net']<=0 or (b['mean'] or 0)<=0 else 'RESEARCH_ONLY')
        ledger.append({'branch':branch,'result_status':verdict,'trade_count':b['trades'],'base_net':b['net'],'stress_net':s['net'],'censored_base':b['censored'],'prior_exact_duplicate':'not established; compared with supplied catalog','deployment':'NO'})
    out={'spec_sha256':hashlib.sha256((OUT/'01_PREREGISTRATION.md').read_bytes()).hexdigest(),'data_missing_diagnostics':missing,'results':all_summaries,'ledger':ledger}
    (OUT/'results.json').write_text(json.dumps(out,indent=2));pd.DataFrame(ledger).to_csv(OUT/'trial_ledger.csv',index=False);print(json.dumps(out,indent=2))
if __name__=='__main__':main()
