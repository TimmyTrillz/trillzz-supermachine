#!/usr/bin/env python3
"""Count retrospective public macro calendar records WITHOUT trading or asserting point-in-time forecasts.

Usage: python audit/inspect_macro_consensus.py path/to/investing-us-macro-consensus.json
Source: superpilot69/fred-us-macro-open-data, Git commit
c3e2d4c79868ee516dc0ed111e1e4a28608a3a8b, blob 7d517f569a1f8eca64ab052499c4a22e61bbb64f
Do NOT redistribute source JSON and do NOT use these forecasts in causal trading backtests.
"""
import argparse
from collections import defaultdict, Counter
from datetime import datetime
import hashlib
import json
from pathlib import Path

EXPECTED_GIT_BLOB = "7d517f569a1f8eca64ab052499c4a22e61bbb64f"
YEARS = ("2017", "2018", "2019", "2020")


def inspect(path):
    raw = Path(path).read_bytes()
    sha1 = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    if sha1 != EXPECTED_GIT_BLOB:
        raise ValueError(f"Unpinned source bytes; got Git blob {sha1}")
    data = json.loads(raw)
    totals = {year: {"all_rows": 0, "paired_actual_forecast": 0,
                     "unique_release_timestamps": set(),
                     "unique_calendar_dates": set()} for year in YEARS}
    series_rows = {}
    for series in data["series"]:
        name = series["seriesId"]
        count = {year: {"all_rows": 0, "paired_actual_forecast": 0}
                 for year in YEARS}
        for row in series["occurrences"]:
            year = row["occurrenceTime"][:4]
            if year not in totals:
                continue
            totals[year]["all_rows"] += 1
            count[year]["all_rows"] += 1
            if row.get("actual") is None or row.get("forecast") is None:
                continue
            totals[year]["paired_actual_forecast"] += 1
            count[year]["paired_actual_forecast"] += 1
            totals[year]["unique_release_timestamps"].add(row["occurrenceTime"])
            totals[year]["unique_calendar_dates"].add(row["occurrenceTime"][:10])
        series_rows[name] = count
    for row in totals.values():
        row["unique_release_timestamps"] = len(row["unique_release_timestamps"])
        row["unique_calendar_dates"] = len(row["unique_calendar_dates"])
    return {
        "classification": "retrospective source-count audit, NOT point-in-time trading validation",
        "source_repo": "superpilot69/fred-us-macro-open-data",
        "source_commit": "c3e2d4c79868ee516dc0ed111e1e4a28608a3a8b",
        "git_blob_sha1": sha1,
        "source_sha256": hashlib.sha256(raw).hexdigest(),
        "snapshot_generated_at": data.get("generatedAt"),
        "forecast_publication_timestamp_for_each_row": "UNAVAILABLE",
        "first_published_actual_vintage_for_each_row": "NOT_AUTHENTICATED",
        "reconstructed_release_timestamp_and_rights": "NOT_AUTHENTICATED",
        "years": totals, "per_series": series_rows,
        "fx_returns_computed": False, "candidate_selected": False
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source_json")
    args = ap.parse_args()
    print(json.dumps(inspect(args.source_json), indent=2, sort_keys=True))
