"""Shared FundedNext Stellar Lite $5K challenge simulator, v2 (2026-12-12, after the outside-review audit).
v1 is archived in shared/archive/challenge_sim_v1_20261212.py.

Rules (help.fundednext.com 17253939, checked 2026-12-12): P1 +8% ($400), P2 +4% ($200), closed balance; no time limit;
daily loss <= 4% of initial ($200) in one server day, realized + floating, NET of that day's wins (measured from the
day's starting balance); static floor $4,600 (balance and equity); >= 2 trading days per phase; inactivity: no trade
for 60 days deactivates. Funded stage: 80% split, first reward after 10 business days, then every 10 business days.
Fee for $5K Stellar Lite: $32.99 (pricing table 2026-12-12; promotions vary).

Inactivity: by default an open position does NOT count as activity (conservative: 60 days with no new entry or exit
deactivates). open_is_active=True gives the lenient reading. The help article does not say which applies.
keepalive=True models an EA that opens one minimum-size trade (held > 30 s, Quick Strike rule) whenever 50 days pass
without a trade; cost is negligible (~$0.10). Whether FundedNext accepts this must be checked before relying on it.
Input: DataFrame entry, exit (datetime), R (net R after costs; can be < -1 on gaps). Optional mae (most adverse floating R
during the trade, <= 0). P&L = R * risk.

What changed vs v1 (each item has a unit test in test_challenge_sim.py):
 1. v1 BREACHED when balance - risk*open < floor or today's loss + risk*open > $200 (every open trade assumed at its stop
    at once). That is a possible loss, not a real one. v2: a risk guard (what the EA must do) SKIPS any new entry whose
    worst case would break the daily or floor limit; breaches come only from realized/floating losses that happen.
 2. v1 summed only the day's losing trades. v2 nets wins and losses from the day's starting balance.
 3. v1 reported inactivity as a breach. v2 reports it separately ('inactive').
 4. v1 bootstrap shifted single calendar months, so trades spilling into the next month could overlap the next sampled
    month and exceed the max-open limit. v2 samples contiguous blocks (default 3 months) and re-applies max-open.
 5. Floating equity: v1 used stop-for-everyone. v2 uses mae if given; otherwise floating='stop' (each open trade at -1R,
    a stress view) or 'none' (losses counted when realized). Default 'none' with the guard on; report 'stop' as stress.
 6b. With the guard, an account that drifts to within one stop of the $4,600 floor can no longer open trades; it is
    reported 'halted' (a failure: the account is effectively dead) instead of breach or plain inactivity.
 6. v1 replay counted trades that exited after the horizon. v2 ignores every event after the window end; positions
    still open at the end leave the phase 'open'.
"""
import numpy as np, pandas as pd, argparse
INIT=5000.0; FLOOR=4600.0; DAILY=200.0; TARGETS=(400.0,200.0); MIN_DAYS=2; INACTIVE=60
FEE=32.99; SPLIT=0.80; CYCLE_BDAYS=10

def _prep(tr):
    t=tr.copy(); t['entry']=pd.to_datetime(t.entry); t['exit']=pd.to_datetime(t.exit)
    if 'mae' not in t: t['mae']=np.nan
    return t.sort_values('entry').reset_index(drop=True)

def _phase(tr, risk, target, start=None, end=None, guard=True, floating='none', maxopen=None, funded=False, open_is_active=False, keepalive=False):
    """Walk one phase. Returns dict(result in pass|breach|inactive|open, t_end, maxdd, skipped, trades, payouts)."""
    if start is not None: tr=tr[tr.entry>=start]
    if end is not None: tr=tr[tr.entry<end]
    tr=tr.reset_index(drop=True)
    E=tr.entry.values; X=tr.exit.values; R=tr.R.values; M=tr.mae.values
    ev=sorted([(E[i],1,i) for i in range(len(tr))]+[(X[i],0,i) for i in range(len(tr))],key=lambda z:(z[0],z[1]))  # closes first
    bal=INIT; peak=INIT; maxdd=0.0; days=set(); open_=set(); skipped=0; used=0; payouts=[]
    last=pd.Timestamp(start) if start is not None else (pd.Timestamp(E[0]) if len(E) else None)
    cur_day=None; dsb=INIT; next_pay=None; floor_halt=False
    if funded and last is not None: next_pay=last+pd.offsets.BDay(CYCLE_BDAYS)
    def flo():
        if floating=='stop': return -risk*len(open_)
        if floating=='mae': return sum((M[j] if M[j]==M[j] else -1.0)*risk for j in open_)
        return 0.0
    for t,kind,i in ev:
        t=pd.Timestamp(t)
        if end is not None and t>=end: break
        if not keepalive and last is not None and (t-last).days>INACTIVE and not (open_is_active and open_): return dict(result='halted' if floor_halt else 'inactive',t_end=last+pd.Timedelta(days=INACTIVE),maxdd=maxdd,skipped=skipped,trades=used,payouts=payouts)
        d=t.normalize()
        if d!=cur_day: cur_day=d; dsb=bal
        if funded and next_pay is not None and t>=next_pay and not open_:
            if bal>INIT: payouts.append((t,(bal-INIT)*SPLIT)); bal=INIT; dsb=bal; peak=INIT
            next_pay=t+pd.offsets.BDay(CYCLE_BDAYS)
        if kind==1:
            n=len(open_)+1
            if maxopen is not None and n>maxopen: skipped+=1; continue
            if guard and bal-risk*n<FLOOR: skipped+=1; floor_halt=True; continue
            if guard and (dsb-bal)+risk*n>DAILY: skipped+=1; continue
            open_.add(i); used+=1; last=t
            if floating=='stop' and (dsb-(bal+flo())>DAILY or bal+flo()<FLOOR): return dict(result='breach',t_end=t,maxdd=maxdd,skipped=skipped,trades=used,payouts=payouts)
        else:
            if i not in open_: continue
            open_.discard(i); bal+=R[i]*risk; days.add(d); last=t
            peak=max(peak,bal); maxdd=max(maxdd,peak-bal)
            eq=bal+flo()
            if dsb-eq>DAILY or eq<FLOOR or bal<FLOOR: return dict(result='breach',t_end=t,maxdd=maxdd,skipped=skipped,trades=used,payouts=payouts)
            if not funded and bal-INIT>=target and len(days)>=MIN_DAYS and not open_:
                return dict(result='pass',t_end=t,maxdd=maxdd,skipped=skipped,trades=used,payouts=payouts)
    if not keepalive and end is not None and last is not None and not (open_is_active and open_) and (pd.Timestamp(end)-last).days>INACTIVE:
        return dict(result='halted' if floor_halt else 'inactive',t_end=last+pd.Timedelta(days=INACTIVE),maxdd=maxdd,skipped=skipped,trades=used,payouts=payouts)
    return dict(result='open',t_end=None,maxdd=maxdd,skipped=skipped,trades=used,payouts=payouts)

def run_challenge(tr, risk, start=None, end=None, funded_days=180, **kw):
    """P1 then P2 then (optionally) the funded stage up to end. Returns result PASS / P1_x / P2_x, days to funded, payouts."""
    tr=_prep(tr); start=pd.Timestamp(start) if start is not None else tr.entry.min()
    a=_phase(tr,risk,TARGETS[0],start,end,**kw)
    out=dict(result='P1_'+a['result'],days=None,maxdd=a['maxdd'],skipped=a['skipped'],first_payout=0.0,payouts=0.0)
    if a['result']!='pass': return out
    b=_phase(tr,risk,TARGETS[1],a['t_end']+pd.Timedelta(seconds=1),end,**kw)
    out.update(maxdd=max(a['maxdd'],b['maxdd']),skipped=a['skipped']+b['skipped'])
    if b['result']!='pass': out['result']='P2_'+b['result']; return out
    out['result']='PASS'; out['days']=(b['t_end']-start).days
    fe=b['t_end']+pd.Timedelta(days=funded_days); fe=min(fe,end) if end is not None else fe
    f=_phase(tr,risk,0.0,b['t_end']+pd.Timedelta(seconds=1),fe,funded=True,**kw)
    out['payouts']=float(sum(p for _,p in f['payouts'])); out['first_payout']=float(f['payouts'][0][1]) if f['payouts'] else 0.0
    out['funded_end']=f['result']
    return out

def replay(trades, risk, starts=None, horizon=365, **kw):
    """A challenge started at each month start; nothing after start+horizon counts (v2: exits too)."""
    t=_prep(trades)
    starts=starts if starts is not None else pd.date_range(t.entry.min().normalize(),t.entry.max()-pd.Timedelta(days=horizon),freq='MS')
    return pd.DataFrame([dict(start=s,**run_challenge(t,risk,s,s+pd.Timedelta(days=horizon),**kw)) for s in starts])

def resample(trades, horizon=365, block_months=3, rng=None, maxopen=None):
    """Contiguous-block bootstrap: glue random blocks of `block_months` calendar months end to end, then re-apply maxopen."""
    t=_prep(trades); rng=rng or np.random.default_rng(0)
    m0=t.entry.min().to_period('M'); m1=t.entry.max().to_period('M'); allm=pd.period_range(m0,m1,freq='M')
    nb=int(np.ceil(horizon/30.4/block_months)); base=pd.Timestamp('2040-01-01'); parts=[]
    for j in range(nb):
        k=rng.integers(0,max(1,len(allm)-block_months+1)); a=allm[k].start_time; b=(allm[min(k+block_months,len(allm)-1)]).start_time if k+block_months<len(allm) else allm[-1].end_time
        g=t[(t.entry>=a)&(t.entry<b)].copy(); off=(base+pd.DateOffset(months=j*block_months))-a
        g['entry']+=off; g['exit']+=off; parts.append(g)
    s=pd.concat(parts).sort_values('entry').reset_index(drop=True) if parts else t.iloc[:0]
    if maxopen is not None and len(s):
        keep=[]; busy=[]
        for r in s.itertuples():
            busy=[x for x in busy if x>r.entry]
            if len(busy)<maxopen: busy.append(r.exit); keep.append(r.Index)
        s=s.loc[keep].reset_index(drop=True)
    return s

def bootstrap(trades, risk, horizon=365, n=2000, seed=0, block_months=3, maxopen=None, **kw):
    rng=np.random.default_rng(seed); rows=[]
    for k in range(n):
        s=resample(trades,horizon,block_months,rng,maxopen)
        if not len(s): rows.append(dict(result='no_trades')); continue
        st=pd.Timestamp('2040-01-01'); rows.append(run_challenge(s,risk,st,st+pd.Timedelta(days=horizon),**kw))
    return summarize(pd.DataFrame(rows))

def summarize(df):
    r=df.result.astype(str)
    out=dict(pass_=float((r=='PASS').mean()), breach=float(r.str.endswith('breach').mean()), halted=float(r.str.endswith('halted').mean()), inactive=float(r.str.endswith('inactive').mean()),
             unfinished=float((r.str.endswith('open')|(r=='no_trades')).mean()))
    out['median_days_to_funded']=float(df.days.dropna().median()) if 'days' in df and df.days.notna().any() else np.nan
    if 'first_payout' in df:
        out['p_first_payout']=float((df.first_payout>0).mean()); out['exp_payouts']=float(df.payouts.fillna(0).mean())
        out['exp_net_per_attempt']=out['exp_payouts']-FEE
    return out

def report(trades, risks=(25,37.5), horizons=(365,1095), n=1000, maxopen=None, **kw):
    """All metrics the owner asked for, per risk and horizon."""
    t=_prep(trades); yrs=max((t.entry.max()-t.entry.min()).days/365.25,0.25)
    cum=t.sort_values('exit').R.cumsum(); dd=float((cum.cummax()-cum).max())
    base=dict(n=len(t),mean_R=float(t.R.mean()),t_stat=float(t.R.mean()/t.R.std(ddof=1)*np.sqrt(len(t))) if len(t)>2 else np.nan,
              trades_per_month=len(t)/yrs/12,maxdd_R=dd)
    rows=[]
    for r in risks:
        for h in horizons:
            b=bootstrap(t,r,h,n,maxopen=maxopen,**kw); rows.append(dict(base,risk=r,horizon=h,maxdd_usd=dd*r,**b))
    return pd.DataFrame(rows)

def iid_check(edge=0.10, per_year=250, years=1, risk=25, n=1000, seed=1, **kw):
    rng=np.random.default_rng(seed); out=[]
    for k in range(n):
        d=pd.bdate_range('2030-01-01',periods=per_year*years); p=(1+edge)/2
        R=np.where(rng.random(len(d))<p,1.0,-1.0)
        tr=pd.DataFrame(dict(entry=d+pd.Timedelta(hours=10),exit=d+pd.Timedelta(hours=18),R=R))
        out.append(run_challenge(tr,risk,end=d[-1]+pd.Timedelta(days=1),**kw)['result'])
    return pd.Series(out).value_counts(normalize=True).round(3).to_dict()

if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('ledger'); ap.add_argument('--risk',nargs='+',type=float,default=[25,37.5])
    ap.add_argument('--horizon',nargs='+',type=int,default=[365,1095]); ap.add_argument('--n',type=int,default=1000)
    ap.add_argument('--maxopen',type=int,default=None); ap.add_argument('--floating',default='none'); a=ap.parse_args()
    pd.set_option('display.width',250); print(report(pd.read_csv(a.ledger),a.risk,a.horizon,a.n,a.maxopen,floating=a.floating).round(3).to_string())

