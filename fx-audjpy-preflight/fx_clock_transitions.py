"""Check HistData quote clocks against timestamped BLS releases, without trading returns."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, time, timedelta, timezone
from io import BytesIO
import json
from zipfile import ZipFile
from zoneinfo import ZoneInfo

from probe_quotes import download


ANCHORS = (
    (2018, 2, 14, "winter CPI"),
    (2018, 3, 13, "spring US/UK mismatch CPI"),
    (2018, 11, 2, "autumn US/UK mismatch payrolls"),
    (2018, 11, 14, "post-change CPI"),
    (2024, 1, 11, "winter CPI"),
    (2024, 3, 12, "spring US/UK mismatch CPI"),
    (2024, 11, 1, "autumn US/UK mismatch payrolls"),
    (2024, 11, 13, "post-change CPI"),
)
PAIRS = ("AUDJPY", "USDJPY")
OFFSETS = (-5, -4)


def audit(pair, year, month):
    anchors = {}
    for y, m, d, kind in ANCHORS:
        if (y, m) != (year, month):
            continue
        release = datetime.combine(date(y, m, d), time(8, 30), ZoneInfo("America/New_York"))
        for offset in OFFSETS:
            label = release.astimezone(timezone(timedelta(hours=offset)))
            anchors[label.strftime("%Y%m%d %H").encode()] = (release, kind, offset)

    counts = Counter()
    with ZipFile(BytesIO(download(pair, year, month))) as archive:
        [name] = [n for n in archive.namelist() if n.lower().endswith(".csv")]
        with archive.open(name) as quotes:
            for raw in quotes:
                if raw[:6] != f"{year}{month:02}".encode():
                    raise ValueError("Unexpected quote month")
                key = raw[:11]
                if key not in anchors:
                    continue
                minute, second = int(raw[11:13]), int(raw[13:15])
                if 25 <= minute < 30 or (minute == 30 and second < 30):
                    _, bid, ask, _ = raw.strip().split(b",")
                    if 0 < float(bid) <= float(ask):
                        counts[key, "after" if minute == 30 else "before"] += 1

    rows = []
    for key, (release, kind, offset) in anchors.items():
        before, after = counts[key, "before"], counts[key, "after"]
        rows.append({
            "pair": pair, "event": kind, "release_utc": release.astimezone(timezone.utc).isoformat(),
            "release_london": release.astimezone(ZoneInfo("Europe/London")).isoformat(),
            "offset_hypothesis": offset, "raw_anchor": key.decode() + ":30",
            "preceding_5_min_quotes": before, "first_30_seconds_quotes": after,
            "burst_over_baseline_rate": round(after * 10 / before, 2) if before else None,
        })
    return rows


if __name__ == "__main__":
    months = sorted({(year, month) for year, month, _, _ in ANCHORS})
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(audit, pair, year, month) for year, month in months for pair in PAIRS]
        print(json.dumps([row for job in jobs for row in job.result()], indent=2))
