from datetime import datetime, timedelta
import json
from pathlib import Path
import sys
from zipfile import ZipFile

root = Path(__file__).resolve().parents[1]
for name in sys.argv[1:]:
    source = json.loads((root/"outputs"/name).read_text())
    trade = next(t for t in source["trade_ledger"] if t["qualifies"])
    side = 1 if source["scenario"] == "fix" else -1
    examined = 0
    for event, side_index in [("entry", 2 if side==1 else 1), ("exit", 1 if side==1 else 2)]:
        anchor = datetime.fromisoformat(trade["scheduled_"+event])
        local = anchor - timedelta(hours=5)
        file = root/"work"/"quotes"/f"EURUSD_{local:%Y%m}.zip"
        with ZipFile(file) as archive:
            csv = next(n for n in archive.namelist() if n.endswith(".csv"))
            with archive.open(csv) as stream:
                second = local.strftime("%Y%m%d %H%M%S").encode()
                cap = (local+timedelta(seconds=5)).strftime("%Y%m%d %H%M%S").encode()+b"000"
                matching = [line.split(b",") for line in stream if second <= line[:18] <= cap]
        matching.sort(key=lambda row: row[0])
        for model, (delay, _, _) in source["cost_models"].items():
            bound = second+f"{delay:03d}".encode() if delay<1000 else (
                local+timedelta(seconds=1)).strftime("%Y%m%d %H%M%S").encode()+b"000"
            row = next(row for row in matching if row[0]>=bound and 0<float(row[1])<=float(row[2]))
            actual = datetime.strptime(row[0].decode(), "%Y%m%d %H%M%S%f")+timedelta(hours=5)
            assert datetime.fromisoformat(trade["models"][model][event+"_time"]).replace(tzinfo=None)==actual
            assert trade["models"][model][event+"_quote"]==float(row[side_index])
            examined += 1
    print(name, examined, "raw archive fill checks passed", trade["date"])

