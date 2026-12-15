from bisect import bisect_right
from collections import Counter
import csv
from datetime import date, timedelta
from hashlib import file_digest
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
ARENA = Path.home() / "Downloads/workspace-01a1fae7-9df0-745d-99b4-d6786a0e1f6a/trillzz_factory"
ORIGINAL = ARENA.parent / "trillzz_d2_continuation/prior_d2"
SP500 = ARENA / "engine/macro_data/SP500.csv"
VINTAGE_DOC = "https://alfred.stlouisfed.org/series/downloaddata?seid=SP500"
SERIES_DOC = "https://fred.stlouisfed.org/series/SP500"


def digest(path):
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def read_json(path):
    return json.loads(path.read_bytes())


def read_index():
    meta = next(x for x in read_json(SP500.with_name("provenance.json")) if x["series"] == "SP500")
    assert digest(SP500) == meta["sha256"]
    with SP500.open(newline="") as stream:
        pairs = [(date.fromisoformat(row["observation_date"]), float(row["SP500"]))
                 for row in csv.DictReader(stream) if row["SP500"].strip() not in ("", ".")]
    dates, levels = zip(*pairs, strict=True)
    assert dates == tuple(sorted(set(dates))) and dates[-1] <= date(2024, 12, 31)
    return dates, levels, meta


def provisional(day, closes, levels):
    idx = bisect_right(closes, day - timedelta(days=4)) - 1
    if idx < 1:
        return {"state": "no eligible pair"}
    previous, current = closes[idx - 1], closes[idx]
    if (day - current).days > 8 or (current - previous).days > 4:
        return {"state": "no eligible pair"}
    change = levels[idx] / levels[idx - 1] - 1.0
    return {"state": "evaluated", "latest_close_date": current.isoformat(),
            "prior_close_date": previous.isoformat(), "latest_close_lag_days": (day - current).days,
            "signal": change <= -0.01}


def group_for(day):
    return day.year, (day.month - 1) // 3, day.weekday()


def summarize(rows):
    selected = [r for r in rows if r["provisional"].get("signal")]
    covered = [r for r in selected if r["tick_status"] == "covered"]
    matched = [r for r in covered if r["provisional_controls"]]
    def clusters(events):
        return len({r["provisional"]["latest_close_date"] for r in events})
    return {"calendar_dates": len(rows), "proven_point_in_time_days": 0,
            "signal_days_latest_vintage_only": len(selected), "distinct_shocks_latest_vintage_only": clusters(selected),
            "signal_days_with_tick_windows": len(covered), "distinct_shocks_with_tick_windows": clusters(covered),
            "signal_days_with_ticks_and_provisional_controls": len(matched),
            "distinct_shocks_with_ticks_and_provisional_controls": clusters(matched),
            "signal_tick_failures": dict(Counter(r["tick_status"] for r in selected if r not in covered))}


def main():
    calendar = OUT / "m21-point-in-time-calendar.json"
    previous = OUT / "m21-execution-results.json"
    source = read_json(previous)
    assert digest(calendar) == source["calendar_sha256"] and not source["return_replay_run"]
    aud = read_json(calendar)
    days = [date.fromisoformat(r["date"]) for r in aud["calendar_rows"]]
    assert len(days) == 506 and days == sorted(set(days))
    assert set(source["quote_coverage_by_date"]) == {d.isoformat() for d in days}
    assert len(source["archives"]) == 24
    for name, metadata in source["archives"].items():
        assert digest(ROOT / "work/m21-ticks" / name) == metadata["sha256"], name
    closes, levels, licensed_source = read_index()
    rows = []
    groups = {}
    for day in days:
        key = day.isoformat()
        feature = provisional(day, closes, levels)
        covered = source["quote_coverage_by_date"][key]
        rows.append({"date": key, "required_vintage_as_of": (day - timedelta(days=1)).isoformat(),
                     "point_in_time_evidence": "unverified", "provisional": feature, "tick_status": covered})
        if feature.get("signal") is False and covered == "covered":
            groups.setdefault(group_for(day), []).append(day)
    for day, row in zip(days, rows, strict=True):
        if row["provisional"].get("signal"):
            eligible = groups.get(group_for(day), [])
            row["provisional_controls"] = [d.isoformat() for d in sorted(eligible,
                key=lambda d: (abs((d - day).days), d))[:3]]
    original_csv = ORIGINAL / "D2-03_base_trades.csv"
    with original_csv.open(newline="") as handle:
        original = {(r["date"], r["macro_observation_date"], r["macro_previous_date"]) for r in csv.DictReader(handle)}
    proxy = {(r["date"], r["provisional"]["latest_close_date"], r["provisional"]["prior_close_date"])
             for r in rows if r["provisional"].get("signal")}
    assert original == proxy, (original - proxy, proxy - original)
    annual = {y: summarize([r for r in rows if r["date"].startswith(y)]) for y in ("2023", "2024")}
    annual["all"] = summarize(rows)
    covered = annual["all"]["signal_days_with_ticks_and_provisional_controls"]
    report = {
        "candidate": "ARN-D2-03 / M23", "decision": "BLOCKED",
        "blocking_evidence": ["No matching prior-day vintage receipt for any of the 506 decisions.",
                              f"Only {covered} of 40 required provisional signals have verified tick windows and provisional controls."],
        "coverage": annual, "old_signal_rows_reproduced": len(original),
        "source": {"published_series": SERIES_DOC, "archival_export": VINTAGE_DOC,
                   "bulk_attempt_status": 404, "bulk_attempt_vintages": ["2023-06-01", "2024-07-01"],
                   "graph_probe_history": read_json(ORIGINAL.parent / "sp500_alfred_probe.json")["requests"],
                   "latest_snapshot_metadata": licensed_source},
        "spec_sha256": digest(OUT / "m23-sp500-audit-spec.txt"),
        "original_spec_sha256": digest(ORIGINAL / "01_FROZEN_D2_SPEC.md"),
        "original_ledger_sha256": digest(original_csv), "coverage_archive_sha256": digest(previous),
        "calendar_sha256": digest(calendar), "returns_opened": False, "holdout_opened": False,
        "ledger": rows, "reproduce": 'python -B "' + str(Path(__file__).resolve()) + '"',
        "prior_decisions": {"M01 exact USD/CHF rule": "CLOSED", "M21": "SHELVED"},
    }
    (OUT / "m23-sp500-preflight.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"verdict": report["decision"], "coverage": annual}, indent=2), flush=True)


if __name__ == "__main__":
    main()
