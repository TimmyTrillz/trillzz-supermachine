"""Thread D variable-risk challenge simulator (mirrors challenge_sim v2 rules + Search A's engine limits).
A sizing rule is a function rule(state) -> risk $, state has phase, bal, floor, losses_in_row, remaining, recent_absR."""
import numpy as np, pandas as pd, sys
sys.path.insert(0,'/mnt/project-files/strategy-research/shared'); import challenge_sim as CS
INIT=5000.; FLOOR=4600.; DAILY=200.; TGT=(400.,200.); OPEN_CAP=150.; DBUF=40.; FBUF=50.
def phase(E,X,R,S,rule,maxopen_fn,ph,start,end,floating='none',funded=False):
    ev=sorted([(E[i],1,i) for i in range(len(E))]+[(X[i],0,i) for i in range(len(E))])
    bal=INIT; days=set(); open_={}; last=start; cur=None; dsb=INIT; lir=0; absr=[]; syms={}; payouts=0.; next_pay=start+np.timedelta64(14,'D')
    for t,k,i in ev:
        if t<start: continue
        if t>=end: break
        d=t.astype('datetime64[D]')
        if d!=cur: cur=d; dsb=bal
        if funded and t>=next_pay and not open_:
            if bal>INIT: payouts+=(bal-INIT)*0.8; bal=INIT; dsb=bal
            next_pay=t+np.timedelta64(14,'D')
        if k==1:
            st=dict(phase=ph,bal=bal,lir=lir,remaining=(TGT[ph] if ph<2 else 1e9)-(bal-INIT),absr=absr)
            r=rule(st); orisk=sum(open_.values())
            if len(open_)>=maxopen_fn(r) or S[i] in syms.values() or orisk+r>OPEN_CAP or (dsb-bal)+orisk+r>DAILY-DBUF or bal-orisk-r<FLOOR+FBUF: continue
            open_[i]=r; syms[i]=S[i]; last=t
            if floating=='stop' and (dsb-(bal-orisk-r)>DAILY or bal-orisk-r<FLOOR): return 'breach',t,payouts
        else:
            if i not in open_: continue
            r=open_.pop(i); syms.pop(i); bal+=R[i]*r; days.add(d); last=t
            lir=lir+1 if R[i]<0 else 0; absr=(absr+[abs(R[i])])[-20:]
            eq=bal-(sum(open_.values()) if floating=='stop' else 0)
            if dsb-eq>DAILY or eq<FLOOR: return 'breach',t,payouts
            if ph<2 and bal-INIT>=TGT[ph] and len(days)>=2 and not open_: return 'pass',t,payouts
    return 'open',None,payouts
def challenge(tr,rule,maxopen_fn,start,end,floating='none',funded_days=180):
    E=tr.entry.values; X=tr.exit.values; R=tr.R.values; S=tr.sym.values
    a,t1,_=phase(E,X,R,S,rule,maxopen_fn,0,start,end,floating)
    if a!='pass': return dict(result='P1_'+a,days=np.nan,payouts=0.)
    b,t2,_=phase(E,X,R,S,rule,maxopen_fn,1,t1+np.timedelta64(1,'s'),end,floating)
    if b!='pass': return dict(result='P2_'+b,days=np.nan,payouts=0.)
    _,_,p=phase(E,X,R,S,rule,maxopen_fn,2,t2+np.timedelta64(1,'s'),min(end,t2+np.timedelta64(funded_days,'D')),floating,funded=True)
    return dict(result='PASS',days=(t2-start)/np.timedelta64(1,'D'),payouts=p)
def keepalive(tr,start,end):
    """Insert a 0R keep-alive trade whenever 50 days pass without an entry (models the EA's minimum trade)."""
    e=np.sort(tr.entry.values); add=[]; last=start
    for x in list(e)+[end]:
        while (x-last)/np.timedelta64(1,'D')>50: last=last+np.timedelta64(50,'D'); add.append(last)
        last=max(last,x)
    if not add: return tr
    k=pd.DataFrame(dict(entry=add,exit=[a+np.timedelta64(2,'h') for a in add],R=0.0,sym='KEEPALIVE'))
    return pd.concat([tr,k]).sort_values('entry').reset_index(drop=True)
def boot(tr,rule,maxopen_fn,horizon=365,n=500,seed=0,floating='none'):
    rng=np.random.default_rng(seed); rows=[]
    st=np.datetime64('2040-01-01'); en=st+np.timedelta64(horizon,'D')
    for _ in range(n):
        s=CS.resample(tr,horizon,3,rng)
        if 'sym' not in s: s['sym']='x'
        s=keepalive(s[['entry','exit','R','sym']],st,en)
        rows.append(challenge(s,rule,maxopen_fn,st,en,floating))
    df=pd.DataFrame(rows); r=df.result
    return dict(pass_=(r=='PASS').mean(),breach=r.str.endswith('breach').mean(),unfinished=r.str.endswith('open').mean(),
                median_days=df.days.median(),exp_net=df.payouts.mean()-32.99)
