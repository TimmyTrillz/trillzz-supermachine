"""Score one frozen development-only EUR/USD short from archived broker endpoints."""

import argparse
from collections import Counter
import csv
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean
import sys


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
ART = HERE / "artifacts"
AUDIT = ROOT / "execution-feasibility-audit"
TAPE = AUDIT / "artifacts/windows.jsonl"
AUDIT_SUMMARY = AUDIT / "artifacts/summary.json"
CALENDAR = ROOT / "cash-open-study/artifacts/calendar-opportunities.csv"
BOOTSTRAP = ROOT / "event-study/analyze.py"
INPUTS = (HERE / "PROTOCOL.md", HERE / "run.py", AUDIT / "PROTOCOL.md", TAPE, AUDIT_SUMMARY, CALENDAR, BOOTSTRAP)
CLOCKS = ("15:00", "12:00")
SCENARIOS = ("baseline", "stress")
YEARS = ("2023", "2024", "2025", "2026")
SEALED = "2026-11-01"
ENTRY_STATUSES = {"usable", "exit_quote_missing", "path_gap_over_60s"}

sys.path.insert(0, str(BOOTSTRAP.parent))
from analyze import interval


def checksum(path):
    return sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2)+"\n", encoding="utf-8")


def load_rows():
    audit = json.loads(AUDIT_SUMMARY.read_text())
    if audit["windows_log_sha256"] != checksum(TAPE) or audit["sealed_from"] != SEALED:
        raise RuntimeError("Archived quote endpoints did not match audit provenance")
    with CALENDAR.open(newline="", encoding="utf-8-sig") as f:
        dates = [row["date"] for row in csv.DictReader(f)]
    if len(dates) != 961 or dates != sorted(set(dates)) or dates[0] != "2023-01-03" or dates[-1] != "2026-10-30":
        raise RuntimeError("Unexpected development calendar")
    rows = {}
    with TAPE.open(encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            if row["date"] >= SEALED:
                raise RuntimeError("Sealed date present in audit")
            if row["london_clock"] in CLOCKS:
                key = (row["scenario"], row["date"], row["london_clock"])
                if key in rows:
                    raise RuntimeError(f"Duplicate outcome row: {key}")
                rows[key] = row
    if rows.keys() != {(scenario, day, clock) for scenario in SCENARIOS for day in dates for clock in CLOCKS}:
        raise RuntimeError("Audit coverage does not reconcile with frozen calendar")
    return dates, rows


def preflight(dates, rows):
    manifest = {"sealed_from": SEALED, "calendar_dates": len(dates), "audit_quotes_sha256": checksum(TAPE),
                "scenarios": {}}
    for scenario in SCENARIOS:
        entries = Counter()
        usable = Counter()
        controls = Counter()
        paired = Counter()
        for day in dates:
            event, control = (rows[scenario, day, clock]["status"] for clock in CLOCKS)
            year = day[:4]
            entries[year] += event in ENTRY_STATUSES
            usable[year] += event == "usable"
            controls[year] += control == "usable"
            paired[year] += event == control == "usable"
        total = sum(usable.values())
        manifest["scenarios"][scenario] = {
            "entries_by_year": dict(entries), "usable_events_by_year": dict(usable),
            "usable_controls_by_year": dict(controls), "paired_by_year": dict(paired),
            "paired_coverage": sum(paired.values()) / total if total else 0,
        }
    manifest["frequency_passed"] = all(
        manifest["scenarios"]["stress"]["entries_by_year"][year] >= 50 for year in YEARS
    )
    return manifest


def score_short(row):
    entry_bid, entry_ask, exit_bid, exit_ask = (
        row[k] for k in ("entry_bid", "entry_ask", "exit_bid", "exit_ask")
    )
    if not 1_800_000 <= row["exit_ms"] - row["entry_ms"] <= 1_805_000 or row["max_gap_ms"] > 60_000:
        raise RuntimeError(f"Archived path does not meet the frozen rules: {row['date']}")
    spread_in, spread_out = entry_ask-entry_bid, exit_ask-exit_bid
    limit = 8 if row["scenario"] == "stress" else 12
    if not 0 <= spread_in <= limit or spread_out < 0:
        raise RuntimeError(f"Archived spread does not meet the frozen rules: {row['date']}")
    midpoint = (entry_bid + entry_ask - exit_bid - exit_ask) / 20
    gross = (entry_bid - exit_ask) / 10
    extra = 1 + spread_in/20 if row["scenario"] == "stress" else 0
    net = round(gross - 1.4 - extra, 5)
    if abs(net - (midpoint - row["break_even_pips"])) > 1e-6:
        raise RuntimeError(f"Cost arithmetic disagrees with archive: {row['date']}")
    return {**row, "midpoint_pips": midpoint, "gross_pips": gross, "net_pips": net}


def describe(rows):
    return {
        "n": len(rows),
        **{key: mean(row[key] for row in rows) if rows else None
           for key in ("midpoint_pips", "gross_pips", "net_pips")},
        "positive_net_share": mean(row["net_pips"] > 0 for row in rows) if rows else None,
    }


def summarize(scored, paired):
    events = [row for row in scored if row["london_clock"] == CLOCKS[0]]
    def by_year(year):
        annual_events = [r for r in events if r["date"].startswith(year)]
        annual_pairs = [r for r in paired if r["date"].startswith(year)]
        return {"event": describe(annual_events), "pair_n": len(annual_pairs),
                "paired_net_pips": mean(r["net_increment_pips"] for r in annual_pairs) if annual_pairs else None}

    event_clusters, pair_clusters = {}, {}
    for row in events:
        day = date.fromisoformat(row["date"])
        key = day.year, (day.month-1)//3+1
        cluster = event_clusters.setdefault(key, [0, 0.0, 0.0])
        cluster[0] += 1
        cluster[1] += row["net_pips"]
    for row in paired:
        day = date.fromisoformat(row["date"])
        key = day.year, (day.month-1)//3+1
        cluster = pair_clusters.setdefault(key, [0, 0.0, 0.0])
        cluster[0] += 1
        cluster[1] += row["event"]["net_pips"]
        cluster[2] += row["net_increment_pips"]
    event_ci, pair_ci = interval(event_clusters), interval(pair_clusters)
    return {
        "all_events": describe(events), "all_controls": describe([r for r in scored if r["london_clock"] == CLOCKS[1]]),
        "matched_events": describe([r["event"] for r in paired]), "matched_controls": describe([r["control"] for r in paired]),
        "paired_coverage": len(paired)/len(events) if events else 0,
        "paired_gross_pips": mean(r["gross_increment_pips"] for r in paired) if paired else None,
        "paired_net_pips": mean(r["net_increment_pips"] for r in paired) if paired else None,
        "all_event_quarters": len(event_clusters), "paired_quarters": len(pair_clusters),
        "all_event_net_ci95": event_ci["event_net"] if event_ci else None,
        "paired_net_ci95": pair_ci["net_difference"] if pair_ci else None,
        "by_year": {year: by_year(year) for year in YEARS},
    }


def outcomes(dates, rows):
    manifest = preflight(dates, rows)
    pre_file = ART / "preflight.json"
    if checksum(pre_file) != (ART / "preflight.sha256").read_text().strip() or json.loads(pre_file.read_text()) != manifest:
        raise RuntimeError("Frozen preflight mismatch")
    if not manifest["frequency_passed"]:
        raise RuntimeError("Stress entry frequency failed before signed scoring")
    result, scored_log, paired_log = {}, [], []
    for scenario in SCENARIOS:
        scored = {(day, clock): score_short(rows[scenario, day, clock])
                  for day in dates for clock in CLOCKS if rows[scenario, day, clock]["status"] == "usable"}
        paired = []
        for day in dates:
            event, control = (scored.get((day, clock)) for clock in CLOCKS)
            if event is not None and control is not None:
                paired.append({"date": day, "scenario": scenario, "event": event, "control": control,
                               "net_increment_pips": event["net_pips"]-control["net_pips"],
                               "gross_increment_pips": event["gross_pips"]-control["gross_pips"]})
        result[scenario] = summarize(list(scored.values()), paired)
        scored_log.extend(scored.values())
        paired_log.extend(paired)
    stress = result["stress"]
    positive = lambda value: value is not None and value > 0
    gates = {
        "stress_at_least_50_usable_each_year": all(r["event"]["n"] >= 50 for r in stress["by_year"].values()),
        "at_least_60_percent_paired_both_scenarios": all(r["paired_coverage"] >= .60 for r in result.values()),
        "positive_all_event_net_both_scenarios": all(positive(r["all_events"]["net_pips"]) for r in result.values()),
        "positive_paired_net_both_scenarios": all(positive(r["paired_net_pips"]) for r in result.values()),
        "stress_at_least_eight_paired_quarters": stress["paired_quarters"] >= 8,
        "positive_stressed_lower_bounds": all(ci and ci[0] > 0 for ci in
                                             (stress["all_event_net_ci95"], stress["paired_net_ci95"])),
        "positive_stressed_net_in_three_years": sum(positive(r["event"]["net_pips"])
                                                   for r in stress["by_year"].values()) >= 3,
    }
    for name, records in (("outcomes.jsonl", scored_log), ("paired-outcomes.jsonl", paired_log)):
        (ART / name).write_text("".join(json.dumps(r)+"\n" for r in records), encoding="utf-8")
    report = {"preflight": manifest, "scenarios": result, "gates": gates, "advance": all(gates.values())}
    write_json(ART / "summary.json", report)
    print(json.dumps(report, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("preflight", "outcomes"))
    args = parser.parse_args()
    pins = (HERE / "frozen-inputs.sha256").read_text().splitlines()
    if pins != [f"{checksum(p)}  {p.relative_to(ROOT).as_posix()}" for p in INPUTS]:
        raise RuntimeError("Frozen code or input changed")
    dates, rows = load_rows()
    if args.stage == "preflight":
        ART.mkdir(exist_ok=True)
        manifest = preflight(dates, rows)
        path = ART / "preflight.json"
        write_json(path, manifest)
        (ART / "preflight.sha256").write_text(checksum(path)+"\n")
        print(json.dumps(manifest, indent=2))
    else:
        outcomes(dates, rows)


if __name__ == "__main__":
    main()
