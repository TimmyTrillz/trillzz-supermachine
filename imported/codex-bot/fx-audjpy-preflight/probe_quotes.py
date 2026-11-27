"""Test two June development samples without pricing or scoring any trade."""

import argparse
from bisect import bisect_left, bisect_right
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, time, timedelta
import io
import json
from pathlib import Path
import re
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zipfile import ZipFile

from count_clock import ENTRY, EXIT, timestamps


SAMPLE_YEARS = (2018, 2024)
FRESH = timedelta(seconds=30)
USER_AGENT = "research-client/1.0"
ORIGIN = "https://www.histdata.com"


def download(pair, year, month=6):
    if year not in SAMPLE_YEARS or month not in (1, 2, 3, 6, 11):
        raise ValueError("Outside approved development samples")
    page = f"{ORIGIN}/download-free-forex-historical-data/?/ascii/tick-data-quotes/{pair.lower()}/{year}/{month}"
    headers = {"User-Agent": USER_AGENT}
    with urlopen(Request(page, headers=headers), timeout=30) as response:
        form = response.read(500_000).decode("utf-8").partition('id="file_down"')[2].partition("</form>")[0]
    fields = dict(re.findall(r'name="([a-z_]+)"[^>]*value="([^"]*)"', form))
    if (fields.get("datemonth"), fields.get("fxpair"), fields.get("timeframe")) != (f"{year}{month:02}", pair, "T"):
        raise ValueError(f"Unexpected download form for {pair} in {year}-{month:02}")
    headers.update({"Referer": page, "Content-Type": "application/x-www-form-urlencoded"})
    with urlopen(Request(f"{ORIGIN}/get.php", data=urlencode(fields).encode(), headers=headers), timeout=90) as response:
        return response.read()


def quote_times(payload, year, anchors):
    marks = sorted(set(anchors))
    times = []
    bid_ask_rows = 0
    with ZipFile(io.BytesIO(payload)) as zf:
        names = [name for name in zf.namelist() if name.lower().endswith(".csv")]
        if len(names) != 1:
            raise ValueError("Expected exactly one CSV in the archive")
        with zf.open(names[0]) as data:
            for raw in data:
                stamp, bid, ask, _ = raw.strip().split(b",")
                if stamp[:6] != f"{year}06".encode():
                    raise ValueError("Unexpected month in sample archive")
                if 0 < float(bid) <= float(ask):
                    bid_ask_rows += 1
                    label = datetime.fromisoformat(
                        f"{stamp[0:4].decode()}-{stamp[4:6].decode()}-{stamp[6:8].decode()}T"
                        f"{stamp[9:11].decode()}:{stamp[11:13].decode()}:{stamp[13:15].decode()}.{stamp[15:].decode()}"
                    )
                    pos = bisect_left(marks, label - FRESH)
                    if pos < len(marks) and abs(marks[pos] - label) <= FRESH:
                        times.append(label)
    if times != sorted(times):
        raise ValueError("Quotes are out of order")
    return times, bid_ask_rows


def valid_endpoint(aud, usd, anchor):
    a = bisect_left(aud, anchor)
    while a < len(aud) and aud[a] <= anchor + FRESH:
        u = bisect_right(usd, aud[a]) - 1
        if u >= 0 and aud[a] - usd[u] <= FRESH:
            return True
        a += 1
    return False


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    index = timestamps(args.archive, "US500")
    fx = timestamps(args.archive, "AUDUSD")
    jpy = timestamps(args.archive, "USDJPY")
    common = sorted(fx.keys() & jpy.keys())
    signal_dates = set(sorted(index)[1:])
    rows = []
    for year in SAMPLE_YEARS:
        dates = [d for prior, d in zip(common, common[1:]) if d.year == year and d.month == 6
                 and prior in signal_dates and {ENTRY, EXIT} <= fx[d] & jpy[d]]
        # June broker working offset UTC+3. HistData labels tested at UTC-5 and UTC-4.
        clocks = {
            offset: [tuple(datetime.combine(d, t) - timedelta(hours=3 - offset) for t in (ENTRY, EXIT))
                     for d in dates if (datetime.combine(d, ENTRY) - timedelta(hours=3 - offset)).month == 6]
            for offset in (-5, -4)
        }
        all_anchors = [anchor for endpoints in clocks.values() for pair in endpoints for anchor in pair]
        with ThreadPoolExecutor(max_workers=2) as pool:
            a = pool.submit(download, "AUDJPY", year)
            u = pool.submit(download, "USDJPY", year)
            aud, aud_count = quote_times(a.result(), year, all_anchors)
            usd, usd_count = quote_times(u.result(), year, all_anchors)
        for offset, pairs in clocks.items():
            rows.append({"year": year, "month": 6, "assumed_histdata_offset": offset,
                         "schedule_dates": len(dates), "both_endpoints_in_sample_month": len(pairs),
                         "audjpy_valid_bid_ask_rows": aud_count, "usdjpy_valid_bid_ask_rows": usd_count,
                         "both_endpoints_with_causal_conversion": sum(all(valid_endpoint(aud, usd, t) for t in pair) for pair in pairs)})
    args.output.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(rows))


if __name__ == "__main__":
    main()
