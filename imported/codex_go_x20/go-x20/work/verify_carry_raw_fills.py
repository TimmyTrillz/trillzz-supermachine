from datetime import datetime,timedelta
from pathlib import Path
from zipfile import ZipFile
import json

root=Path(__file__).resolve().parents[1]
report=json.loads((root/"outputs"/"daily-fx-carry-results.json").read_text())

def raw_window(symbol,lo,hi):
    local_lo,local_hi=lo-timedelta(hours=5),hi-timedelta(hours=5)
    assert local_lo.month==local_hi.month
    start=local_lo.strftime("%Y%m%d %H%M%S%f")[:18].encode()
    end=local_hi.strftime("%Y%m%d %H%M%S%f")[:18].encode()
    f=root/"work"/"quotes"/f"{symbol}_{local_lo:%Y%m}.zip"
    with ZipFile(f) as z:
        with z.open(next(n for n in z.namelist() if n.endswith(".csv"))) as rows:
            window=[l.split(b",") for l in rows if start<=l[:18]<=end]
    return sorted((l for l in window if 0<float(l[1])<=float(l[2])),key=lambda l:l[0])

def time_of(row):
    return datetime.strptime(row[0].decode(),"%Y%m%d %H%M%S%f")+timedelta(hours=5)

checks=0
for block in report["cohorts"].values():
    for side,trade in [("entry",block["ledger"][0]),("exit",block["ledger"][-1])]:
        assert side=="entry" or trade["exit_hour_ny"]==16
        baseline=datetime.fromisoformat(trade["models"]["spread_and_swap"][side+"_utc"]).replace(tzinfo=None,microsecond=0)
        anchor=datetime.fromisoformat(trade["models"]["spread_and_swap"][side+"_utc"]).replace(tzinfo=None)
        # Hours are exact scheduled clock times, the quote-only fill can be later.
        intended=baseline.replace(minute=0,second=0)
        quote_rows=raw_window(trade["symbol"],intended,intended+timedelta(seconds=60))
        direction=trade["side"] if side=="entry" else -trade["side"]
        for model,(delay,*_) in report["models"].items():
            row=next(x for x in quote_rows if time_of(x)>=intended+timedelta(milliseconds=delay))
            t=time_of(row)
            recorded=trade["models"][model]
            assert datetime.fromisoformat(recorded[side+"_utc"]).replace(tzinfo=None)==t
            assert recorded[side+"_quote"]==float(row[2 if direction>0 else 1])
            checks+=1
        if side=="exit":
            t=datetime.fromisoformat(trade["models"]["stress"]["exit_utc"]).replace(tzinfo=None)
            fx=raw_window("USDJPY",t-timedelta(seconds=60),t)[-1]
            assert trade["models"]["stress"]["exit_usdjpy_bid"]==float(fx[1])
            assert trade["models"]["stress"]["exit_usdjpy_ask"]==float(fx[2])
            checks+=1
print(checks,"independent raw quote/FX-fill checks passed.")

