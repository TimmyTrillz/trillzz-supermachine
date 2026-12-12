"""Shared FundedNext Stellar Lite $5K challenge simulator (all threads score candidates with this).
Rules (help.fundednext.com 17253939, checked 2026-12-12): Phase 1 target +8% ($400), Phase 2 +4% ($200), closed trades only,
no time limit; daily loss limit 4% of initial ($200) incl. floating; max loss 8% static (equity >= $4,600); >= 2 trading days
per phase; account deactivated after 60 days without a trade. Each phase restarts at $5,000.
Input trades: DataFrame with columns entry (datetime), exit (datetime), R (net R incl. costs; may be < -1 for gaps).
Each trade risks `risk` dollars, so P&L = R * risk. Costs must already be inside R.
Conservative equity check (default): while trades are open, equity is taken as balance - sum(risk of open trades), i.e.
every open trade is assumed to sit at its stop at its worst point (MAE unknown). Daily loss: realized losses of the server
day + that same worst-case floating of trades still open at day end, vs $200.
Modes: replay(trades, start) walks the real ledger from a start date; bootstrap() resamples whole calendar months of trades
(keeps trade frequency and within-month clustering) to estimate pass/breach odds over a horizon.
CLI: python challenge_sim.py ledger.csv --risk 25 37.5 50 --horizon 365 --n 5000
"""
import numpy as np, pandas as pd, argparse
INIT=5000.0; FLOOR=4600.0; DAILY=200.0; TARGETS=(400.0,200.0); MIN_DAYS=2; INACTIVE=60
def _phase(tr, risk, target, conservative=True):
    """tr: trades sorted by entry, entry/exit as datetime64, R. Returns ('pass'|'breach'|'open', end_time, n_trades_used)."""
    bal=INIT; days=set(); open_=[]; last_trade=None
    ev=[]
    for i,(e,x,r) in enumerate(zip(tr.entry.values,tr.exit.values,tr.R.values)):
        ev.append((e,0,i)); ev.append((x,1,i))
    ev.sort(key=lambda z:(z[0],-z[1]))       # closes before opens at the same timestamp
    day_loss={}; 
    for t,kind,i in ev:
        d=pd.Timestamp(t).normalize()
        if last_trade is not None and (pd.Timestamp(t)-last_trade).days>INACTIVE and not open_:
            return 'breach',t,i                 # inactivity deactivation
        if kind==0:
            open_.append(i); last_trade=pd.Timestamp(t)
            if conservative and bal-risk*len(open_)<FLOOR: return 'breach',t,i
            if conservative and day_loss.get(d,0)+risk*len(open_)>DAILY: return 'breach',t,i
        else:
            if i not in open_: continue
            open_.remove(i); pnl=tr.R.values[i]*risk; bal+=pnl; days.add(d); last_trade=pd.Timestamp(t)
            if pnl<0: day_loss[d]=day_loss.get(d,0)-pnl
            if bal<FLOOR or day_loss.get(d,0)>DAILY: return 'breach',t,i
            if bal-INIT>=target and len(days)>=MIN_DAYS and not open_: return 'pass',t,i
    return 'open',None,len(tr)
def run_challenge(tr, risk, conservative=True):
    tr=tr.sort_values('entry').reset_index(drop=True); res=[]
    r1,t1,_=_phase(tr,risk,TARGETS[0],conservative)
    if r1!='pass': return dict(result='P1_'+r1, days=None)
    tr2=tr[tr.entry>t1].reset_index(drop=True)
    r2,t2,_=_phase(tr2,risk,TARGETS[1],conservative)
    start=tr.entry.iloc[0]
    return dict(result='PASS' if r2=='pass' else 'P2_'+r2, days=(pd.Timestamp(t2)-pd.Timestamp(start)).days if r2=='pass' else None)
def replay(trades, risk, starts=None, horizon=365, conservative=True):
    """Start a challenge at each month start in the ledger; trades after start+horizon are ignored."""
    t=trades.copy(); t['entry']=pd.to_datetime(t.entry); t['exit']=pd.to_datetime(t.exit)
    starts=starts or pd.date_range(t.entry.min().normalize(),t.entry.max()-pd.Timedelta(days=horizon),freq='MS')
    out=[]
    for s in starts:
        w=t[(t.entry>=s)&(t.entry<s+pd.Timedelta(days=horizon))]
        out.append(dict(start=s,**(run_challenge(w,risk,conservative) if len(w) else dict(result='no_trades',days=None))))
    return pd.DataFrame(out)
def bootstrap(trades, risk, horizon=365, n=5000, seed=0, conservative=True):
    t=trades.copy(); t['entry']=pd.to_datetime(t.entry); t['exit']=pd.to_datetime(t.exit)
    t['m']=t.entry.dt.to_period('M'); months=sorted(t.m.unique()); groups={m:g for m,g in t.groupby('m')}
    allm=pd.period_range(months[0],months[-1],freq='M'); rng=np.random.default_rng(seed); nm=int(np.ceil(horizon/30.4))
    res=[]
    for k in range(n):
        pick=rng.choice(len(allm),nm); parts=[]
        base=pd.Timestamp('2030-01-01')
        for j,pi in enumerate(pick):
            m=allm[pi]
            if m not in groups: continue
            g=groups[m].copy(); off=(base+pd.DateOffset(months=j))-m.start_time
            g['entry']=g.entry+off; g['exit']=g.exit+off; parts.append(g)
        if not parts: res.append('no_trades'); continue
        res.append(run_challenge(pd.concat(parts),risk,conservative)['result'])
    s=pd.Series(res).value_counts(normalize=True)
    return dict(pass_=float(s.get('PASS',0)), breach=float(sum(v for k,v in s.items() if 'breach' in k)),
                unfinished=float(sum(v for k,v in s.items() if k.endswith('open') or k=='no_trades')))
def iid_check(edge=0.10, per_year=250, years=1, risk=25, n=2000, seed=1):
    """Sanity check: iid +/-1 R trades with mean `edge`, one per business day."""
    rng=np.random.default_rng(seed); out=[]
    for k in range(n):
        d=pd.bdate_range('2030-01-01',periods=per_year*years); p=(1+edge)/2
        R=np.where(rng.random(len(d))<p,1.0,-1.0)
        tr=pd.DataFrame(dict(entry=d+pd.Timedelta(hours=10),exit=d+pd.Timedelta(hours=18),R=R))
        out.append(run_challenge(tr,risk)['result'])
    s=pd.Series(out).value_counts(normalize=True); return s.round(3).to_dict()
if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('ledger'); ap.add_argument('--risk',nargs='+',type=float,default=[25,37.5,50])
    ap.add_argument('--horizon',type=int,default=365); ap.add_argument('--n',type=int,default=3000); a=ap.parse_args()
    T=pd.read_csv(a.ledger)
    for r in a.risk:
        b=bootstrap(T,r,a.horizon,a.n); rp=replay(T,r,horizon=a.horizon).result.value_counts(normalize=True).round(3).to_dict()
        print(f'risk ${r}: bootstrap pass {b["pass_"]:.1%} breach {b["breach"]:.1%} unfinished {b["unfinished"]:.1%} | replay {rp}')
