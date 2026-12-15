import csv,sys,collections,os
out=r'C:/Users/joshp/trillzz-shared/ea_test_A/out'
def rd(n):
    p=f'{out}/{n}'
    with open(p+'/paper_log.csv',newline='') as f: L=list(csv.DictReader(f))
    A=[x.strip() for x in open(p+'/acted.csv') if x.strip()]
    S=open(p+'/state.csv').read().split('\n')
    return L,A,S
def show(n,prev=None,seedstate=None):
    L,A,S=rd(n); print(f'== {n}: {len(L)} log rows, {L[0]["server_time"]} .. {L[-1]["server_time"]}')
    c=collections.Counter()
    for r in L:
        note=r['note']
        if r['event'] in('OPEN','INIT'): note=''
        if r['event']=='SKIP' and note.startswith('min lot'): note='min lot risk'
        c[(r['event'],r['module'],note)]+=1
    for k,v in sorted(c.items()): print(f'  {v:6d}  {k}')
    print('  INIT note:',[r['note'] for r in L if r['event']=='INIT'])
    print('  final state header:',S[0].strip(),'| open positions at end:',len([x for x in S[1:] if x.strip()]))
    print('  acted ids:',len(A),'duplicates inside file:',len(A)-len(set(A)))
    pnl=sum(float(r['pnl']) for r in L if r['event']=='CLOSE'); print('  sum of CLOSE pnl: %.2f'%pnl,' min balance:',min(float(r['balance']) for r in L),' min equity:',min(float(r['equity']) for r in L))
    ex=[float(r['pnl']) for r in L if r['event']=='CLOSE' and r['note']=='stop'];
    if ex: print('  stop losses: n=%d worst=%.2f'%(len(ex),min(ex)))
    byd=collections.defaultdict(float)
    for r in L:
        if r['event']=='CLOSE': byd[r['server_time'][:10]]+=float(r['pnl'])
    if byd: d=min(byd,key=byd.get); print('  worst closed day: %s %.2f; days with closes: %d'%(d,byd[d],len(byd)))
    o=collections.Counter((r['symbol'],r['module'],r['server_time'][:13]) for r in L if r['event']=='OPEN'); print('  same symbol opened twice in one hour:',[k for k,v in o.items() if v>1][:10])
    if prev:
        pL,pA,pS=rd(prev); new=A[len(pA):]; print('  acted file starts with previous ids:',A[:len(pA)]==pA,'| new ids:',len(new),'| previous ids repeated in new part:',len(set(new)&set(pA)))
        print('  previous final header:',pS[0].strip()); print('  first rows:'); [print('   ',','.join(r.values())) for r in L[:8]]
        po={(r['symbol'],r['module'],r['server_time'][:13]) for r in pL if r['event']=='OPEN'}; print('  opened in same symbol+hour as previous run:',len(po&set(o)))
for a in sys.argv[1:]:
    n,_,p=a.partition(':'); show(n,p or None)
