import csv
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
import io
from pathlib import Path
import subprocess
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
ARENA = Path.home() / "Downloads/workspace-01a1fae7-9df0-745d-99b4-d6786a0e1f6a/trillzz_factory"
CACHE = ROOT / "work/m21-vintages"
URL = "https://alfred.stlouisfed.org/series/downloaddata?seid="


def validate(blob, series, dates):
    with ZipFile(io.BytesIO(blob)) as z:
        fields = set()
        for name in z.namelist():
            if name.endswith(".csv"):
                rows = csv.reader(io.TextIOWrapper(z.open(name), encoding="utf-8-sig"))
                first, *headers = next(rows)
                assert first == "observation_date"
                fields.update(headers)
    assert fields == {f"{series}_{d:%Y%m%d}" for d in dates}, (series, dates[0], len(fields))


def fetch(job):
    series, dates = job
    out = CACHE / f"{series}_{dates[0]}_{dates[-1]}.zip"
    if out.exists():
        validate(out.read_bytes(), series, dates)
        return
    form = {"form[units]": "lin", "form[obs_start_date]": (dates[0] - timedelta(days=12)).isoformat(),
            "form[obs_end_date]": dates[-1].isoformat(),
            "form[entered_vintage_dates]": " ".join(d.isoformat() for d in dates),
            "form[file_type]": "2", "form[file_format]": "csv", "form[download_data]": ""}
    tmp = out.with_suffix(".tmp")
    args = ["curl.exe", "--silent", "--show-error", "--fail", "--max-time", "25"]
    for key, value in form.items():
        args.extend(("--data-urlencode", f"{key}={value}"))
    subprocess.run([*args, URL + series, "--output", str(tmp)], check=True)
    validate(tmp.read_bytes(), series, dates)
    tmp.replace(out)
    print(series, dates[0], dates[-1], len(dates), flush=True)


if __name__ == "__main__":
    with (ARENA / "outputs/causal/day_stream_partial.csv").open(newline="") as f:
        dates = [date.fromisoformat(r["as_of_vintage"]) for r in csv.DictReader(f)]
    assert len(dates) == 506 and dates == sorted(set(dates))
    CACHE.mkdir(exist_ok=True)
    jobs = [(series, dates[i:i+20]) for i in range(0, len(dates), 20) for series in ("DGS2", "DGS10")]
    with ThreadPoolExecutor(max_workers=3) as pool:
        def attempt(job):
            try:
                fetch(job)
                return True
            except (OSError, ValueError, AssertionError, subprocess.CalledProcessError) as exc:
                print(job[0], job[1][0], type(exc).__name__, str(exc), flush=True)
                return False
        if not all(list(pool.map(attempt, jobs))):
            raise SystemExit("Some batches could not be retrieved. Valid batches were retained.")
