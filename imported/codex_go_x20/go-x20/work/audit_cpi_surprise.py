"""Reproduce the CPI experiment's local data and overlap preflight without replay."""

import csv
from datetime import date
from hashlib import sha256
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "outputs"
KIT = ROOT.parents[1] / "2026-11-25" / "new-chat" / "outputs" / "trillzz-autonomy-kit"
REVIEW = ROOT.parent / "go-x20-2" / "outputs"
CALENDAR = KIT / "data/calendar/forex_factory_historical_2007_2025.json"
SHARED = ROOT.parents[3] / "Downloads/TRILLZZ_SHARED_REGISTRY/SHARED_REGISTRY.csv"
MINIMUM = 12
BLOCK_YEARS = {"development_a": (2018, 2020), "development_b": (2021, 2023)}


def load(path):
    return json.loads(path.read_bytes())


def fingerprint(path):
    return sha256(path.read_bytes()).hexdigest()


def block_inventory(calendar, first, last):
    rows = [
        row for row in calendar
        if row["country"] == "USD" and row["event"] == "CPI m/m"
        and first <= date.fromisoformat(row["timestamp_utc"][:10]).year <= last
    ]
    months = [
        f"{year:04}{month:02}" for year in range(first, last + 1)
        for month in range(1, 13)
    ]
    existing = {
        month for month in months
        if (ROOT / "work" / "quotes" / f"EURUSD_{month}.zip").is_file()
    }
    return {
        "first_release_date_inclusive": f"{first}-01-01",
        "last_release_date_inclusive": f"{last}-12-31",
        "unverified_calendar_rows": [
            {"raw_event_label_time": row["timestamp_utc"], "source_row": row["source_row"]}
            for row in rows
        ],
        "calendar_keys": sorted(set().union(*(row.keys() for row in rows))),
        "archive_dates_and_first_prints": "BLS archive identified; complete per-release join pending",
        "qualified_rows_in_local_consensus_source": 0,
        "local_eurusd_bid_ask_months": sorted(existing),
        "missing_local_eurusd_bid_ask_months": [m for m in months if m not in existing],
        "joined_eligible_releases": 0,
        "minimum_non_tie_releases": MINIMUM,
        "minimum_each_direction": 3,
        "pnl_and_rank": None,
    }


def main():
    spec = OUTPUT / "eurusd-cpi-surprise-spec.txt"
    calendar = load(CALENDAR)
    blocks = {
        name: block_inventory(calendar, *years) for name, years in BLOCK_YEARS.items()
    }
    assert all(len(b["unverified_calendar_rows"]) == 36 for b in blocks.values())
    assert all(not {"forecast", "consensus", "consensus_published_at"} & set(b["calendar_keys"])
               for b in blocks.values())
    assert all(not b["local_eurusd_bid_ask_months"] for b in blocks.values())
    assert len(load(OUTPUT / "eurusd-us-short-confirmation.json")["trade_ledger"]) > 0
    assert len(load(OUTPUT / "eurusd-london-fix-test.json")["trade_ledger"]) > 0
    with SHARED.open(encoding="utf-8-sig", newline="") as stream:
        shared_rows = list(csv.DictReader(stream))
    vix = load(REVIEW / "vix-usdcad-development-results.json")
    result = {
        "decision": "INSUFFICIENT EVIDENCE",
        "first_gate_failed": "verified_event_inputs_and_minimum_non_tie_sample",
        "spec_sha256": fingerprint(spec),
        "frozen_rule_replayed": False,
        "holdout": {
            "type": "prospective",
            "first": "2027-01-01", "last": "2029-12-31",
            "opened": False, "pnl_and_rank": None,
        },
        "development": blocks,
        "overlap": {
            "Review trading bot videos": {
                "eurusd_outcome_date_ranges": [
                    "2025-07 through 2025-12 (London fix, separate hours)",
                    "2026-02 through 2026-04 (U.S. session short)",
                    "2026-05 through 2026-10 (session drift and sweep)",
                ],
                "ledgers": ["eurusd-london-fix-test.json", "eurusd-us-short-confirmation.json",
                            "backtest-results.json"],
            },
            "autonomous trading bot": {
                "candidate_report_files": len(list((KIT / "evidence/research-candidates").rglob("report.json"))),
                "local_decision_ledger_rows": len(load(KIT / "registry/decision-ledger.json")["decisions"]),
                "shared_registry_rows": len(shared_rows),
                "documented_eurusd_outcome": "2019 moving-average crossover, prior outcome explicitly reported in chat",
                "data_overlap": "2018 through 2023 EURUSD M15 inventory. Bars cannot certify quote windows.",
                "calendar_sha256": fingerprint(CALENDAR),
                "calendar_warning": "Raw calendar dates and clock labels are not authoritative. For example the row labeled 2022-08-09T19:30:00Z corresponds to a BLS release on August 10 at 12:30Z.",
            },
            "Review trading bot complexity": {
                "related_experiment": "USD/CAD VIX shock; separate pair and signal",
                "saved_decision": vix["decision"],
            },
            "prior_cpi_specific_replay_found_in_surfaces_reviewed": False,
        },
        "sources": {
            "first_release_archive": "https://www.bls.gov/bls/news-release/cpi.htm",
            "example": {
                "reference_month": "2022-07",
                "release_utc": "2022-08-10T12:30:00Z",
                "first_actual_percent": "0.0",
                "pre_release_reuters_consensus_percent": "0.2",
                "first_release": "https://www.bls.gov/news.release/archives/cpi_08102022.htm",
                "timestamped_preview": "https://kelo.com/2022/08/10/u-s-consumer-price-growth-expected-to-slow-due-to-lower-gasoline-costs/",
                "status": "source feasibility example only; no bid/ask tape joined or outcome computed",
            },
            "historical_point_in_time_provider_lead": "https://www.lseg.com/en/data-catalogue/economics/economic-macro-forecasts/reuters-polls-consensus",
            "alternative_provider_lead": "https://www.prnewswire.com/news-releases/bloomberg-introduces-point-in-time-economic-data-to-power-quantitative-research-and-strategy-development-302765281.html",
            "vendor_access": "No eligible point-in-time export present. Coverage for the exact series and publication timestamps on the frozen dates remains unverified.",
            "bid_ask_provider_lead": "https://www.dukascopy.com/api/data/get/historical-data-export",
        },
        "missing_input": [
            "Development release-by-release census with release_id, reference_month, official release_utc and first BLS headline CPI-U month-over-month seasonally adjusted percent and source.",
            "For the same releases, survey consensus percent and consensus_publication_utc earlier than release_utc with provenance, including explicit missing records for coverage audit.",
            "EUR/USD UTC bid/ask ticks from at least release minus 5 seconds through release plus 30 minutes and 5 seconds for eligible releases in both development blocks.",
        ],
        "reproduce_preflight": "python -B work/audit_cpi_surprise.py",
    }
    path = OUTPUT / "eurusd-cpi-surprise-ledger.json"
    path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    for name, block in blocks.items():
        print(name, len(block["unverified_calendar_rows"]), "calendar rows;",
              block["joined_eligible_releases"], "eligible releases;",
              len(block["missing_local_eurusd_bid_ask_months"]), "missing local bid/ask months")
    print(result["decision"], path.name)


if __name__ == "__main__":
    main()
