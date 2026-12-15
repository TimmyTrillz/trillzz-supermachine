"""Step 7: reconcile signal ids (acted.csv) with terminal events (paper_log.csv).
Identity per run: new acted ids == strategy OPENs + strategy SKIPs that mark acted
(every SKIP except 'stale quote', which returns without marking). Keep-alive has no id.
Also: no duplicate ids, no id repeated from the seed, PEND accounting."""
import csv,sys,collections as C
O=sys.argv[1]; runs=sys.argv[2:]
def rd(n):
    L=list(csv.DictReader(open(f'{O}/{n}/paper_log.csv',newline='')))
    A=[x.strip() for x in open(f'{O}/{n}/acted.csv') if x.strip()]
    return L,A
print('run,seed,rows,acted_total,acted_new,dup_ids,seed_ids_repeated,strategy_open,strategy_skip_marked,stale_skip,identity_ok,pend,pend_resolved_or_open_at_end')
for spec in runs:
    n,_,seed=spec.partition(':'); L,A=rd(n); pA=rd(seed)[1] if seed else []
    new=A[len(pA):] if A[:len(pA)]==pA else None
    strat=[r for r in L if r['module'] not in ('','keepalive')]
    op=sum(r['event']=='OPEN' for r in strat); sk=sum(r['event']=='SKIP' and r['note']!='stale quote' for r in strat)
    st=sum(r['event']=='SKIP' and r['note']=='stale quote' for r in strat)
    pend=sum(r['event']=='PEND' for r in strat)
    nn=len(new) if new is not None else -1
    print(','.join(map(str,[n,seed or '-',len(L),len(A),nn,len(A)-len(set(A)),len(set(new or [])&set(pA)),op,sk,st,nn==op+sk,pend,'n/a'])))
