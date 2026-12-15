import csv,re,sys
# F4 check: worst-case loss at the planned stop (+3 pt simulated slippage + commission) must be <= risk
O=sys.argv[1]
for run,risk in [('run1',37.5),('run3',5),('run4',5),('run1_wiring',37.5),('run2_wiring',37.5)]:
    L=list(csv.DictReader(open(f'{O}/{run}/paper_log.csv')))
    worst=0;n=0;over=[]
    for r in L:
        if r['event']!='OPEN' or r['module']=='keepalive': continue
        st=float(re.search(r'stop=([\d.]+)',r['note'])[1]); px=float(r['price']); lots=float(r['lots']); sym=r['symbol']
        pt=.001 if 'JPY' in sym else .00001
        vpp=lots*100000/(st if 'JPY' in sym else 1.0) if sym.startswith('USD') else lots*100000
        # USD-quoted: $ per 1.0 price = lots*100000; USDJPY: lots*100000/price
        if sym=='USDJPY': vpp=lots*100000/st
        loss=(abs(px-st)+3*pt)*vpp+14*lots
        n+=1; worst=max(worst,loss)
        if loss>risk+1e-6: over.append((r['server_time'],sym,lots,round(loss,2)))
    print(run,'opens',n,'worst planned loss',round(worst,2),'risk',risk,'over',over[:5])
