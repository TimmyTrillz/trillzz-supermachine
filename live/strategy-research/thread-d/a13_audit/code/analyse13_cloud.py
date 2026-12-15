import csv,sys,collections as C,re
from datetime import datetime as DT
O='/mnt/project-files/strategy-research/thread-d/a13_audit/evidence/out'; T=lambda s:DT.strptime(s,'%Y.%m.%d %H:%M:%S')
def rd(n):
    p=f'{O}/{n}/'; L=list(csv.DictReader(open(p+'paper_log.csv',newline=''))); A=[x.strip() for x in open(p+'acted.csv') if x.strip()]
    return L,A,open(p+'state.csv').read().split('\n')
def note(r):
    n=r['note']
    if r['event'] in('OPEN','INIT','FROZEN'): return ''
    return 'min lot risk' if n.startswith('min lot') else n
PV=lambda s,px:100000.0 if s!='USDJPY' else 100000.0/px
def show(a):
    n,_,prev=a.partition(':'); L,A,S=rd(n)
    print(f'== {n}: {len(L)} rows {L[0]["server_time"]} .. {L[-1]["server_time"]}')
    for k,v in sorted(C.Counter((r['event'],r['module'],note(r)) for r in L).items()): print(f'  {v:6d}  {k}')
    print('  state:',S[0],'| open at end:',[x for x in S[1:] if x.strip()])
    print('  acted ids',len(A),'duplicates',len(A)-len(set(A)),'| min balance',min(float(r['balance']) for r in L),'min equity',min(float(r['equity']) for r in L))
    fz=[r for r in L if 'FROZEN' in r['event']]; print('  frozen rows:'); [print('   ',r['server_time'],r['event'],r['note']) for r in fz]
    op={};res=C.Counter();wait=[];lossrows=[];allst=0;pend={}
    for r in L:
        k=(r['symbol'],r['module'])
        if r['event']=='PEND':
            pend.setdefault(k,[]).append(r); 
        if r['event']=='OPEN': op[k]=r
        if r['event']=='CLOSE' and r['note']=='stop':
            allst+=1; o=op.get(k)
            if o is None: lossrows.append((float(r['pnl']),r['server_time'],k,'opened in previous run')); continue
            st=float(re.search(r'stop=([\d.]+)',o['note'])[1]); sd=int(r['side']); pt=.001 if 'JPY' in k[0] else .00001
            over=sd*(st-float(r['price']))/pt   # points beyond stop, incl 3 slippage points
            lossrows.append((float(r['pnl']),r['server_time'],k,f'lots {r["lots"]} held {T(r["server_time"])-T(o["server_time"])} fill {over:.0f} pts past stop, of which 3 simulated slippage, {over-3:.0f} price jump; commission {14*float(r["lots"]):.2f}'))
    lossrows.sort(); print('  stops:',allst,'worst:'); [print('   ',x) for x in lossrows[:5]]
    risk=5 if n in('run3','run4') else 37.5
    print(f'  stopped losses above ${risk}:',[x for x in lossrows if x[0]<-risk-1e-9])
    print('  D1 wiring rows:'); [print('   ',r['server_time'],r['event'],'side',r['side'],r['price'],r['pnl'],note(r)) for r in L if r['module']=='wiring_test']
    # pending resolution: FIFO not identified in the log, so count
    tp=[r for r in L if r['event']=='PEND']; aset=set(A)
    lost=[]
    for r in tp:
        t=T(r['server_time']); 
        if r['module']!='TEST_pressure': continue
        import datetime as d
        # id uses the closed bar's open time: last H1 bar that closed at/before the PEND time (gaps make this approximate)
        b=t.replace(minute=0,second=0)-d.timedelta(hours=1); cand=[b-d.timedelta(hours=h) for h in range(0,80)]
        if not any(f'TEST_pressure|{r["symbol"]}|{c:%Y.%m.%d %H:%M}' in aset for c in cand[:1]) and t.weekday()!=0: lost.append((r['server_time'],r['symbol'],r['note']))
    print('  PEND ids never decided:',len(lost),lost[-12:])
    oc=C.Counter((r['symbol'],r['module'],r['server_time'][:13]) for r in L if r['event']=='OPEN'); print('  >1 open per symbol per hour:',[k for k,v in oc.items() if v>1][:10])
    byd=C.defaultdict(float)
    for r in L:
        if r['event']=='CLOSE': byd[r['server_time'][:10]]+=float(r['pnl'])
    if byd: m=min(byd,key=byd.get); print('  worst closed day',m,round(byd[m],2),'| days with closes',len(byd),'| sum pnl',round(sum(byd.values()),2))
    if prev:
        pL,pA,pS=rd(prev); print(f'  RESUME from {prev}: prev header {pS[0]} | INIT {L[0]["note"]}'); new=A[len(pA):]
        print('   old ids kept as prefix',A[:len(pA)]==pA,'| new',len(new),'| old ids repeated',len(set(new)&set(pA)))
        print('   first rows:'); [print('    ',','.join(r.values())) for r in L[:7]]
        end=pL[-1]['server_time']; ov=[r for r in L if r['server_time']<=end]; po={k for r in pL if r['event']=='OPEN' for k in [(r['symbol'],r['module'],r['server_time'][:13])]}
        print('   rows inside the replayed period:',len(ov),'| opens in it:',[(r['server_time'],r['symbol'],r['module']) for r in ov if r['event']=='OPEN'],'| same symbol+hour as before:',len(po&set(oc)))
for a in sys.argv[1:]: show(a)
