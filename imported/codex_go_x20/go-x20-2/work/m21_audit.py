from collections import Counter
import csv
from datetime import date, timedelta
from decimal import Decimal
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
ARENA = Path.home() / "Downloads/workspace-01a1fae7-9df0-745d-99b4-d6786a0e1f6a/trillzz_factory"
sys.path.insert(0, str(ARENA / "engine"))
import execution_d1 as frozen

SERIES = ("DGS2", "DGS10")
ORIGINAL = ARENA.parent / "trillzz_d2_continuation/prior_d2"


def hash_file(path):
    return sha256(path.read_bytes()).hexdigest()


def read_bulk():
    tables = {s: {} for s in SERIES}
    hashes = {}
    for file in sorted((ROOT / "work/m21-vintages").glob("*.zip")):
        series = file.name.split("_")[0]
        hashes[file.name] = hash_file(file)
        with ZipFile(file) as z:
            for name in z.namelist():
                if not name.endswith(".csv"):
                    continue
                with io.TextIOWrapper(z.open(name), encoding="utf-8-sig", newline="") as handle:
                    reader = csv.DictReader(handle)
                    assert reader.fieldnames[0] == "observation_date"
                    columns = {k: date.fromisoformat(f"{k[-8:-4]}-{k[-4:-2]}-{k[-2:]}")
                               for k in reader.fieldnames[1:] if k.startswith(series + "_")}
                    assert len(columns) == len(reader.fieldnames) - 1
                    for vintage in columns.values():
                        assert vintage not in tables[series]
                        tables[series][vintage] = {}
                    for row in reader:
                        observed = date.fromisoformat(row["observation_date"])
                        for name, vintage in columns.items():
                            value = row[name].strip()
                            if value in {"", "."}:
                                continue
                            assert observed <= vintage, (series, observed, vintage)
                            tables[series][vintage][observed] = Decimal(value)
    return tables, hashes


def read_local(series, vintage):
    p = ARENA / "data/alfred_snapshots" / f"{series}_{vintage:%Y%m%d}.csv"
    if not p.is_file():
        return None
    name = p.stem
    with p.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        assert reader.fieldnames == ["observation_date", name]
        return {date.fromisoformat(r["observation_date"]): Decimal(r[name]) for r in reader
                if r[name].strip() not in {"", "."}}


def reconstruct(day, rates):
    paired = sorted(d for d in rates["DGS2"].keys() & rates["DGS10"].keys()
                    if (day - d).days >= 4)
    if len(paired) < 2:
        return {"status": "no eligible pair"}
    p, c = paired[-2:]
    if (day - c).days > 8 or (c - p).days > 4:
        return {"status": "no eligible pair"}
    values = {s: [rates[s][d] for d in (p, c)] for s in SERIES}
    old2, now2 = values["DGS2"]
    old10, now10 = values["DGS10"]
    original = (float(now10) - float(now2)) - (float(old10) - float(old2))
    exact = ((now10 - now2) - (old10 - old2)) * 100
    return {"status": "evaluated", "source_observation_date": c.isoformat(),
            "prior_observation_date": p.isoformat(), "DGS2_pct": list(map(str, values["DGS2"])),
            "DGS10_pct": list(map(str, values["DGS10"])), "curve_change_bp": float(exact),
            "original_float_pct": original, "signal": original >= .05, "exact_signal": exact >= 5}


def audit():
    frozen.ROOT = ARENA / "data"
    aud = frozen.load("AUDUSD")
    _, atr = frozen.day_history(aud)
    dates = [d for d in sorted(set(aud.index.date))
             if d.year in (2023, 2024) and d.weekday() < 5 and frozen.prev_weekday(d) in atr]
    with (ARENA / "outputs/causal/day_stream_partial.csv").open(newline="") as f:
        prior = list(csv.DictReader(f))
    assert [d.isoformat() for d in dates] == [r["trade_date"] for r in prior] and len(dates) == 506
    tables, hashes = read_bulk()
    rows, crosschecks = [], 0
    for day, prev_result in zip(dates, prior, strict=True):
        vintage = day - timedelta(days=1)
        row = {"date": day.isoformat(), "prior_day_vintage": vintage.isoformat(),
               "old_causal_status": prev_result["status"], "atr": float(atr[frozen.prev_weekday(day)])}
        pair = {}
        for s in SERIES:
            local = read_local(s, vintage)
            archived = tables[s].get(vintage)
            if local is not None and archived is not None:
                oldest = vintage - timedelta(days=11)
                assert local == {d: v for d, v in archived.items() if oldest <= d <= vintage}
                crosschecks += 1
            if archived is not None:
                pair[s] = archived
            elif local is not None:
                pair[s] = local
        if len(pair) < 2:
            row.update(status="missing paired vintage", missing=sorted(set(SERIES) - pair.keys()))
        else:
            row.update(reconstruct(day, pair))
        rows.append(row)
    by_year = {}
    for year in ("2023", "2024", "all"):
        subset = [r for r in rows if year == "all" or r["date"].startswith(year)]
        signals = [r for r in subset if r.get("signal")]
        by_year[year] = {"eligible_dates": len(subset),
                         "coverage_status": dict(Counter(r["status"] for r in subset)),
                         "signal_trade_dates": len(signals),
                         "distinct_shock_dates": len({r["source_observation_date"] for r in signals}),
                         "float_threshold_disagreements": sum(
                             r.get("signal") != r.get("exact_signal") for r in subset)}
    with (ARENA / "data/alfred_selected_event_audit.csv").open(newline="") as f:
        exceptions = [r for r in csv.DictReader(f) if r["status"] == "observation_unavailable"]
    repairs = {r["date"]: {k: v for k, v in r.items() if k != "atr"} for r in rows
               if r["date"] in {e["trade_date"] for e in exceptions}}
    result = {"calendar": by_year, "old_selected_unavailable": exceptions, "reconstructed_choices": repairs,
              "bulk_zip_sha256": hashes, "independent_cached_vintage_matches": crosschecks,
              "frozen_d2_spec_sha256": hash_file(ORIGINAL / "01_FROZEN_D2_SPEC.md"),
              "repair_spec_sha256": hash_file(OUT / "m21-audit-spec.txt"),
              "returns_opened": False, "holdout_opened": False, "calendar_rows": rows}
    (OUT / "m21-point-in-time-calendar.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: result[k] for k in ("calendar", "reconstructed_choices",
                                           "independent_cached_vintage_matches")}, indent=2), flush=True)


if __name__ == "__main__":
    audit()
