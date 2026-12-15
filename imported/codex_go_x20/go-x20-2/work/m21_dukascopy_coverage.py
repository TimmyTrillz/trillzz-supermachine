from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, time, timedelta, timezone
import hashlib
import json
import lzma
from pathlib import Path
import time as timer
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

import numpy as np

from m21_quote_replay import quote_window
import daily_breakout as engine


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
CACHE = ROOT / "work/m21-dukascopy-ticks"
HISTDATA = OUT / "m21-execution-results.json"
CALENDAR = OUT / "m21-point-in-time-calendar.json"
SPEC = OUT / "m21-audit-spec.txt"
# Dukascopy's public HTTPS website redirects this archive path to this URL.
SOURCE = "http://datafeed.dukascopy.com/datafeed/AUDUSD/"
LONDON = ZoneInfo("Europe/London")
UTC = timezone.utc
DTYPE = np.dtype([("ms", ">u4"), ("ask", ">u4"), ("bid", ">u4"),
                  ("ask_size", ">f4"), ("bid_size", ">f4")])


def digest(data):
    return hashlib.sha256(data).hexdigest()


def window(day):
    def clock(hour):
        return datetime.combine(day, time(hour), LONDON).astimezone(UTC)
    return clock(8), clock(16)


def hour_path(hour):
    return f"{hour.year}/{hour.month - 1:02}/{hour.day:02}/{hour.hour:02}h_ticks.bi5"


def download(hour):
    key = hour_path(hour)
    target = CACHE / key
    if target.is_file():
        return target.read_bytes(), "cached"
    for attempt in range(3):
        try:
            request = Request(SOURCE + key, headers={"User-Agent": "Mozilla/5.0"})
            with urlopen(request, timeout=18) as response:
                data = response.read()
            if data:
                raw = lzma.decompress(data)
                if not raw or len(raw) % DTYPE.itemsize:
                    return None, "invalid record length"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            return data, "http 200"
        except HTTPError as exc:
            if exc.code in (403, 404, 429):
                return None, f"http {exc.code}"
            error = f"http {exc.code}"
        except (URLError, TimeoutError, OSError, lzma.LZMAError) as exc:
            error = f"download failed: {type(exc).__name__}"
        if attempt < 2:
            timer.sleep(attempt + 1)
    return None, error


def read_hour(hour):
    data, status = download(hour)
    report = {"utc_hour": hour.isoformat(), "key": hour_path(hour), "source_status": status}
    if data is None:
        return None, report
    report["sha256"] = digest(data)
    raw = lzma.decompress(data) if data else b""
    records = np.frombuffer(raw, dtype=DTYPE)
    offsets = records["ms"].astype(np.int64)
    if np.any(offsets >= 3_600_000) or np.any(np.diff(offsets) < 0):
        raise ValueError(f"invalid hourly timestamps in {hour.isoformat()}")
    valid = (records["bid"] > 0) & (records["ask"] >= records["bid"])
    report.update(records=len(records), invalid_quotes=int((~valid).sum()))
    # Dukascopy AUD/USD integer prices count 0.00001. The existing engine uses millionths.
    start = round(hour.timestamp() * 1000)
    return (offsets[valid] + start, records["bid"][valid].astype(np.int32) * 10,
            records["ask"][valid].astype(np.int32) * 10), report


def coverage(day, old_reason, by_hour):
    start, end = window(day)
    hours = [start + timedelta(hours=i) for i in range(9)]
    reports = [by_hour[h][1] for h in hours]
    inputs = [by_hour[h][0] for h in hours if by_hour[h][0] is not None]
    lo, hi = (round(x.timestamp() * 1000) for x in (start, end))
    if len(inputs) != len(hours):
        status = "hourly source unavailable"
    elif not any(len(x[0]) for x in inputs):
        status = "empty quote window"
    else:
        ts, bid, ask = (np.concatenate(x) for x in zip(*inputs))
        _, status = quote_window(engine.Quotes(ts, bid, ask), lo, hi)
    detail = {}
    if inputs:
        ts = np.concatenate([x[0] for x in inputs])
        if len(ts):
            for label, target in (("entry", lo), ("exit", hi)):
                for mode, delay in (("base", 250), ("stress", 1000)):
                    point = int(np.searchsorted(ts, target + delay))
                    detail[f"{mode}_{label}_wait_ms"] = int(ts[point] - target) if point < len(ts) else None
            interval = ts[(ts >= lo) & (ts <= hi + 5000)]
            detail["max_in_window_gap_ms"] = int(np.diff(interval).max()) if len(interval) > 1 else None
    return {"date": day.isoformat(), "histdata_reason": old_reason, "dukascopy_coverage": status,
            "entry_utc": start.isoformat(), "exit_utc": end.isoformat(),
            "timing_diagnostics": detail, "hours": reports}


def main():
    old = json.loads(HISTDATA.read_bytes())
    cal = json.loads(CALENDAR.read_bytes())
    assert digest(CALENDAR.read_bytes()) == old["calendar_sha256"]
    assert digest(SPEC.read_bytes()) == cal["repair_spec_sha256"]
    assert not old["return_replay_run"]
    assert sum(bool(r.get("signal")) for r in cal["calendar_rows"]) == 57
    jobs = {date.fromisoformat(row["date"]): row["reason"]
            for row in old["signals_without_full_quote_window"]}
    assert len(jobs) == 18
    hours = sorted({window(day)[0] + timedelta(hours=i) for day in jobs for i in range(9)})
    with ThreadPoolExecutor(max_workers=6) as pool:
        by_hour = dict(zip(hours, pool.map(read_hour, hours), strict=True))
    ledger = [coverage(day, reason, by_hour) for day, reason in sorted(jobs.items())]
    counts = dict(Counter(row["dukascopy_coverage"] for row in ledger))
    still_missing = [row["date"] for row in ledger if row["dukascopy_coverage"] != "covered"]
    output = {"decision": "BLOCKED" if still_missing else "STAGE ONE PASSED",
              "source": SOURCE, "stage": "originally failed windows",
              "frozen_calendar_sha256": digest(CALENDAR.read_bytes()),
              "frozen_spec_sha256": digest(SPEC.read_bytes()),
              "previous_coverage_sha256": digest(HISTDATA.read_bytes()),
              "counts": counts, "remaining_failed_dates": still_missing, "return_replay_run": False,
              "holdout_opened": False, "ledger": ledger,
              "reproduce": 'python -B "' + str(Path(__file__).resolve()) + '"'}
    (OUT / "m21-dukascopy-coverage.json").write_text(json.dumps(output, indent=2) + "\n")
    print(output["decision"], counts, still_missing, flush=True)


if __name__ == "__main__":
    main()
