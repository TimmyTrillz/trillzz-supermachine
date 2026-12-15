"""Independent supplemental checks against the unchanged attached candidate."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

attached, pinned, dest = map(Path, sys.argv[1:4])
EPS = dt.timedelta(milliseconds=5000)
T = dt.datetime(2030, 1, 8, 10)

if len(sys.argv)>4 and sys.argv[4]=="crash":
    sys.path[:0]=[str(dest.resolve()/"v2"),str(attached.resolve())]
    from paper import Paper
    from state_store import Store
    store=Store(str(Path(sys.argv[5]).resolve()))
    model=Paper(store)
    assert "c" in model.a.open
    # Independently visible simulated venue receipt. Crash before committing local state.
    def interrupt(*_):
        with open(sys.argv[6],"x",encoding="ascii") as f:
            when=int((T+EPS-dt.datetime(1970,1,1)).total_seconds()*1000)
            f.write(json.dumps({"receipt":"c:close","price":1.09887,"time_ms":when}))
            f.flush()
            os.fsync(f.fileno())
        os._exit(71)
    store.save=interrupt
    model.tick("c",T+EPS,1.0989,1.0990)
    raise AssertionError("Unreached fault")

dest.mkdir()
original=dest/"original";original.mkdir()
for source in sorted(pinned.glob("*.py")):
    (original/source.name).write_bytes(source.read_bytes())
for script,src,version in [("candidate.py",original,"v1"),("build_v2.py",dest/"v1","v2")]:
    proc=subprocess.run([sys.executable,"-B",str(attached/script),str(src),str(dest/version)],capture_output=True,text=True)
    assert proc.returncode==0,proc.stderr

provided=(attached/"replay.log").read_text().splitlines()
hashes={}
section=None
for row in provided:
    if row.startswith("### "):
        section=row[4:]
        hashes[section]={}
    bits=row.split()
    if section and len(bits)==2 and len(bits[0])==64 and bits[1].endswith(".py"):
        hashes[section][bits[1]]=bits[0]
pins=[]
for version, files in hashes.items():
    for name, expected in files.items():
        data=(dest/version/name).read_bytes()
        actual=hashlib.sha256(data).hexdigest()
        normalized=hashlib.sha256(data.replace(b"\r\n",b"\n")).hexdigest()
        assert actual==expected or normalized==expected,(version,name)
        pins.append(dict(version=version,file=name,attached=expected,actual=actual,lf=normalized,
                         relation="byte-match" if actual==expected else "CRLF-only"))

sys.path[:0]=[str((dest/"v2").resolve()),str(attached.resolve())]
from paper import Paper
from state_store import Store
from risk_engine import Account,Position
from unittest.mock import patch

def snapshots(a):
    return dict(balance=round(a.balance,2),positions=sorted(a.open),halted=bool(a.halted))

def fixture(p,side,lock):
    t=T if lock else dt.datetime(2025,3,29,12)
    if lock:
        assert p.scripted("a",side,t)
        bid,ask=(1.09890,1.09900) if side>0 else (1.10100,1.10110)
        begin_bid,begin_ask=(1.09987,1.09997) if side>0 else (1.10003,1.10013)
        entry=1.1
    else:
        if side != 1: raise ValueError("Frozen D003 comparison is EURUSD long")
        entry=1.10006
        p.acted.add("a")
        assert p.persist()
        p.a.on_open(Position("a","EURUSD",1,0.01,entry,1.09975,t,100000,entry_fee=.05),t)
        assert p.persist()
        begin_bid,begin_ask=1.10000,1.10004
        bid,ask=1.09910,1.09930
    mark=begin_bid if side>0 else begin_ask
    before=dict(entry=entry,utc=t.isoformat()+"Z",elapsed_ms=0,bid=begin_bid,ask=begin_ask,balance=round(p.a.balance,2),
                equity=round(p.a.equity({"EURUSD":mark}),2),entry_fee=.70 if lock else .05)
    gate=p.a.can_close("a",t+EPS)
    closed=p.tick("a",t+EPS,bid,ask)
    return dict(side=side,inputs="LOCK" if lock else "D003 EURUSD",
                entry=before,gate=gate,close=dict(utc=(t+EPS).isoformat()+"Z",elapsed_ms=5000,bid=bid,ask=ask,price=closed[0],
                exit_fee=.70,net=closed[1],balance=round(p.a.balance,2),equity=round(p.a.balance,2)),
                note="Paper.tick fixes exit fee at 0.70 and slippage at three points.")

results={"runtime":sys.version.split()[0],"generated_pins":pins,"fixtures":[],"faults":{}}
with tempfile.TemporaryDirectory(prefix="sentinel005-") as folder:
    w=Path(folder)
    configs=[("long",1,True),("short",-1,True),("prior",1,False)]
    for name,side,lock in configs:
        results["fixtures"].append(fixture(Paper(Store(str(w/name))),side,lock))
    p=Paper(Store(str(w/"second-save")))
    orig=p.store.save
    counter=0
    def second(*a):
        global counter
        counter+=1
        if counter==2:raise OSError("injected second save")
        return orig(*a)
    p.store.save=second
    accepted=p.scripted("second",1,T)
    restart=Paper(Store(str(w/"second-save")))
    results["faults"]["second_save"]={
        "returned":accepted,"in_memory":snapshots(p.a),"restarted":snapshots(restart.a),
        "acted_persisted":"second" in restart.acted,"same_id_refused":not restart.scripted("second",1,T),
        "unrelated_id_admitted_without_reconciliation":restart.scripted("other",1,T),
    }

    p=Paper(Store(str(w/"first-save")))
    with patch.object(p.store,"save",side_effect=OSError("injected first save")):
        results["faults"]["first_save"]={"returned":p.scripted("first",1,T),"state":snapshots(p.a)}

    crash_path=w/"crash-state";receipt=w/"receipt.json"
    p=Paper(Store(str(crash_path)));assert p.scripted("c",1,T)
    child=subprocess.run([sys.executable,"-B",str(Path(__file__).resolve()),str(attached.resolve()),
        str(pinned.resolve()),str(dest.resolve()),"crash",str(crash_path),str(receipt)],capture_output=True,text=True)
    assert child.returncode==71 and receipt.exists(), (child.returncode,receipt.exists(),
        child.stderr.splitlines()[-1:] if child.stderr else [])
    pre=Paper(Store(str(crash_path)));assert "c" in pre.a.open
    duplicate=pre.tick("c",T+EPS,1.09890,1.09900)
    results["faults"]["crash_after_close"]={"child_exit":71,"external_simulated_receipt":json.loads(receipt.read_text()),
        "second_close_after_restart":duplicate,"unresolved_wall_clock":"requires authoritative close receipt reconciliation"}

    path=w/"stale-backup"
    p=Paper(Store(str(path)));assert p.scripted("z",1,T)
    committed=p.tick("z",T+EPS,1.09890,1.09900)
    assert p.tick("z",T+EPS,1.09890,1.09900) is None
    path.write_text("{")
    rebuilt=Paper(Store(str(path)))
    blocked_new=not rebuilt.scripted("other",1,T)
    prior=snapshots(rebuilt.a)
    repeated=rebuilt.tick("z",T+EPS,1.09890,1.09900)
    results["faults"]["stale_backup"]={"first_close":committed,"before_duplicate":prior,"restored_from":rebuilt.note,
        "blocks_entry":blocked_new,"second_close":repeated}

    p=Paper(Store(str(w/"close-write")))
    assert p.scripted("w",1,T)
    with patch.object(p.store,"save",side_effect=OSError("injected close commit failure")):
        returned=p.tick("w",T+EPS,1.09890,1.09900)
    results["faults"]["close_write"]={"reported_fill_despite_failed_commit":returned,"failed":p.failed,
        "disk_state":snapshots(Paper(Store(str(w/"close-write"))).a)}

    p=Paper(Store(str(w/"quotes")));assert p.scripted("q",1,T)
    rows={}
    for label,bid,ask,kw in [
        ("offline",1.0989,1.099,{"online":False}),("stale",1.0989,1.099,{"fresh":False}),
        ("zero",0,0,{}),("nan",float("nan"),1.099,{})]:
        rows[label]=p.tick("q",T+EPS,bid,ask,**kw)
    assert p.tick("q",T+EPS,1.0989,1.099,executable=False) is None
    p=Paper(Store(str(w/"quotes")))
    status=p.a.open["q"].stop_pending
    rows["trigger_survived_restart"]=status
    rows["first_executable_after_recovery"]=p.tick("q",T+dt.timedelta(seconds=6),1.1002,1.1003)
    results["faults"]["quotes"]=rows

with (dest/"supplemental.json").open("x",encoding="utf-8") as out:
    json.dump(results,out,indent=2,allow_nan=False)
    out.write("\n")
print(json.dumps({"versions_checked":len(hashes),"hashes_exact":sum(x["relation"]=="byte-match" for x in pins),
                  "hashes_crlf_only":sum(x["relation"]=="CRLF-only" for x in pins),"fixtures":len(results["fixtures"]),
                  "faults":len(results["faults"])}))
