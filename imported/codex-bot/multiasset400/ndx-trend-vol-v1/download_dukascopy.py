"""Mirror the minimum daily bid/ask archives for the gold coverage check."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date
import json
import lzma
from urllib.error import HTTPError
from urllib.request import urlopen

from replay_gold import HERE, OPENING, ONE_DAY, baseline

ARCHIVES = OPENING / "histdata" / "dukascopy-usatechidxusd"
BASE = "https://www.dukascopy.com/datafeed/USATECHIDXUSD"


def fetch(day):
    key = f"{day.year}/{day.month-1:02}/{day.day:02}_ticks.bi5"
    target = ARCHIVES / f"{day}.bi5"
    absent = target.with_suffix(".absent")
    if target.exists() or absent.exists():
        return
    for attempt in range(3):
        try:
            with urlopen(f"{BASE}/{key}", timeout=18) as response:
                packed = response.read()
            if not packed:
                absent.touch()
                return
            raw = lzma.decompress(packed)
            if not raw or len(raw) % 20:
                raise ValueError(f"Invalid binary file for {day}")
            target.write_bytes(packed)
            return
        except HTTPError as error:
            if error.code == 404:
                absent.touch()
                return
            if error.code == 429 or attempt == 2:
                raise
        except (OSError, ValueError):
            if attempt == 2:
                raise


if __name__ == "__main__":
    ARCHIVES.mkdir(exist_ok=True, parents=True)
    needed = set()
    for year in (2016, 2017):
        sessions = [date.fromisoformat(d) for d in baseline(year)[2]]
        sessions.append(date(year, 9, 30) if year == 2016 else date(year, 9, 29))
        for day in sessions:
            needed.update((day, day - ONE_DAY))
    errors = []
    with ThreadPoolExecutor(max_workers=8) as pool:
        pending = {day: pool.submit(fetch, day) for day in sorted(needed)}
        for i, (day, job) in enumerate(pending.items(), 1):
            try:
                job.result()
            except Exception as error:
                errors.append([str(day), str(error)])
            if i % 20 == 0 or i == len(needed):
                print(f"{i}/{len(needed)} processed, {len(errors)} errors", flush=True)
    (HERE / "DUKASCOPY-FETCH.json").write_text(json.dumps(errors, indent=2)+"\n")
    raise SystemExit(bool(errors))
