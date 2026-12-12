"""Shared FundedNext Stellar Lite $5K challenge simulator, v4 (2026-12-12, after ChatGPT TB04 V3 review, TB-EXEC-003).
v1, v2, v3 are kept in shared/archive/ (v2 sha 7485c52b..., v3 sha 2143cfaf...).

v4 changes (regression tests in test_challenge_sim.py):
  V3-01  three_day reward: each server date is processed exactly once (one day-end event per date), the day's P&L is the
         net of every trade closed that date, and 3 DISTINCT qualifying dates are required.
  V3-02  Floating equity uses only TIMESTAMPED observations: optional column 'obs' = list of (timestamp, floating R) per trade
         (e.g. each bar's adverse extreme stamped inside that bar). An observation is applied only when the clock reaches
         it, never before; observations after the window end or after the trade's exit are ignored. Positions still open
         at the end are reported as censored (n_open_at_end, floating at last observation).
         Lifetime 'mae' (one number per trade, timing unknown) is NO LONGER used for observed breaches. It feeds a separate
         conservative STRESS BOUND (floating='mae_entry': whole-life MAE applied at entry) reported next to the observed result.
         Without 'obs', intraday equity metrics are 'unknown' (closed-balance lower bounds only).
  Inactivity scenarios are explicit: 'strict' (60-day rule, open positions don't count), 'exempt' (hypothetical: rule off),
  'maintenance' (synthetic min-size trades inserted after 50 idle days, each costing cost_usd, failing with p_fail).

Official rules used (help.fundednext.com 17253939, 10701585, 8019803; checked 2026-12-12):
  P1 +8% ($400), P2 +4% ($200), closed balance. No time limit. Daily loss <= $200 in a server day (realized + floating, net,
  from the day's starting balance). Static floor $4,600. Min 2 trading days per phase (Lite bought on/after 2026-10-12).
  Inactivity: 60 days without a trade. Funded rewards (Stellar Lite):
    standard  : first request 10 business days after starting trading (anchored to the FIRST FUNDED TRADE), then every
                10 business days; 80% share; no trading-day condition.
    three_day : every 3 days, needs >= 3 profitable trading days per cycle with >= 1% profit each; 60% share.
    on_demand : any time after 2% growth with 40% consistency; 90% share.
  Fee $32.99 (pricing table). Approval and receipt times are NOT published (compliance review): always 'unknown'.
UNVERIFIED (settings, see docs): what counts as a trading day ('close' day of a non-zero trade, 'open' day, or 'both' =
  both counts must reach 2: the default, conservative); whether open positions count against inactivity; exact
  "40% consistency" (modelled: largest single winning trade <= 40% of profit since last reward); whether 3-day cycles are
  calendar days (modelled: >= 3 calendar days since the last reward). Server day = calendar day of the ledger timestamps.

Changes vs v2 (each pinned by a test in test_challenge_sim.py, incl. the 5 TB04 probes):
  1. Standard reward clock starts at the first funded trade, not at funding.
  2. Reward eligibility is a scheduled event on its own clock; it fires even with no later trades.
  3. Floating equity: if the ledger has 'mae' (worst floating R during the trade, <= 0) it is applied while the trade is open,
     summed over all open trades at every event incl. the trade's own entry (conservative: all worst points at once).
     Without mae, floating is 'none' and every equity metric is reported as a closed-balance LOWER BOUND (flag equity_known=False).
     Max daily equity loss and max total equity loss are tracked.
  4. Trading-day rule is a setting (default 'both').
  5. Each reward keeps eligible / requested / approved / received timestamps (approved and received = None = unknown).
  6. All three reward options are modelled.
"""
import numpy as np, pandas as pd, argparse, heapq, math
INIT=5000.0; FLOOR=4600.0; DAILY=200.0; TARGETS=(400.0,200.0); MIN_DAYS=2; INACTIVE=60; FEE=32.99
REWARD={'standard':dict(split=0.80,bdays=10),'three_day':dict(split=0.60,days=3,day_pct=0.01),'on_demand':dict(split=0.90,growth=0.02,consistency=0.40)}

def _prep(tr):
    t=tr.copy(); t['entry']=pd.to_datetime(t.entry); t['exit']=pd.to_datetime(t.exit)
    if 'mae' not in t: t['mae']=np.nan
    return t.sort_values('entry').reset_index(drop=True)

def _phase(tr, risk, target, start=None, end=None, guard=True, floating='auto', maxopen=None, funded=False,
           reward='standard', open_is_active=False, keepalive=False, day_rule='both'):
    """floating: 'auto' ('obs' if the ledger has timed observations, else 'none'), 'obs', 'none', 'stop' (stress: every open
    trade at -1R), 'mae_entry' (stress: whole-life MAE applied at entry; the v3 behaviour)."""
    if start is not None: tr=tr[tr.entry>=start]
    if end is not None: tr=tr[tr.entry<end]
    tr=tr.reset_index(drop=True); E=tr.entry.values; X=tr.exit.values; R=tr.R.values.astype(float); M=tr.mae.values.astype(float)
    OBS=tr['obs'].values if 'obs' in tr else [None]*len(tr)
    has_obs=any(isinstance(o,(list,tuple)) and len(o) for o in OBS)
    if floating=='auto': floating='obs' if has_obs else 'none'
    if floating=='mae': floating='mae_entry'
    H=[]; seq=0
    def push(t,prio,kind,i):
        nonlocal seq; heapq.heappush(H,(pd.Timestamp(t),prio,seq,kind,i)); seq+=1
    for i in range(len(tr)):
        push(X[i],1,'x',i); push(E[i],3,'e',i)
        if floating=='obs' and isinstance(OBS[i],(list,tuple)):
            for (ot,orv) in OBS[i]:
                ot=pd.Timestamp(ot)
                if pd.Timestamp(E[i])<ot<pd.Timestamp(X[i]): push(ot,4,'o',(i,float(orv)))
    curf={}; de_sched=set()
    bal=INIT; peak=INIT; maxdd=0.0; open_=set(); skipped=0; used=0; rewards=[]; floor_halt=False
    open_days=set(); close_days=set(); cur_day=None; dsb=INIT; max_dloss=0.0; min_eq=INIT
    last=pd.Timestamp(start) if start is not None else (pd.Timestamp(E[0]) if len(E) else None)
    first_trade=None; day_pnl={}; prof_days=0; last_reward=None; since=[]
    RW=REWARD[reward]
    def flo():
        if floating=='stop': return -risk*len(open_)
        if floating=='mae_entry': return sum((M[j] if np.isfinite(M[j]) else -1.0)*risk for j in open_)
        if floating=='obs': return sum(min(0.0,curf.get(j,0.0))*risk for j in open_)
        return 0.0
    def out(res,t): return dict(result=res,t_end=t,maxdd=maxdd,skipped=skipped,trades=used,rewards=rewards,payouts=[(r['eligible'],r['amount']) for r in rewards],max_daily_loss=max_dloss,
                               max_total_loss=INIT-min_eq,equity_known=(floating not in ('none',)),floating_mode=floating,first_trade=first_trade,
                               n_open_at_end=len(open_),censored_floating=sum(curf.get(j,0.0)*risk for j in open_),
                               days=len(close_days) if day_rule=='close' else len(open_days) if day_rule=='open' else min(len(open_days),len(close_days)))
    def tdays():
        return len(close_days) if day_rule=='close' else len(open_days) if day_rule=='open' else min(len(open_days),len(close_days))
    def pay(t,amount_gross):
        nonlocal bal,dsb,peak,since,prof_days,last_reward
        amt=amount_gross*RW['split']; rewards.append(dict(option=reward,eligible=t,requested=t,approved=None,received=None,
                                                         gross_profit=amount_gross,amount=amt))
        dsb-=amount_gross; bal-=amount_gross; peak=bal; since=[]; prof_days=0; last_reward=t
    while H:
        t,prio,_,kind,i=heapq.heappop(H)
        if end is not None and t>=end: break
        if kind in ('e','x') and not keepalive and last is not None and (t-last).days>INACTIVE and not (open_is_active and open_):
            return out('halted' if floor_halt else 'inactive',last+pd.Timedelta(days=INACTIVE))
        d=t.normalize()
        if d!=cur_day: cur_day=d; dsb=bal
        if kind=='rw':                          # standard reward eligibility, own clock
            if bal>INIT: pay(t,bal-INIT)
            push(t+pd.offsets.BDay(RW['bdays']),2,'rw',-1); continue
        if kind=='o':                           # timed floating observation (never applied before its time)
            j,orv=i
            if j not in open_: continue
            curf[j]=orv; eq=bal+flo(); max_dloss=max(max_dloss,dsb-eq); min_eq=min(min_eq,eq); maxdd=max(maxdd,peak-min(bal,eq))
            if dsb-eq>DAILY or eq<FLOOR: return out('breach',t)
            continue
        if kind=='de':                          # day end (three_day option): each server date exactly once
            if day_pnl.get(i,0.0)>=RW['day_pct']*INIT: prof_days+=1
            if prof_days>=RW['days'] and bal>INIT and (last_reward is None or (t-last_reward).days>=RW['days']): pay(t,bal-INIT)
            continue
        if kind=='e':
            n=len(open_)+1
            if maxopen is not None and n>maxopen: skipped+=1; continue
            if guard and bal-risk*n<FLOOR: skipped+=1; floor_halt=True; continue
            if guard and (dsb-bal)+risk*n>DAILY: skipped+=1; continue
            open_.add(i); used+=1; last=t
            if funded and first_trade is None:
                first_trade=t
                if reward=='standard': push(t+pd.offsets.BDay(RW['bdays']),2,'rw',-1)
        else:
            if i not in open_: continue
            open_.discard(i); curf.pop(i,None); pnl=R[i]*risk; bal+=pnl; last=t
            if abs(pnl)>1e-9: close_days.add(d); open_days.add(pd.Timestamp(E[i]).normalize())
            if funded:
                day_pnl[d]=day_pnl.get(d,0.0)+pnl; since.append(pnl)
                if reward=='three_day' and d not in de_sched: de_sched.add(d); push(d+pd.Timedelta(days=1),0,'de',d)
        eq=bal+flo(); max_dloss=max(max_dloss,dsb-eq); min_eq=min(min_eq,eq); peak=max(peak,bal); maxdd=max(maxdd,peak-min(bal,eq))
        if dsb-eq>DAILY or eq<FLOOR or bal<FLOOR: return out('breach',t)
        if kind=='x':
            if funded and reward=='on_demand':
                prof=bal-INIT; best=max([p for p in since if p>0],default=0.0)
                if prof>=RW['growth']*INIT and best<=RW['consistency']*prof: pay(t,prof)
            if not funded and bal-INIT>=target and tdays()>=MIN_DAYS and not open_: return out('pass',t)
    if not keepalive and end is not None and last is not None and not (open_is_active and open_) and (pd.Timestamp(end)-last).days>INACTIVE:
        return out('halted' if floor_halt else 'inactive',last+pd.Timedelta(days=INACTIVE))
    return out('open',None)

def run_challenge(tr, risk, start=None, end=None, funded_days=None, reward='standard', stress=True, **kw):
    tr=_prep(tr); start=pd.Timestamp(start) if start is not None else tr.entry.min()
    sb=None
    if stress and kw.get('floating','auto')!='mae_entry' and np.isfinite(tr.mae.values.astype(float)).any():
        kws=dict(kw); kws['floating']='mae_entry'
        sb=run_challenge(tr,risk,start,end,funded_days,reward,stress=False,**kws)['result']
    a=_phase(tr,risk,TARGETS[0],start,end,**kw)
    o=dict(result='P1_'+a['result'],p1=a['result'],p2=None,start=start,funded_at=None,days=None,first_funded_trade=None,
           first_reward_eligible=None,days_to_first_reward=None,reward_eligible_14d=False,reward_received_14d=None,
           cash=0.0,n_rewards=0,rewards=[],maxdd=a['maxdd'],max_daily_loss=a['max_daily_loss'],max_total_loss=a['max_total_loss'],
           equity_known=a['equity_known'],skipped=a['skipped'],stress_result=sb,n_open_at_end=a['n_open_at_end'])
    if a['result']!='pass': return o
    b=_phase(tr,risk,TARGETS[1],a['t_end']+pd.Timedelta(seconds=1),end,**kw)
    o.update(p2=b['result'],maxdd=max(a['maxdd'],b['maxdd']),max_daily_loss=max(a['max_daily_loss'],b['max_daily_loss']),
             max_total_loss=max(a['max_total_loss'],b['max_total_loss']),skipped=a['skipped']+b['skipped'])
    o['n_open_at_end']=b['n_open_at_end']
    if b['result']!='pass': o['result']='P2_'+b['result']; return o
    o['result']='PASS'; o['funded_at']=b['t_end']; o['days']=(b['t_end']-start).days
    fe=end if funded_days is None else (b['t_end']+pd.Timedelta(days=funded_days) if end is None else min(end,b['t_end']+pd.Timedelta(days=funded_days)))
    f=_phase(tr,risk,0.0,b['t_end']+pd.Timedelta(seconds=1),fe,funded=True,reward=reward,**kw)
    rw=f['rewards']; o.update(first_funded_trade=f['first_trade'],rewards=rw,n_rewards=len(rw),cash=float(sum(r['amount'] for r in rw)),funded_end=f['result'],
                             max_daily_loss=max(o['max_daily_loss'],f['max_daily_loss']),max_total_loss=max(o['max_total_loss'],f['max_total_loss']))
    if rw:
        o['first_reward_eligible']=rw[0]['eligible']; o['days_to_first_reward']=(rw[0]['eligible']-start).total_seconds()/86400
        o['reward_eligible_14d']=o['days_to_first_reward']<=14
    return o

def replay(trades, risk, starts=None, horizon=365, **kw):
    t=_prep(trades)
    starts=starts if starts is not None else pd.date_range(t.entry.min().normalize(),t.entry.max()-pd.Timedelta(days=horizon),freq='MS')
    return pd.DataFrame([run_challenge(t,risk,s,s+pd.Timedelta(days=horizon),**kw) for s in starts])

def resample(trades, horizon=365, block_months=3, rng=None, maxopen=None):
    t=_prep(trades); rng=rng or np.random.default_rng(0)
    allm=pd.period_range(t.entry.min().to_period('M'),t.entry.max().to_period('M'),freq='M')
    nb=int(np.ceil(horizon/30.4/block_months)); base=pd.Timestamp('2040-01-01'); parts=[]
    for j in range(nb):
        k=rng.integers(0,max(1,len(allm)-block_months+1)); a=allm[k].start_time
        b=allm[k+block_months].start_time if k+block_months<len(allm) else allm[-1].end_time
        g=t[(t.entry>=a)&(t.entry<b)].copy(); off=(base+pd.DateOffset(months=j*block_months))-a
        g['entry']+=off; g['exit']+=off
        if 'obs' in g:                                                      # v4: timed observations move with their trade
            g['obs']=[[(ts+off,v) for ts,v in o] if isinstance(o,(list,tuple)) else o for o in g['obs']]
        parts.append(g)
    s=pd.concat(parts).sort_values('entry').reset_index(drop=True) if parts else t.iloc[:0]
    if maxopen is not None and len(s):
        keep=[]; busy=[]
        for r in s.itertuples():
            busy=[x for x in busy if x>r.entry]
            if len(busy)<maxopen: busy.append(r.exit); keep.append(r.Index)
        s=s.loc[keep].reset_index(drop=True)
    return s

def add_maintenance(trades, start, end, every=50, cost_usd=0.50, risk=37.5, p_fail=0.0, rng=None, hold_min=2):
    """Insert explicit maintenance trades (min lot, e.g. EURUSD 0.01) whenever `every` days pass with no entry or exit.
    Each costs cost_usd (spread + commission + slippage) -> R = -cost_usd/risk; with probability p_fail it is not filled
    (no activity recorded). Returns (ledger, n_inserted, n_failed). Starts counting from `start`."""
    t=_prep(trades); rng=rng or np.random.default_rng(0); ev=sorted(list(t.entry)+list(t.exit)); add=[]; nf=0
    last=pd.Timestamp(start); i=0; end=pd.Timestamp(end)
    while True:
        due=last+pd.Timedelta(days=every)
        while i<len(ev) and ev[i]<=due:
            last=max(last,ev[i]); i+=1; due=last+pd.Timedelta(days=every)
        if due>=end: break
        due=pd.bdate_range(due,periods=1)[0]+pd.Timedelta(hours=10)      # next business day, 10:00
        if rng.random()<p_fail: nf+=1; last=due; continue                 # failed: no activity
        add.append(dict(entry=due,exit=due+pd.Timedelta(minutes=hold_min),R=-cost_usd/risk,mae=np.nan)); last=due
    m=pd.DataFrame(add) if add else t.iloc[:0][['entry','exit','R','mae']]
    out=pd.concat([t,m],ignore_index=True).sort_values('entry').reset_index(drop=True)
    return out,len(add),nf

def wilson(k,n,z=1.96):
    if n==0: return (np.nan,np.nan)
    p=k/n; d=1+z*z/n; c=(p+z*z/(2*n))/d; h=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/d; return (round(c-h,4),round(c+h,4))

def summarize(df):
    r=df.result.astype(str); n=len(df); k=lambda m: int(m.sum())
    p1=k(df.p1.astype(str)=='pass'); ps=k(r=='PASS'); br=k(r.str.endswith('breach')); ia=k(r.str.endswith('inactive')); ha=k(r.str.endswith('halted'))
    un=n-ps-br-ia-ha; e14=k(df.reward_eligible_14d.fillna(False).astype(bool))
    o=dict(n_sims=n,p1_pass=p1/n,p1_pass_ci=wilson(p1,n),p2_cond_pass=(ps/p1 if p1 else np.nan),p2_cond_ci=wilson(ps,p1),
           combined_pass=ps/n,combined_ci=wilson(ps,n),breach=br/n,breach_ci=wilson(br,n),inactive=ia/n,halted=ha/n,unresolved=un/n,
           median_days_to_funded=float(df.days.dropna().median()) if df.days.notna().any() else np.nan,
           reward_eligible_14d=e14/n,reward_received_14d='unknown',
           exp_cash_if_rewards_paid=float(df.cash.mean()),exp_net_after_fee=float(df.cash.mean())-FEE,
           max_daily_equity_loss_p95=(float(df.max_daily_loss.quantile(0.95)) if bool(df.equity_known.all()) else 'unknown'),
           max_total_equity_loss_p95=(float(df.max_total_loss.quantile(0.95)) if bool(df.equity_known.all()) else 'unknown'),
           closed_daily_loss_p95_lower_bound=float(df.max_daily_loss.quantile(0.95)),
           equity_metrics='timed observations' if bool(df.equity_known.all()) else 'unknown (closed-balance lower bound only)')
    if 'stress_result' in df and df.stress_result.notna().any():
        sr=df.stress_result.astype(str); o['stress_combined_pass']=float((sr=='PASS').mean()); o['stress_breach']=float(sr.str.endswith('breach').mean())
    if 'maint_trades' in df: o['mean_maint_trades']=float(df.maint_trades.mean()); o['mean_maint_failed']=float(df.maint_failed.mean())
    if 'n_open_at_end' in df: o['censored_open_at_end']=float((df.n_open_at_end.fillna(0)>0).mean())
    return o

def bootstrap(trades, risk, horizon=365, n=1000, seed=0, block_months=3, maxopen=None, raw=False, inactivity='strict',
              maint_cost=0.50, maint_fail=0.0, **kw):
    """inactivity: 'strict' | 'exempt' (hypothetical, rule off) | 'maintenance' (explicit priced maintenance trades)."""
    rng=np.random.default_rng(seed); rows=[]
    if inactivity=='exempt': kw['keepalive']=True
    for k in range(n):
        s=resample(trades,horizon,block_months,rng,maxopen); st=pd.Timestamp('2040-01-01')
        nm=nf=0
        if inactivity=='maintenance' and len(s): s,nm,nf=add_maintenance(s,st,st+pd.Timedelta(days=horizon),cost_usd=maint_cost,risk=risk,p_fail=maint_fail,rng=rng)
        rows.append(run_challenge(s,risk,st,st+pd.Timedelta(days=horizon),**kw) if len(s) else dict(result='no_trades',p1='no_trades',days=None,cash=0.0,reward_eligible_14d=False,max_daily_loss=0.0,max_total_loss=0.0,equity_known=False))
        rows[-1].update(sim=k,maint_trades=nm,maint_failed=nf,inactivity_mode=inactivity)
    df=pd.DataFrame(rows); return df if raw else summarize(df)

def trade_stats(trades):
    t=_prep(trades); R=t.R.values; yrs=max((t.entry.max()-t.entry.min()).days/365.25,0.25)
    pos=R[R>0].sum(); neg=-R[R<0].sum()
    return dict(n=len(R),mean_R=float(R.mean()),t_stat=float(R.mean()/R.std(ddof=1)*np.sqrt(len(R))) if len(R)>2 else np.nan,
                profit_factor=float(pos/neg) if neg>0 else np.inf,trades_per_month=len(R)/yrs/12,trades_per_year=len(R)/yrs,
                maxdd_R_closed=float((np.maximum.accumulate(np.cumsum(R[np.argsort(t.exit.values)]))-np.cumsum(R[np.argsort(t.exit.values)])).max()),
                mae_available=bool(np.isfinite(t.mae.values.astype(float)).any()))

def reprice_fx(trades, stress=False):
    """Shared FX cost model (shared/costs/fx_costs.py): re-cost an FX ledger with the common table (tick-measured when available).
    Needs columns sym, entry, exit, R, stop_pips, cost_pips_charged (what the lane already deducted); optional stop_exit."""
    import os, sys
    sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'costs')); import fx_costs
    return fx_costs.reprice(trades, stress)

def report(trades, risks=(25,37.5), horizons=(365,1095), n=600, maxopen=None, rewards=('standard',), inactivity='strict', fx_costs=None, **kw):
    """Mandatory TB-EXEC-002 table, one row per risk x horizon x reward option.
    fx_costs: None (use the ledger's R) | 'base' | 'stress' (re-cost FX trades with the shared cost table first)."""
    cost_source='lane'
    if fx_costs is not None:
        trades=reprice_fx(trades, stress=(fx_costs=='stress')); cost_source=f"shared:{trades.cost_source.iloc[0]}:{fx_costs}"
    base=trade_stats(trades); base['cost_source']=cost_source; rows=[]
    for r in risks:
        for h in horizons:
            for rw in rewards:
                s=bootstrap(trades,r,h,n,maxopen=maxopen,reward=rw,inactivity=inactivity,**kw)
                rows.append(dict(base,risk=r,horizon=h,reward_option=rw,inactivity_mode=inactivity,net_usd_per_trade=base['mean_R']*r,**s))
    return pd.DataFrame(rows)

def iid_check(edge=0.10, per_year=250, years=1, risk=25, n=500, seed=1, **kw):
    rng=np.random.default_rng(seed); out=[]
    for _ in range(n):
        d=pd.bdate_range('2030-01-01',periods=per_year*years); p=(1+edge)/2
        Rv=np.where(rng.random(len(d))<p,1.0,-1.0)
        tr=pd.DataFrame(dict(entry=d+pd.Timedelta(hours=10),exit=d+pd.Timedelta(hours=18),R=Rv))
        out.append(run_challenge(tr,risk,end=d[-1]+pd.Timedelta(days=1),**kw)['result'])
    return pd.Series(out).value_counts(normalize=True).round(3).to_dict()

if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('ledger'); ap.add_argument('--risk',nargs='+',type=float,default=[25,37.5])
    ap.add_argument('--horizon',nargs='+',type=int,default=[365,1095]); ap.add_argument('--n',type=int,default=600)
    ap.add_argument('--maxopen',type=int,default=None); ap.add_argument('--reward',nargs='+',default=['standard'])
    ap.add_argument('--day_rule',default='both'); ap.add_argument('--keepalive',action='store_true'); a=ap.parse_args()
    pd.set_option('display.width',300)
    print(report(pd.read_csv(a.ledger),a.risk,a.horizon,a.n,a.maxopen,tuple(a.reward),day_rule=a.day_rule,keepalive=a.keepalive).T.to_string())
