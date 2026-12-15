import json
from pathlib import Path
import sys
from time import sleep
import numpy as np
from daily_breakout import Quotes, load_month, MARKET

ROOT = Path(__file__).resolve().parent / "carry-feed-cache"
MONTHS = [(2026,m) for m in range(1,11)]

def files(symbol, year, month):
    return ROOT/f"{symbol}_{year}{month:02}"

def prepare(symbol, months=MONTHS):
    ROOT.mkdir(exist_ok=True)
    for year, month in months:
        ref=files(symbol,year,month)
        if ref.with_suffix(".json").exists(): continue
        source=MARKET/f"{symbol}_{year}{month:02}.zip"
        for _ in range(75):
            if source.exists(): break
            sleep(2)
        ticks,metadata=load_month(symbol,year,month)
        for field in ("t","bid","ask"):
            np.save(ref.with_suffix(f".{field}.npy"),getattr(ticks,field))
        ref.with_suffix(".json").write_text(json.dumps(metadata),encoding="utf-8")
        print(symbol,f"{year}-{month:02}",len(ticks),flush=True)

def read(symbol, year, month):
    ref=files(symbol,year,month)
    metadata=json.loads(ref.with_suffix(".json").read_text())
    return Quotes(*(np.load(ref.with_suffix(f".{f}.npy"), mmap_mode="r")
                    for f in ("t","bid","ask"))),metadata

if __name__=="__main__":
    prepare(sys.argv[1])
