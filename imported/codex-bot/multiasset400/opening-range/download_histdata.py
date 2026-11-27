"""Download predeclared tick cohorts from HistData."""
import argparse
from datetime import date
from pathlib import Path
import re
import shutil
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zipfile import BadZipFile, ZipFile

OUT=Path(__file__).resolve().parent/"histdata"
UA="CFD tick replay research (one monthly archive at a time)"
FIELDS={"tk","date","datemonth","platform","timeframe","fxpair"}


def download(year,month,symbol="NSXUSD"):
    target=OUT/f"{symbol}_{year}{month:02}.zip"
    if target.is_file() and target.stat().st_size>0:
        return target
    url=f"https://www.histdata.com/download-free-forex-historical-data/?/ascii/tick-data-quotes/{symbol.lower()}/{year}/{month}"
    with urlopen(Request(url,headers={"User-Agent":UA}),timeout=25) as response:
        page=response.read().decode("utf-8","replace")
    form=re.search(r'<form[^>]+id="file_down".*?</form>',page,re.DOTALL)
    if form is None:
        raise ValueError(f"Download form unavailable: {year}-{month}")
    fields={k:v for k,v in re.findall(r'name="([^"]+)"[^>]+value="([^"]*)"',form[0]) if k in FIELDS}
    if set(fields)!=FIELDS or fields["fxpair"]!=symbol or fields["timeframe"]!="T":
        raise ValueError(f"Wrong download selection: {year}-{month}")
    req=Request("https://www.histdata.com/get.php",data=urlencode(fields).encode(),
                headers={"Referer":url,"User-Agent":UA})
    temp=target.with_suffix(".part")
    with urlopen(req,timeout=60) as response,temp.open("wb") as handle:
        header=response.read(4)
        if header!=b"PK\x03\x04":
            raise ValueError(f"No tick ZIP returned: {year}-{month}")
        handle.write(header)
        shutil.copyfileobj(response,handle,length=262144)
    with ZipFile(temp) as archived:
        expected=f"DAT_ASCII_{symbol}_T_{year}{month:02}.csv"
        if [n for n in archived.namelist() if n.lower().endswith(".csv")]!=[expected]:
            raise ValueError(f"Expected quote file {expected}")
    temp.replace(target)
    return target


def months(start, end):
    while start < end:
        yield start.year, start.month
        start = date(start.year + (start.month == 12), start.month % 12 + 1, 1)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--window", nargs=2, type=date.fromisoformat, metavar=("START", "END"))
    parser.add_argument("--symbol", choices=("NSXUSD", "XAUUSD", "SPXUSD", "WTIUSD"), default="NSXUSD")
    args = parser.parse_args()
    windows = [args.window] if args.window else [
        (date(year, 1, 1), date(year, 10, 1)) for year in (2020, 2021)]
    if any(start.day != 1 or end.day != 1 or start >= end for start, end in windows):
        parser.error("Use ascending month boundaries")
    OUT.mkdir(exist_ok=True)
    for start, end in windows:
        for year, month in months(start, end):
            last=None
            for attempt in range(2):
                try:
                    file=download(year,month,args.symbol)
                    print(file.name,file.stat().st_size,flush=True)
                    last=None
                    break
                except (OSError,ValueError,BadZipFile) as e:
                    last=e
                    time.sleep(2+attempt)
            if last:
                raise SystemExit(f"{year}-{month:02} unavailable: {last}")
            time.sleep(1)
