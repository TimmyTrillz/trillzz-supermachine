"""Offline negative controls against the unmodified v3.1 paper reference."""
import argparse
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile

p=argparse.ArgumentParser()
p.add_argument("attached",type=Path)
p.add_argument("d003",type=Path)
p.add_argument("output",type=Path)
p.add_argument("--child", nargs=3)
a=p.parse_args()
assert __debug__
sys.path.insert(0,str(a.attached.resolve()))
from reference import (Paper, Hold, config, db, digest, enc, entry, fixture, init, tick, witness)
f=json.loads((a.attached/"lock.json").read_bytes())
c=config(f)
opening=entry(f)
gap=tick(f,f["quotes"][0])

if a.child:
    folder,mode,stage=a.child
    def inject(tag):
        if tag==stage: os._exit(71)
    order={"open":opening,"gap":gap,"latch":{**gap,"executable":False},
           "other-open":{**opening,"key":"competing","ms":1},
           "other-gap":{**gap,"ms":5001,"bid":109880,"ask":109890}}[mode]
    try:
        got=Paper(Path(folder),c,inject).submit(order)
    except Hold:
        sys.exit(13)
    print(json.dumps(got))
    sys.exit(0)


def blocked(fn):
    try:
        fn()
    except (Hold,sqlite3.Error,OSError) as exc:
        return {"error":type(exc).__name__,"reason":str(exc)}
    raise AssertionError("Unblocked call")


def run_child(folder, mode, stage):
    return subprocess.Popen([sys.executable,"-B",str(Path(__file__).resolve()),str(a.attached.resolve()),
        str(a.d003.resolve()),str(a.output.resolve()),"--child",str(folder),mode,stage],
        stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)


def child_result(proc):
    out,err=proc.communicate(timeout=30)
    if proc.returncode not in (0,13,71):
        raise AssertionError((proc.returncode,err.splitlines()[-1:]))
    return {"exit":proc.returncode,"result":json.loads(out) if out.strip() else None}


def count(path,name):
    with db(path/name) as con:
        return con.execute("SELECT count(*) FROM events").fetchone()[0]


def make(root,name,open_position=True):
    path=root/name
    init(path,c)
    owner=Paper(path,c)
    if open_position:
        owner.submit(opening)
    return path,owner


result={"python":sys.version.split()[0],"findings":[]}
add=result["findings"].append
with tempfile.TemporaryDirectory(prefix="sentinel006-") as directory:
    root=Path(directory)

    for mode in ["gap","latch"]:
        path,before=make(root,"lost-"+mode)
        crash=child_result(run_child(path,mode,"before_reservation"))
        assert crash["exit"]==71 and count(path,"receipts")==count(path,"local")==1
        recovered=Paper(path,c)
        assert recovered.status()["position"]["pending"] is False
        rebound={**gap,"ms":6000,"bid":110020,"ask":110030}
        response=recovered.submit(rebound)
        assert response["kind"]=="mark" and recovered.status()["position"] is not None
        competing=blocked(lambda:recovered.submit({**opening,"key":"unrelated","ms":7000}))
        add({"id":"C01-"+mode,"verdict":"FAIL stop observation lost before durable reservation",
             "crash":crash,"firstPostRestartQuote":rebound,"result":response,
             "position":recovered.status()["position"],"unrelatedEntryBlock":competing,
             "risk":"Position remains open although the process had computed the stop event."})

    d,owner=make(root,"missing")
    assert child_result(run_child(d,"gap","after_reservation"))["exit"]==71
    held=Paper(d,c)
    n=blocked(held.reconcile)
    reissue=blocked(lambda:held.submit(gap))
    new=blocked(lambda:held.submit({**opening,"key":"unrelated","ms":65000}))
    assert count(d,"receipts")==1
    add({"id":"C02","verdict":"PASS missing receipt fails closed","reconcile":n,"repeat":reissue,"entry":new})

    d,owner=make(root,"conflicting")
    assert child_result(run_child(d,"gap","after_receipt"))["exit"]==71
    with db(d/"receipts") as r,db(witness(d)) as w:
        original=r.execute("SELECT body FROM events WHERE n=2").fetchone()[0]
        modified=json.loads(original)
        modified["result"]["price"]-=1
        bad=enc(modified)
        r.execute("UPDATE events SET body=? WHERE n=2",(bad,))
        w.execute("UPDATE seals SET h=? WHERE n=2",(digest(bad),))
        r.commit()
        w.commit()
    reason=blocked(owner.reconcile)
    assert reason["reason"]=="conflicting receipt"
    add({"id":"C03","verdict":"PASS even coherently resealed conflicting receipt fails closed","actual":reason})

    for mode in ["open","gap"]:
        d,owner=make(root,"ack-"+mode,mode!="open")
        assert child_result(run_child(d,mode,"after_confirmation"))["exit"]==71
        current=owner.status()
        repeats=blocked(lambda:owner.submit(opening if mode=="open" else gap))
        additional=blocked(owner.reconcile)
        assert count(d,"receipts")==1+(mode=="gap")
        assert current["cash"]==(499930 if mode=="open" else 498730)
        add({"id":"C04-"+mode,"verdict":"PASS confirmed effect survives lost acknowledgement","cash":current["cash"],
             "repeat":repeats,"reconcile":additional})

    d,owner=make(root,"race",False)
    claims=[child_result(x) for x in [run_child(d,"open","none"),run_child(d,"other-open","none")]]
    assert sorted(x["exit"] for x in claims)==[0,13]
    chosen=owner.status()["position"]["key"]
    if chosen!="A":
        # The original close children intentionally use A; choose a fresh
        # position for the distinct competing close exercises below.
        d,owner=make(root,"race-close")
    stops=[child_result(x) for x in [run_child(d,"gap","none"),run_child(d,"other-gap","none")]]
    assert sorted(x["exit"] for x in stops)==[0,13] and count(d,"receipts")==2
    add({"id":"C05","verdict":"PASS different competing open IDs and different stop inputs yield one effect per operation",
         "entryWinner":chosen,"entry":claims,"exit":stops})

    for mode in ["open","gap"]:
        d,owner=make(root,"witness-gap-"+mode,mode!="open")
        assert child_result(run_child(d,mode,"after_witness"))["exit"]==71
        n=blocked(owner.reconcile)
        assert n["reason"]=="external checkpoint mismatch"
        add({"id":"C06-"+mode,"verdict":"PASS interruption after witness before receipt blocks","actual":n})

    d,owner=make(root,"witness-lost")
    witness(d).unlink()
    add({"id":"C07","verdict":"PASS lost witness never means no fill","actual":blocked(owner.status)})

    d,owner=make(root,"rewinds")
    before={name:(d/name).read_bytes() for name in ["local","receipts"]}
    seal=witness(d).read_bytes()
    first=owner.submit(gap)
    for name,data in before.items():
        (d/name).write_bytes(data)
    n=blocked(owner.status)
    assert n["reason"]=="external checkpoint mismatch"
    witness(d).write_bytes(seal)
    duplicate=owner.submit(gap)
    assert duplicate==first
    add({"id":"C08","verdict":"PASS two-store rollback blocked; FAIL coordinated three-store rewind duplicates close",
         "twoStore":n,"first":first,"duplicate":duplicate})

    d,owner=make(root,"quote-clock")
    for stamp in [-1000000,99999999]:
        # Reference has edge flags but does not compare an independent source
        # quote timestamp. Unknown input fields are serialized, not enforced.
        tap={**gap,"quote_observed_ms":stamp}
        if stamp>0:
            d,owner=make(root,"quote-clock-future")
        close=owner.submit(tap)
        assert close["kind"]=="close"
        add({"id":"C09-"+str(stamp),"verdict":"LIMIT quote age/clock depends on trusted caller flags",
             "assertedSourceQuoteMs":stamp,"receipt":close})

    d003=json.loads(a.d003.read_bytes())
    model=fixture(d003)
    assert [event["state"]["cash"] for event in model["events"]]==[499995,499892]
    # Try the original opening quote before the same-time filled entry.
    # Use the mapped D003 config for this shape probe, not the LOCK config.
    x=root/"d003-shape"
    init(x,config(d003));y=Paper(x,config(d003))
    first_bbo={"ms":d003["open_ms"],"bid":110000,"ask":110004,"online":True,"fresh":True,"executable":True}
    unsupported=blocked(lambda:y.submit(tick(d003,first_bbo)))
    y.submit(entry(d003))
    same_ms=blocked(lambda:y.submit(tick(d003,first_bbo)))
    y.submit(tick(d003,d003["quotes"][0]))
    after_close=blocked(lambda:y.submit(tick(d003,dict(first_bbo,ms=d003["open_ms"]+20000,bid=110020,ask=110024))))
    add({"id":"C10","verdict":"Full D003 event shape unsupported; exact economic subset verified",
         "preOpenQuote":unsupported,"sameTimeOpeningQuote":same_ms,"afterCloseQuote":after_close})

with a.output.open("x",encoding="utf-8",newline="\n") as out:
    json.dump(result,out,indent=2)
    out.write("\n")
print(json.dumps({"checks":len(result["findings"]),"failFindings":[x["id"] for x in result["findings"] if "FAIL" in x["verdict"]]}))
