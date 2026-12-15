from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, time, timedelta, timezone
from hashlib import sha256
import gzip
import json
from pathlib import Path
from time import sleep
from urllib.parse import urlencode
from urllib.request import urlopen, Request
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent
RAW = ROOT/"oanda-carry-snapshots"
RAW.mkdir(exist_ok=True)
WIDGET = "https://www.oanda.com/uk-en/trading/financing-costs/"
ENDPOINT = "https://labs-api.oanda.com/v1/financing-rates"
NY = ZoneInfo("America/New_York")
PAIRS = {"GBP/JPY", "AUD/JPY"}


def fetch(day):
    requested = datetime.combine(day,time(0),NY).astimezone(timezone.utc)
    url = ENDPOINT + "?" + urlencode({"divisionId":4,"tradingGroupId":1,
                    "time":requested.isoformat(timespec="milliseconds").replace("+00:00","Z")})
    raw_file = RAW/f"{day}.json"
    if not raw_file.exists():
        for attempt in range(4):
            try:
                req = Request(url,headers={"User-Agent":"Mozilla/5.0",
                              "Referer":WIDGET,"Origin":"https://www.oanda.com",
                              "Accept-Encoding":"gzip","Accept":"application/json"})
                with urlopen(req,timeout=23) as f:
                    content = f.read()
                    if f.headers.get("Content-Encoding")=="gzip":
                        content = gzip.decompress(content)
                payload = json.loads(content)
                assert payload["divisionId"]==4 and payload["tradingGroupId"]==1
                raw_file.write_bytes(content)
                break
            except Exception as err:
                if attempt==3:
                    return {"date":day.isoformat(),"url":url,"error":repr(err)}
                sleep(0.8*2**attempt)
    content = raw_file.read_bytes()
    payload = json.loads(content)
    mapping = {x["instrument"].replace("/",""):x for x in payload["financingRates"]
               if x["instrument"] in PAIRS}
    stamp = datetime.fromisoformat(payload["timestamp"].replace("Z","+00:00"))
    expected = datetime.combine(day,time(17),NY)
    same_close = stamp == expected
    for row in mapping.values():
        assert row["currency"]=="USD" and row["units"] == 100_000
        assert 0 <= row["days"] <= 7
        for side in ("long","short"):
            float(row[side+"Rate"])
            charge = float(row[side+"Charge"])
            assert row["days"]>0 or charge==0
    return {"date":day.isoformat(),"url":url,"returned_timestamp":payload["timestamp"],
            "sha256":sha256(content).hexdigest(),"same_17ny_close":same_close,"pairs":mapping}


if __name__=="__main__":
    day = date(2025,12,29)
    dates = []
    while day<=date(2026,10,30):
        if day.weekday()<5:
            dates.append(day)
        day += timedelta(days=1)
    archive = []
    with ThreadPoolExecutor(4) as pool:
        for i,row in enumerate(pool.map(fetch,dates),1):
            archive.append(row)
            if i%30==0 or not row.get("same_17ny_close"):
                print(i,row["date"],row.get("returned_timestamp",row.get("error")),flush=True)
    full=[r for r in archive if r.get("same_17ny_close") and len(r["pairs"])==len(PAIRS)]
    print("exact snapshots",len(full),"requested",len(archive),flush=True)
    (ROOT.parent/"outputs"/"daily-fx-carry-verified-swap.json").write_text(json.dumps({
        "source":WIDGET,"endpoint":ENDPOINT,"divisionId":4,"tradingGroupId":1,
        "exact_snapshot_count":len(full),"date_requests":archive
    },indent=2),encoding="utf-8")

