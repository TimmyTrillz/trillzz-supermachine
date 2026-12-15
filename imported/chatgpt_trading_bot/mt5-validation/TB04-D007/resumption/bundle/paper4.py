"""SENTINEL v4. Offline D003 paper experiment. No live API or order path.
The SQLite file plays a mock external service, never a real source of authority.
Parent supplies a complete stream and a trusted receipt head outside worker state.
"""
import hashlib,json,sqlite3
from pathlib import Path
from contextlib import contextmanager
class Hold(Exception):pass
def need(ok,why):
    if not ok:raise Hold(why)
def enc(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False)
def sha(v):return hashlib.sha256(enc(v).encode()).hexdigest()
def num(x):return type(x) is int
cfg=json.loads(Path(__file__).with_name('D003.json').read_bytes())
t0=cfg['events'][0][0]
C={k:v for k,v in cfg.items() if k not in ('events','filledEntry')}
need(C['pointValueCents']*C['priceScale']==100*C['baseUnits'] and C['lots']*C['contractUnitsPerLot']==C['baseUnits'],'units')
need(C['otherFeesCents']==C['swapCents']==C['latencyMs']==0,'scope')
def event(n,t,op,**kw):
    return dict(seq=n,ms=t,op=op,**kw)
def quote(n,t,b,a,**kw):
    x=dict(bid=b,ask=a,source=t,online=True,executable=True,fresh=True)
    x.update(kw)
    return event(n,t,'quote',**x)
def tape():
    # No expected prices, decisions, refusal reasons or close reports fed to the model.
    a=cfg['events']
    return [quote(1,a[0][0],*a[0][2:]),event(2,a[1][0],'buy'),
            event(3,a[2][0],'request_close'),quote(4,a[3][0],*a[3][2:]),
            quote(5,a[5][0],*a[5][2:]),event(6,a[6][0],'request_close')]
def validate(data):
    last=-1;src=-1
    for n,x in enumerate(data,1):
        need(num(x['seq']) and x['seq']==n and num(x['ms']) and x['ms']>=last and x['ms']>=0,'stream sequence/time')
        last=x['ms']
        if x['op']=='quote':
            need(set(x)==set(quote(0,0,0,0)),'quote schema')
            need(all(num(x[k]) for k in ('source','ask','bid')) and 0<x['bid']<x['ask'],'bad quote')
            need(x['online'] is True and x['fresh'] is True and type(x['executable']) is bool,'offline or marked stale')
            need(0<=x['source'] and src<=x['source']<=last and last-x['source']<=C['maxQuoteAgeMs'],'stale/future/source order')
            src=x['source']
        else:
            need(set(x)=={'op','seq','ms'} and x['op'] in ('buy','request_close'),'command')
def receipt(x,side,px,fee,remaining,gross):
    intent='D003/'+side
    return dict(intent=intent,execution='mock/'+intent,stream_seq=x['seq'],time_ms=x['ms'],
                clock='UTC epoch ms',side=side,units=C['baseUnits'],symbol=C['symbol'],status='filled',
                fills=[dict(price=px,units=C['baseUnits'],fee_cents=fee)],remaining=remaining,gross=gross)
def project(data,records,allow_latest=False):
    """Rebuild from complete facts. No past quote is eligible for a new effect."""
    validate(data)
    cash=C['initialCashCents'];p=None;q=None;pending=False;ledger=[];verified=[];proposed=None
    def log(x,kind,price=None,fee=0,gross=None,net=None):
        eq=cash+((q['bid']-p['px'])*C['pointValueCents'] if p else 0)
        ledger.append(dict(seq=len(ledger)+1,source_seq=x['seq'],ms=x['ms'],kind=kind,price=price,
                           fee=fee,gross=gross,net=net,cash=cash,equity=eq,pending=pending,
                           remaining=C['baseUnits'] if p else 0))
    for x in data:
        n=x['seq'];t=x['ms'];op=x['op'];effect=None
        if op=='quote':
            q=x
            if p and q['bid']<=C['stop']:pending=True
            log(x,'quote')
            if pending and q['executable']:
                px=q['bid']-C['slippagePoints']['stopBidMinus']
                need(px>0,'invalid fill')
                effect=receipt(x,'sell',px,C['exitCommissionCents'],0,(px-p['px'])*C['pointValueCents'])
        elif op=='buy':
            need(not p and not verified and q and q['executable'] and t-q['source']<=C['maxQuoteAgeMs'],'entry scope')
            px=q['ask']+C['slippagePoints']['entryAskPlus']
            need(q['ask']-q['bid']<=C['maxEntrySpreadPoints'] and q['bid']>C['stop'],'entry market')
            effect=receipt(x,'buy',px,C['entryCommissionCents'],C['baseUnits'],0)
        else:
            if not p:log(x,'flat_refusal')
            elif t-q['source']>C['maxQuoteAgeMs']:log(x,'stale_refusal')
            elif pending:log(x,'protective_pending')
            elif t-p['ms']<C['discretionaryHoldMs']:log(x,'hold_refusal')
            else:raise Hold('voluntary fill unsupported')
        if effect is None:continue
        if n in records:
            need(enc(records[n])==enc(effect),'receipt mismatch')
        elif allow_latest and n==len(data):
            proposed=effect
        elif op=='buy':raise Hold('unresolved entry')
        else:continue  # observed stop without a fill is latched
        verified.append(n)
        fill=effect['fills'][0];fee=fill['fee_cents']
        cash+=effect['gross']-fee
        if op=='buy':
            p=dict(px=px,ms=t);log(x,'buy',px,fee)
        else:
            p=None;pending=False;log(x,'protective_sell',px,fee,effect['gross'],effect['gross']-fee-C['entryCommissionCents'])
    need(sorted(records)==[i for i in verified if not proposed or i!=proposed['stream_seq']],'orphan receipt')
    return dict(ledger=ledger,pending=pending,remaining=C['baseUnits'] if p else 0,cash=cash),proposed
@contextmanager
def db(path,create=False):
    c=None
    try:
        c=sqlite3.connect(Path(path).resolve().as_uri()+('?mode=rwc' if create else '?mode=rw'),uri=True,isolation_level=None,timeout=8)
        c.execute('PRAGMA synchronous=FULL');c.execute('BEGIN IMMEDIATE')
        yield c
    except (sqlite3.Error,KeyError,ValueError,TypeError,IndexError,OSError,AttributeError) as e:
        raise Hold('unavailable or invalid mock history') from e
    finally:
        if c is not None:c.close()
def origin(path):
    with Path(path).open('xb'):pass
    with db(path,True) as c:
        c.execute('CREATE TABLE feed(n INTEGER PRIMARY KEY, body TEXT NOT NULL)')
        c.execute('CREATE TABLE deals(n INTEGER PRIMARY KEY,intent TEXT UNIQUE,body TEXT NOT NULL)')
        c.execute('CREATE TABLE certified(id INTEGER PRIMARY KEY CHECK(id=1),body TEXT NOT NULL)')
        certify(c,[],{},dict(remaining=0,cash=C['initialCashCents']))
        c.commit()
def facts(c,admitting=False):
    data=[]
    for n,b in c.execute('SELECT n,body FROM feed ORDER BY n'):
        x=json.loads(b);need(n==x['seq'] and enc(x)==b,'source identity');data.append(x)
    records={}
    for n,i,b in c.execute('SELECT n,intent,body FROM deals ORDER BY n'):
        r=json.loads(b);need(i==r['intent'] and enc(r)==b,'receipt identity');records[n]=r
    if admitting and data and data[-1]['op']=='buy' and len(data) not in records:
        status,_=project(data[:-1],records)
    else:status,_=project(data,records)
    need(c.execute('SELECT id,body FROM certified').fetchall()==[(1,enc(proof(data,records,status)))],'lost or conflicting authority statement')
    return data,records
def certify(c,data,records,status):
    # Mock service commits its own coverage assertion in the same transaction.
    # The worker must never issue one by looking at an empty receipt directory.
    c.execute('INSERT OR REPLACE INTO certified VALUES (1,?)',(enc(proof(data,records,status)),))
def proof(data,records,status):
    return dict(clock='UTC epoch ms',scope=sha(C),through=len(data),through_ms=data[-1]['ms'] if data else -1,
               complete=True,feed=sha(data),history=sha(records),remaining=status['remaining'],
               cash=status['cash'],intent='D003/sell',final='filled' if any(x['side']=='sell' for x in records.values()) else 'no_fill_through_watermark')
def mock_issue(path,expected):
    # Test parent only. Never use a worker copy to issue its own trust anchor.
    with db(path) as c:
        data,records=facts(c)
        need(enc(data)==enc(expected),'upstream evidence missing')
        s,_=project(data,records)
        return proof(data,records,s)
def compare(c,data,head):
    seen,records=facts(c)
    need(enc(seen)==enc(data),'incomplete stream or competing revision')
    status,_=project(seen,records)
    need(enc(proof(seen,records,status))==enc(head),'unconfirmed, stale or conflicting checkpoint')
    return status,records
def recover(path,data,head):
    with db(path) as c:
        s,_=compare(c,data,head)
        return s  # observation only, never emit or reissue a fill
def deliver(path,history,head,x,now,hook=lambda tag:None):
    # Mock authority accepts one newly delivered event. One worker may race on a given head.
    need(num(now) and isinstance(x,dict) and now==x.get('ms'),'no historical execution')
    with db(path) as c:
        previous,records=compare(c,history,head)
        data=history+[x];validate(data)
        # Refuse a competing request before it can pollute the observation log.
        # Quote events always persist before any stop computation.
        if x['op']=='buy':project(data,records,True)
        hook('before_ingest')
        c.execute('INSERT INTO feed VALUES (?,?)',(x['seq'],enc(x)))
        certify(c,data,records,previous)
        c.commit()
    hook('after_ingest')
    with db(path) as c:
        seen,actual=facts(c,admitting=True)
        need(enc(seen)==enc(data) and enc(actual)==enc(records),'concurrent change')
        status,fill=project(seen,actual,True)
        hook('before_reservation')
        if fill:
            c.execute('INSERT INTO deals VALUES (?,?,?)',(x['seq'],fill['intent'],enc(fill)))
            actual[x['seq']]=fill
        certify(c,seen,actual,status)
        hook('before_effect_commit')
        c.commit()
    hook('after_effect_commit')
    return status
if __name__=='__main__':
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)/'mock';origin(path);data=[]
        for x in tape():
            deliver(path,data,mock_issue(path,data),x,x['ms'])
            data.append(x)
        print(json.dumps(recover(path,data,mock_issue(path,data)),indent=2))
