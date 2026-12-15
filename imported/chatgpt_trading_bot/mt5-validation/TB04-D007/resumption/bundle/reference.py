"""Standalone single-position paper reference, v3.1. No trading API. Integer EURUSD prices."""
import json,sqlite3,hashlib,tempfile,sys
from contextlib import contextmanager
from pathlib import Path
from fractions import Fraction
class Hold(Exception):pass
def need(ok,why):
    if not ok:raise Hold(why)
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(x):return hashlib.sha256(enc(x).encode()).hexdigest()
def integer(n):return type(n) is int
def cents(f):
    # Refuse unspecified sub-cent rounding.
    need(f.denominator==1,'sub-cent policy needed')
    return int(f)
def ratios(records):
    pos=fast=exact=0
    for ms,p in records:
        need(integer(ms) and ms>=0 and integer(p),'invalid cycle row')
        pos+=max(0,p)
        if ms<30000:fast+=max(0,p)
        if ms==30000:exact+=max(0,p)
    return dict(positive=pos,strict=fast,inclusive=fast+exact,review=bool(exact),
                warning=bool(pos and 5*fast>=pos),threshold=bool(pos and 10*fast>=3*pos))
fields='fixture symbol units point_scale entry_fee_cents exit_fee_cents exit_slip_points cash_cents'.split()
def config(f):
    c={k:f[k] for k in fields}
    need(c['symbol']=='EURUSD' and type(c['fixture']) is str and c['fixture'],'scope')
    need(all(integer(c[k]) and c[k]>=0 for k in fields[2:]),'invalid cost or size')
    need(c['units']>0 and c['point_scale'] in (10000,100000,1000000) and c['cash_cents']>0,'scale')
    return c
def initial(c):
    return dict(cash=c['cash_cents'],position=None,used=[],last=-1,closed=[],quick=ratios([]))
def project(c,s,i):
    # Pure deterministic consequence of one artificial input, without mutating caller state.
    s=json.loads(enc(s))
    k,t=i['key'],i['ms']
    need(type(k) is str and k and integer(t) and t>=0 and t>s['last'],'key or non-increasing time')
    s['last']=t
    p=s['position']
    if i['action']=='open':
        need(not p and k not in s['used'],'duplicate or occupied')
        side,price,stop=i['side'],i['filled_entry'],i['stop']
        need(all(integer(x) for x in (side,price,stop)) and side in (-1,1) and min(price,stop)>0 and side*(price-stop)>0,'invalid fill')
        s['used'].append(k)
        s['position']=dict(key=k,entry=price,stop=stop,side=side,ms=t,pending=False)
        s['cash']-=c['entry_fee_cents']
        result=dict(kind='open',price=price,fee=c['entry_fee_cents'])
    else:
        need(i['action']=='tick' and p and p['key']==k,'unknown or already closed')
        bid,ask=i['bid'],i['ask']
        need(i['online'] is True and i['fresh'] is True and type(i['executable']) is bool,'no current quote')
        need(integer(bid) and integer(ask) and 0<bid<=ask,'bad market')
        side=p['side'];mark=bid if side==1 else ask
        hit=p['pending'] or side*(mark-p['stop'])<=0
        if not hit or not i['executable']:
            p['pending']=hit
            result=dict(kind='pending' if hit else 'mark',price=mark,fee=0)
        else:
            price=mark-side*c['exit_slip_points']
            need(price>0,'invalid stop price')
            gross=cents(Fraction(side*(price-p['entry'])*c['units']*100,c['point_scale']))
            net=gross-c['entry_fee_cents']-c['exit_fee_cents']
            s['cash']+=gross-c['exit_fee_cents']
            s['closed'].append([t-p['ms'],net]);s['position']=None
            s['quick']=ratios(s['closed'])
            result=dict(kind='close',price=price,fee=c['exit_fee_cents'],gross=gross,net=net)
    return s,result
@contextmanager
def db(path,create=False):
    con=None
    try:
        con=sqlite3.connect(path.resolve().as_uri()+('?mode=rwc' if create else '?mode=rw'),uri=True,timeout=5,isolation_level=None)
        con.execute('PRAGMA synchronous=FULL')
        con.execute('BEGIN IMMEDIATE')
        yield con
    finally:
        if con is not None:con.close() # implicit rollback if unfinished
def witness(folder):
    return folder.parent/(folder.name+'.outside-mock')
def init(folder,c):
    folder.mkdir(exist_ok=False)
    path=witness(folder)
    with path.open('xb'):pass
    with db(path) as w:
        w.execute('CREATE TABLE seals(n INTEGER PRIMARY KEY, h TEXT NOT NULL)')
        w.execute('INSERT INTO seals VALUES(0,?)',(digest(['witness',c]),))
        w.commit()
    for name in ('local','receipts'):
        with db(folder/name,True) as con:
            con.execute('CREATE TABLE header(id TEXT PRIMARY KEY)')
            con.execute('INSERT INTO header VALUES(?)',(digest([name,c]),))
            con.execute('CREATE TABLE events(n INTEGER PRIMARY KEY, body TEXT NOT NULL, done INTEGER NOT NULL)')
            con.commit()
class Paper:
    """Mock receipt writer and controller deliberately on separate SQLite files."""
    def __init__(self,folder,c,hook=lambda point:None):
        self.folder=Path(folder); self.c=config(c);self.hook=hook
    @contextmanager
    def pair(self):
        with db(self.folder/'local') as l,db(self.folder/'receipts') as r:
            for conn,tag in [(l,'local'),(r,'receipts')]:
                need(conn.execute('SELECT id FROM header').fetchall()==[(digest([tag,self.c]),)],'wrong fixture or ledger')
            with db(witness(self.folder)) as w:
                seals=w.execute('SELECT n,h FROM seals ORDER BY n').fetchall()
                records=r.execute('SELECT n,body FROM events ORDER BY n').fetchall()
                expected=[(0,digest(['witness',self.c]))]+[(n,digest(body)) for n,body in records]
                need(seals==expected,'external checkpoint mismatch')
                yield l,r,w
    def view(self,l,r):
        local,remote=[con.execute('SELECT n,body,done FROM events ORDER BY n').fetchall() for con in (l,r)]
        pending=bool(local and local[-1][2]==0)
        n=len(local)-int(pending)
        need(len(remote) in (n,len(local)) and remote[:n]==local[:n],'receipt divergence or rollback')
        state=initial(self.c);prev=digest(self.c)
        for j,(order,body,done) in enumerate(local,1):
            need(order==j and done==int(j<=n),'sequence or confirmation')
            obj=json.loads(body)
            nxt,res=project(self.c,state,obj['input'])
            need(body==self.body(j,prev,obj['input'],nxt,res),'payload mismatch')
            prev=digest(body)
            if j<=n:state=nxt
        if pending and len(remote)>n:need(remote[-1]==(n+1,local[-1][1],1),'conflicting receipt')
        return state,n,prev,local[-1][1] if pending else None,len(remote)
    def body(self,n,prev,i,s,result):
        return enc(dict(seq=n,prev=prev,input=i,after=digest(s),result=result))
    def commit(self,conn,stage):
        self.hook('before_'+stage);conn.commit();self.hook('after_'+stage)
    def status(self):
        with self.pair() as (l,r,w):
            s,n,_,p,count=self.view(l,r)
            need(p is None,'pending: reconciliation required')
            return s
    def submit(self,i):
        with self.pair() as (l,r,w):
            state,n,prev,p,_=self.view(l,r)
            need(p is None,'pending: reconciliation required')
            nxt,res=project(self.c,state,i)
            body=self.body(n+1,prev,i,nxt,res)
            l.execute('INSERT INTO events VALUES (?,?,0)',(n+1,body))
            self.commit(l,'reservation')
        with self.pair() as (l,r,w):
            _,old,_,p,count=self.view(l,r)
            need(old==n and p==body and count==n,'unknown or conflicting receipt')
            r.execute('INSERT INTO events VALUES (?,?,1)',(n+1,body))
            self.hook('before_receipt')
            w.execute('INSERT INTO seals VALUES (?,?)',(n+1,digest(body)))
            w.commit()
            self.hook('after_witness')
            r.commit()
            self.hook('after_receipt')
        self.confirm(body)
        return res
    def confirm(self,body):
        with self.pair() as (l,r,w):
            _,n,_,p,count=self.view(l,r)
            need(p is not None and p==body and count==n+1,'missing or inconsistent receipt')
            need(l.execute('UPDATE events SET done=1 WHERE n=? AND done=0 AND body=?',(n+1,body)).rowcount==1,'commit conflict')
            self.commit(l,'confirmation')
    def reconcile(self):
        # Only a pending local intent + matching separate receipt may advance. Never reissue.
        with self.pair() as (l,r,w):
            _,n,_,p,count=self.view(l,r)
            need(p is not None and count==n+1,'no exact receipt for pending intent')
        self.confirm(p)
        return 'reconciled without new fill'
def entry(f):
    return dict(action='open',key=f['key'],ms=f['open_ms'],side=f['side'],filled_entry=f['filled_entry'],stop=f['stop'])
def tick(f,q):return dict(action='tick',key=f['key'],**q)
def fixture(f):
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)/'paper'
        c=config(f);init(path,c)
        events=[]
        for item in [entry(f)]+[tick(f,q) for q in f['quotes']]:
            p=Paper(path,c)
            res=p.submit(item)
            events.append(dict(input=item,result=res,state=p.status()))
        return dict(config=c,fixture_sha256=digest(f),events=events)
if __name__=='__main__':
    print(json.dumps(fixture(json.loads(Path(sys.argv[1]).read_bytes())),sort_keys=True,indent=2))
