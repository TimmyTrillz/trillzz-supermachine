"""Recover the original M31 signal with prior-day vintages and audit tick windows."""
from collections import Counter
import csv
from datetime import date
import io
import json
from pathlib import Path
from zipfile import ZipFile

from m21_quote_replay import CALENDAR, OUT, engine, sha256
from m31_fetch_vintages import CACHE, SERIES, bulk

ARENA = bulk.ARENA
SPEC = OUT / "m31-funding-stress-spec.txt"
QUOTE_AUDIT = OUT / "m21-execution-results.json"
COMMAND = "python -B work/m31_funding_preflight.py"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read_vintages():
    values = {series: {} for series in SERIES}
    hashes = {}
    for series in SERIES:
        for path in sorted(CACHE.glob(f"{series}_*.zip")):
            hashes[path.name] = digest(path)
            with ZipFile(path) as archive:
                for name in archive.namelist():
                    if not name.endswith(".csv"):
                        continue
                    with io.TextIOWrapper(archive.open(name), encoding="utf-8-sig", newline="") as handle:
                        records = csv.DictReader(handle)
                        assert records.fieldnames[0] == "observation_date"
                        columns = {}
                        for field in records.fieldnames[1:]:
                            prefix, label = field.split("_")
                            assert prefix == series
                            vintage = date(int(label[:4]), int(label[4:6]), int(label[6:]))
                            assert vintage not in values[series]
                            columns[field] = vintage
                            values[series][vintage] = {}
                        for rec in records:
                            observed = date.fromisoformat(rec["observation_date"])
                            for field, vintage in columns.items():
                                val = rec[field].strip()
                                if val and val != ".":
                                    assert observed <= vintage and observed not in values[series][vintage]
                                    values[series][vintage][observed] = val
    return values, hashes


def decide(day, vintage, values):
    missing = [s for s in SERIES if vintage not in values[s]]
    if missing:
        return {"input_status": "missing vintage", "missing_series": missing}
    sofr, dff = (values[s][vintage] for s in SERIES)
    eligible = sorted(d for d in sofr.keys() & dff.keys() if (day-d).days >= 4)
    if len(eligible) < 2:
        return {"input_status": "no eligible pair"}
    prior, current = eligible[-2:]
    if (day-current).days > 8 or (current-prior).days > 4:
        return {"input_status": "no eligible pair"}
    spread = float(sofr[current]) - float(dff[current])
    return {"input_status": "evaluated", "source_observation_date": current.isoformat(),
            "prior_observation_date": prior.isoformat(), "source_age_days": (day-current).days,
            "SOFR_pct": [sofr[prior], sofr[current]], "DFF_pct": [dff[prior], dff[current]],
            "original_spread_percentage_points": spread, "signal": spread >= .10}


def group(row):
    day = date.fromisoformat(row["date"])
    return day.year, (day.month-1)//3, day.weekday()


def summarize(rows, minimum_dates, minimum_shocks):
    signals = [r for r in rows if r.get("signal") is True]
    covered = [r for r in signals if r["tick_status"] == "covered"]
    matched = [r for r in covered if r["controls"]]

    def shocks(subset):
        return sorted({r["source_observation_date"] for r in subset})

    return {
        "eligible_days": len(rows), "rate_statuses": dict(Counter(r["input_status"] for r in rows)),
        "signal_days": len(signals), "distinct_shock_dates": len(shocks(signals)),
        "shock_dates": shocks(signals), "quote_covered_signal_days": len(covered),
        "signal_days_missing_tick_coverage": {r["date"]: r["tick_status"] for r in signals if r not in covered},
        "covered_signal_days_without_controls": [r["date"] for r in covered if not r["controls"]],
        "matched_signal_days": len(matched), "minimum_matched_signal_days": minimum_dates,
        "matched_signal_days_shortfall": max(0, minimum_dates-len(matched)),
        "matched_distinct_shock_dates": len(shocks(matched)), "minimum_distinct_shock_dates": minimum_shocks,
        "matched_shock_shortfall": max(0, minimum_shocks-len(shocks(matched))),
        "same_clock_covered_no_signal_dates": sum(r.get("signal") is False and r["tick_status"] == "covered"
                                                 for r in rows),
    }


def main():
    quote_audit = json.loads(QUOTE_AUDIT.read_bytes())
    assert quote_audit["calendar_sha256"] == digest(CALENDAR) and not quote_audit["return_replay_run"]
    quote_states = quote_audit["quote_coverage_by_date"]
    for name, item in quote_audit["archives"].items():
        assert digest(engine.MARKET / name) == item["sha256"]
    calendar = json.loads(CALENDAR.read_bytes())["calendar_rows"]
    assert len(calendar) == len(quote_states) == 506 and len(quote_audit["archives"]) == 24
    assert set(quote_states) == {r["date"] for r in calendar}
    values, vintage_hashes = read_vintages()
    rows = []
    for record in calendar:
        day, vintage = (date.fromisoformat(record[k]) for k in ("date", "prior_day_vintage"))
        assert (day-vintage).days == 1
        rows.append({"date": record["date"], "vintage": record["prior_day_vintage"],
                     "atr": record["atr"], "tick_status": quote_states[record["date"]],
                     **decide(day, vintage, values), "controls": []})
    controls = {}
    for row in rows:
        if row.get("signal") is False and row["tick_status"] == "covered":
            controls.setdefault(group(row), []).append(row["date"])
    for row in rows:
        if row.get("signal") is True:
            day = date.fromisoformat(row["date"])
            row["controls"] = sorted(controls.get(group(row), []),
                                     key=lambda k: (abs((date.fromisoformat(k)-day).days), k))[:3]
    periods = {year: summarize([r for r in rows if r["date"].startswith(year)], 15, 8)
               for year in ("2023", "2024")}
    periods["pooled"] = summarize(rows, 40, 20)
    pooled = periods["pooled"]
    gates = {"complete_prior_day_vintages": not pooled["rate_statuses"].get("missing vintage"),
             "all_signals_have_covered_tick_windows": not pooled["signal_days_missing_tick_coverage"],
             "all_covered_signals_have_controls": not pooled["covered_signal_days_without_controls"],
             "sample": all(not (p["matched_signal_days_shortfall"] or p["matched_shock_shortfall"])
                           for p in periods.values())}
    report = {
        "candidate": "ARN-D2-17 / M31", "decision": "PREFLIGHT PASS" if all(gates.values()) else "BLOCKED",
        "gates": gates, "periods": periods, "returns_opened": False, "holdout_opened": False,
        "prior_decisions": {"M55 v1": "SHELVED", "M23": "BLOCKED"},
        "vintage_zip_sha256": vintage_hashes, "quote_audit_sha256": digest(QUOTE_AUDIT),
        "calendar_sha256": digest(CALENDAR), "spec_sha256": digest(SPEC),
        "original_spec_sha256": digest(ARENA / "05_FROZEN_NEXT_BATCH.md"),
        "original_factory_sha256": digest(ARENA / "factory.py"), "script_sha256": digest(Path(__file__)),
        "reproduce": COMMAND, "ledger": rows,
    }
    path = OUT / "m31-funding-stress-preflight.json"
    path.write_text(json.dumps(report, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    print(report["decision"], json.dumps(periods, indent=2), flush=True)


if __name__ == "__main__":
    main()
