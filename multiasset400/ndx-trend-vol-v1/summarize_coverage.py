"""Create a complete requested-range monthly coverage ledger from manifests."""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def latest_month_rows(path):
    rows = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            key = row.get("month")
            if key:
                rows[key] = row
    return rows


def main():
    hourly = latest_month_rows(HERE / "data/hourly/coverage.jsonl")
    daily_years = {}
    p = HERE / "data/daily_approximation/coverage.jsonl"
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            daily_years[str(row["year"])] = row

    output = HERE / "DATA-COVERAGE.csv"
    with output.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["month", "hourly_bid_records", "hourly_ask_records", "hourly_status",
                    "daily_bid_records", "daily_ask_records", "daily_status"])
        for year in range(2015, 2021):
            for month in range(1, 13):
                ym = f"{year:04d}-{month:02d}"
                hrow = hourly.get(ym)
                hb = ha = 0
                if hrow:
                    for side, assign in (("BID", "b"), ("ASK", "a")):
                        item = hrow["sides"][side]
                        if item.get("status") in ("downloaded", "cached"):
                            if assign == "b": hb = item.get("record_count", 0)
                            else: ha = item.get("record_count", 0)
                    hs = hrow["coverage"]
                else:
                    hs = "not_attempted_after_access_blocker"

                drow = daily_years.get(str(year))
                db = da = 0
                if drow:
                    for side, assign in (("BID", "b"), ("ASK", "a")):
                        item = drow["sides"][side]
                        count = item.get("monthly_record_counts", {}).get(ym, 0)
                        if item.get("status") in ("downloaded", "cached"):
                            if assign == "b": db = count
                            else: da = count
                    ds = "both_sides_present" if db and da else (
                        "ask_only" if da else "incomplete")
                else:
                    ds = "not_attempted_after_access_blocker"
                w.writerow([ym, hb, ha, hs, db, da, ds])
    print(output)


if __name__ == "__main__":
    main()
