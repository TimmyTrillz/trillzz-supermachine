"""Audit development-only cash-open coverage from local Dukascopy daily files."""

import argparse
from collections import Counter
import csv
from datetime import date, datetime, time, timezone
import hashlib
import json
import lzma
from pathlib import Path
from struct import Struct
from zoneinfo import ZoneInfo


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CALENDAR = ROOT / "cash-open-study/artifacts/calendar-opportunities.csv"
FX_AUDIT = ROOT / "cross-market-study/artifacts/coverage.csv"
SYMBOL = "USA500IDXUSD"
SEALED = date(2026, 11, 1)
NEW_YORK = ZoneInfo("America/New_York")
TICK = Struct(">IIIff")
DAY_MS = 86_400_000
WINDOW_MS = 15 * 60_000
TOLERANCE_MS = 10_000


def csv_rows(path):
    with path.open(newline="", encoding="utf-8-sig") as source:
        return list(csv.DictReader(source))


def fx_endpoints(row, open_utc):
    if datetime.fromisoformat(row["ny_start_utc"]) != open_utc:
        raise ValueError(f"Archived FX clock mismatch on {row['date']}")
    origin = int(row["broker_start_ms"])
    first = int(row["fx_start_ms"]) - origin if row["fx_start_ms"] else None
    last = int(row["fx_end_ms"]) - origin if row["fx_end_ms"] else None
    if first is not None and not 0 <= first <= TOLERANCE_MS:
        raise ValueError(f"Invalid FX open on {row['date']}")
    if last is not None and not WINDOW_MS - TOLERANCE_MS <= last < WINDOW_MS:
        raise ValueError(f"Invalid FX cutoff on {row['date']}")
    return first, last


def index_endpoints(content, open_ms):
    raw = lzma.decompress(content)
    if not raw or len(raw) % TICK.size:
        raise ValueError("Empty or truncated tick records")
    first = last = None
    previous = -1
    for stamp, ask, bid, _, _ in TICK.iter_unpack(raw):
        if not previous <= stamp < DAY_MS:
            raise ValueError("Invalid UTC day offset or unsorted timestamps")
        previous = stamp
        offset = stamp - open_ms
        if not 0 <= offset < WINDOW_MS or not 0 < bid <= ask:
            continue
        if first is None and offset <= TOLERANCE_MS:
            first = offset
        if WINDOW_MS - TOLERANCE_MS <= offset:
            last = offset
    return first, last


def audit_day(day, fx, archive_root):
    open_utc = datetime.combine(day, time(9, 30), NEW_YORK).astimezone(timezone.utc)
    open_ms = (open_utc.hour * 60 + open_utc.minute) * 60_000
    start_fx, end_fx = fx_endpoints(fx, open_utc)
    relative = Path(SYMBOL, str(day.year), f"{day.month - 1:02}", f"{day.day:02}_ticks.bi5")
    status = "file_unavailable"
    start_index = end_index = digest = error = None
    try:
        content = (archive_root / relative).read_bytes()
    except FileNotFoundError:
        pass
    except OSError as exc:
        status, error = "file_unreadable", str(exc)
    else:
        digest = hashlib.sha256(content).hexdigest()
        try:
            start_index, end_index = index_endpoints(content, open_ms)
        except (lzma.LZMAError, ValueError) as exc:
            status, error = "invalid_tick_file", str(exc)
        else:
            status = "checked"
    return {
        "date": day.isoformat(),
        "open_utc": open_utc.isoformat(),
        "expected_index_file": relative.as_posix(),
        "index_status": status,
        "index_file_sha256": digest,
        "error": error,
        "fx_open_offset_ms": start_fx,
        "fx_cutoff_offset_ms": end_fx,
        "index_open_offset_ms": start_index,
        "index_cutoff_offset_ms": end_index,
        "open_skew_ms": abs(start_index - start_fx) if None not in (start_index, start_fx) else None,
        "cutoff_skew_ms": abs(end_index - end_fx) if None not in (end_index, end_fx) else None,
    }


def summarize(rows, floor):
    total = len(rows)
    fx = sum(None not in (row["fx_open_offset_ms"], row["fx_cutoff_offset_ms"]) for row in rows)
    synchronized = sum(None not in (row["open_skew_ms"], row["cutoff_skew_ms"]) for row in rows)
    status = Counter(row["index_status"] for row in rows)
    # An inaccessible or invalid file might still contain a usable window at the source.
    unknown = sum(
        row["index_status"] != "checked"
        and None not in (row["fx_open_offset_ms"], row["fx_cutoff_offset_ms"])
        for row in rows
    )
    result = "unverified"
    if synchronized / total >= floor:
        result = "pass"
    elif (synchronized + unknown) / total < floor:
        result = "fail"
    return {
        "scheduled": total,
        "fx_endpoints": fx,
        "index_file_status": dict(status),
        "verified_synchronized": synchronized,
        "unknown_synchronization": unknown,
        "synchronized_rate_lower_bound": synchronized / total,
        "synchronized_rate_upper_bound": (synchronized + unknown) / total,
        "floor": floor,
        "gate": result,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive-root", required=True, type=Path)
    parser.add_argument("--output", default=HERE / "artifacts", type=Path)
    args = parser.parse_args()

    calendar = csv_rows(CALENDAR)
    fx_rows = csv_rows(FX_AUDIT)
    if [r["date"] for r in calendar] != [r["date"] for r in fx_rows]:
        raise ValueError("Calendar and archived FX endpoints disagree")
    days = [date.fromisoformat(row["date"]) for row in calendar]
    if len(days) != 961 or sorted(set(days)) != days or days[-1] >= SEALED:
        raise ValueError("Unexpected calendar or sealed dates")
    if any(row["nyse_cash_open_et"] != "09:30" for row in calendar):
        raise ValueError("Unexpected cash-open clock")
    rows = [audit_day(day, fx, args.archive_root) for day, fx in zip(days, fx_rows)]
    summary = {"symbol": SYMBOL, "sealed_from": SEALED.isoformat(), "overall": summarize(rows, 0.90)}
    summary["years"] = {
        str(year): summarize([row for row in rows if row["date"].startswith(str(year))], 0.85)
        for year in sorted({day.year for day in days})
    }
    summary["coverage_gate_passed"] = all(
        group["gate"] == "pass" for group in [summary["overall"], *summary["years"].values()]
    )
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "coverage.jsonl").write_text(
        "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8"
    )
    report = json.dumps(summary, indent=2) + "\n"
    (args.output / "coverage-summary.json").write_text(report, encoding="utf-8")
    print(report, end="")


if __name__ == "__main__":
    main()
