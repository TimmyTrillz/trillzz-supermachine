"""Thread D variable-risk challenge simulator (mirrors challenge_sim v2 rules + Search A's engine limits).
A sizing rule is a function rule(state) -> risk $, state has phase, bal, floor, losses_in_row, remaining, recent_absR."""
import numpy as np, pandas as pd, sys
sys.path.insert(0,'/mnt/project-files/strategy-research/shared'); import challenge_sim as CS
MTOT=[0,0,0.0]
INIT=5000.; FLOOR=4600.; DAILY=200.; TGT=(400.,200.); OPEN_CAP=150.; DBUF=40.; FBUF=50.
def _bdays(t,n): return np.busday_offset(t.astype('datetime64[D]'),n,roll='forward')
def phase(E,X,R,S,rule,maxopen_fn,ph,start,end,floating='none',funded=False,inactivity=False,maint=None):
    """funded: reward eligibility every 10 business days anchored to the FIRST funded trade (TB04 fix), scheduled
    independently of later trades; paid at the first moment on/after eligibility with no open position (request/approval
    delay not modelled: receipt date unknown). payouts = list of (eligible_date, paid_time, amount)."""
    ev=sorted([(E[i],1,i) for i in range(len(E))]+[(X[i],0,i) for i in range(len(E))])
    bal=INIT; days=set(); open_={}; last=start; cur=None; dsb=INIT; lir=0; absr=[]; syms={}; payouts=[]; elig=None
    mlog=MTOT        # maintenance trades done, failed attempts, cost $ (module accumulator)
    def do_maint(upto):
        # engine-aware keep-alive: after 45 idle days (since last EXECUTED entry/exit) try a min-lot trade each weekday
        nonlocal bal,last
        pf,cost,rng=maint
        while (upto-last)/np.timedelta64(1,'D')>45:
            a=np.busday_offset((last+np.timedelta64(45,'D')).astype('datetime64[D]'),0,roll='forward').astype('datetime64[ns]')+np.timedelta64(10,'h')
            while a<upto and rng.random()<pf: mlog[1]+=1; a=np.busday_offset(a.astype('datetime64[D]'),1,roll='forward').astype('datetime64[ns]')+np.timedelta64(10,'h')
            if a>=upto: return
            if (a-last)/np.timedelta64(1,'D')>60: return
            c=cost+rng.normal(0,0.20); bal-=c; mlog[0]+=1; mlog[2]+=c; days.add(a.astype('datetime64[D]')); last=a
    for t,k,i in ev:
        if t<start: continue
        if t>=end: break
        if maint is not None: do_maint(t)
        if inactivity and (t-last)/np.timedelta64(1,'D')>60 and not (k==0 and i in open_): return 'inactive',last+np.timedelta64(60,'D'),payouts
        d=t.astype('datetime64[D]')
        if d!=cur: cur=d; dsb=bal
        if funded and elig is not None and d>=elig and not open_:
            if bal>INIT: payouts.append((elig,t,(bal-INIT)*0.8)); bal=INIT; dsb=bal
            while elig<=d: elig=_bdays(elig,10)
        if k==1:
            st=dict(phase=ph,bal=bal,lir=lir,remaining=(TGT[ph] if ph<2 else 1e9)-(bal-INIT),absr=absr)
            r=rule(st); orisk=sum(open_.values())
            if len(open_)>=maxopen_fn(r) or S[i] in syms.values() or orisk+r>OPEN_CAP or (dsb-bal)+orisk+r>DAILY-DBUF or bal-orisk-r<FLOOR+FBUF: continue
            open_[i]=r; syms[i]=S[i]; last=t
            if funded and elig is None: elig=_bdays(t,10)
            if floating=='stop' and (dsb-(bal-orisk-r)>DAILY or bal-orisk-r<FLOOR): return 'breach',t,payouts
        else:
            if i not in open_: continue
            r=open_.pop(i); syms.pop(i); bal+=R[i]*r; days.add(d); last=t
            lir=lir+1 if R[i]<0 else 0; absr=(absr+[abs(R[i])])[-20:]
            eq=bal-(sum(open_.values()) if floating=='stop' else 0)
            if dsb-eq>DAILY or eq<FLOOR: return 'breach',t,payouts
            if ph<2 and bal-INIT>=TGT[ph] and len(days)>=2 and not open_: return 'pass',t,payouts
    if maint is not None: do_maint(end)
    if inactivity and (end-last)/np.timedelta64(1,'D')>60 and not open_: return 'inactive',last+np.timedelta64(60,'D'),payouts
    return 'open',None,payouts
def challenge(tr,rule,maxopen_fn,start,end,floating='none',funded_days=180,inactivity=False,maint=None):
    E=tr.entry.values; X=tr.exit.values; R=tr.R.values; S=tr.sym.values; kw=dict(inactivity=inactivity,maint=maint)
    a,t1,_=phase(E,X,R,S,rule,maxopen_fn,0,start,end,floating,**kw)
    if a!='pass': return dict(result='P1_'+a,days=np.nan,payouts=0.,first_pay_days=np.nan)
    b,t2,_=phase(E,X,R,S,rule,maxopen_fn,1,t1+np.timedelta64(1,'s'),end,floating,**kw)
    if b!='pass': return dict(result='P2_'+b,days=np.nan,payouts=0.,first_pay_days=np.nan,p1_days=(t1-start)/np.timedelta64(1,'D'))
    _,_,p=phase(E,X,R,S,rule,maxopen_fn,2,t2+np.timedelta64(1,'s'),min(end,t2+np.timedelta64(funded_days,'D')),floating,funded=True,**kw)
    fp=(p[0][1]-start)/np.timedelta64(1,'D') if p else np.nan
    return dict(result='PASS',days=(t2-start)/np.timedelta64(1,'D'),payouts=sum(x[2] for x in p),first_pay_days=fp,p1_days=(t1-start)/np.timedelta64(1,'D'))
def keepalive(tr,start,end,cost_R=0.0):
    """Insert a 0R keep-alive trade whenever 50 days pass without an entry (models the EA's minimum trade)."""
    e=np.sort(tr.entry.values); add=[]; last=start
    for x in list(e)+[end]:
        while (x-last)/np.timedelta64(1,'D')>50: last=last+np.timedelta64(50,'D'); add.append(last)
        last=max(last,x)
    if not add: return tr
    k=pd.DataFrame(dict(entry=add,exit=[a+np.timedelta64(2,'h') for a in add],R=-abs(cost_R),sym='KEEPALIVE'))
    return pd.concat([tr,k]).sort_values('entry').reset_index(drop=True)
def boot(tr,rule,maxopen_fn,horizon=365,n=500,seed=0,floating='none',keep=True,ka_cost_R=0.0):
    """keep=True inserts keep-alive trades costing ka_cost_R each (in units of the stream's R); keep=False applies the
    60-day inactivity rule (no open position counts only if a position is closing)."""
    rng=np.random.default_rng(seed); rows=[]
    st=np.datetime64('2040-01-01'); en=st+np.timedelta64(horizon,'D')
    for _ in range(n):
        s=CS.resample(tr,horizon,3,rng)
        if 'sym' not in s: s['sym']='x'
        s=s[['entry','exit','R','sym']]
        if keep: s=keepalive(s,st,en,ka_cost_R)
        rows.append(challenge(s,rule,maxopen_fn,st,en,floating,inactivity=not keep))
    df=pd.DataFrame(rows); r=df.result; N=len(df)
    p1=(~r.str.startswith('P1_')).mean()
    se=lambda p: float(np.sqrt(p*(1-p)/N))
    return dict(N=N,p1_pass=p1,p2_cond=((r=='PASS').mean()/p1 if p1>0 else np.nan),pass_=(r=='PASS').mean(),pass_se=se((r=='PASS').mean()),
                breach=r.str.endswith('breach').mean(),inactive=r.str.endswith('inactive').mean(),unfinished=r.str.endswith('open').mean(),
                median_days=df.days.median(),payout14=float((df.first_pay_days<=14).mean()),exp_net=df.payouts.mean()-32.99)
