"""Directly align the same openings with the original and v1 account gates."""
import datetime as dt
import json
from pathlib import Path
import subprocess
import sys

if sys.argv[1] == "child":
    sys.path.insert(0, str(Path(sys.argv[2]).resolve()))
    from risk_engine import Account, Position
    t = dt.datetime(2030, 1, 8, 10)
    rows = []
    for label,side,lot,entry,stop,opening,mark in [
        ("LOCK long",1,.10,1.1,1.099,1.09987,1.09890),
        ("LOCK short",-1,.10,1.1,1.101,1.10013,1.10110),
        ("D003 EURUSD",1,.01,1.10006,1.09975,1.10000,1.09910),
    ]:
        if label=="D003 EURUSD":
            t=dt.datetime(2025,3,29,12)
        acc=Account()
        acc.on_open(Position("a","EURUSD",side,lot,entry,stop,t,100000),t)
        when=t+dt.timedelta(seconds=5)
        rows.append(dict(case=label,entryUtc=t.isoformat()+"Z",gapUtc=when.isoformat()+"Z",
                         entryPrice=entry,entryFeeBooked=0,balance=round(acc.balance,2),
                         entryEquity=round(acc.equity({"EURUSD":opening}),2),
                         gapQuote=mark,gapOpenEquity=round(acc.equity({"EURUSD":mark}),2),
                         closeEligible=acc.can_close("a",when),observedExit=None,net=None))
    print(json.dumps(rows))
else:
    models,destination=map(Path,sys.argv[1:3])
    rows={}
    for version in ["original","v1"]:
        p=subprocess.run([sys.executable,"-B",__file__,"child",str(models/version)],capture_output=True,text=True)
        if p.returncode: raise RuntimeError(p.stderr)
        output=json.loads(p.stdout)
        assert all(not x["closeEligible"] for x in output)
        rows[version]=output
    with destination.open("x",encoding="utf-8") as out:
        json.dump(rows,out,indent=2)
        out.write("\n")
