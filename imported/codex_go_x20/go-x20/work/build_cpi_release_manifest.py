"""Build the frozen CPI experiment's release and consensus coverage ledger."""

import csv
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
from zoneinfo import ZoneInfo


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "outputs"
NEW_YORK = ZoneInfo("America/New_York")
RULES = OUTPUT / "eurusd-cpi-surprise-spec.txt"
FIRST_PRINTS = ROOT / "work/cpi_bls_first_prints.tsv"
FROZEN_DIGEST = "c74f44ffef470ec838c61a379d83d6ed69938f820cdf393f092d100b739148d3"
REUTERS = {
    "2022-08-10": {
        "consensus_percent": "0.2",
        "source": "Reuters preview syndicated by KELO-AM",
        "source_url": "https://kelo.com/2022/08/10/u-s-consumer-price-growth-expected-to-slow-due-to-lower-gasoline-costs/",
        "published_displayed": "2022-08-10 00:05",
        "published_at_utc": None,
        "inferred_published_at_utc": "2022-08-10T05:05:00Z",
        "evidence": "Syndicator displays a publication clock, and text is a preview. The page does not label the clock's zone. The UTC conversion assumes the Sioux Falls station's local time.",
        "status": "preview_found_exact_publication_clock_unverified",
    }
}


def release_rows():
    with FIRST_PRINTS.open(encoding="utf-8", newline="") as source:
        raw_releases = list(csv.DictReader(source, delimiter="\t"))
    rows = []
    for raw in raw_releases:
        release_day = date.fromisoformat(raw["release_date_et"])
        clock = datetime.combine(release_day, time(8, 30), NEW_YORK)
        if raw["bls_clock_label"] != "ET":
            assert raw["bls_clock_label"] == clock.tzname(), raw
        bls_id = f"cpi_{release_day:%m%d%Y}."
        assert bls_id in raw["bls_url"], raw
        assert Decimal(raw["actual_mom_pct"]).is_finite(), raw
        prior_month = release_day.replace(day=1) - timedelta(days=1)
        event = release_day.isoformat()
        leads = REUTERS.get(event)
        missing_fields = ["consensus_publication_utc", "verified_pre_release_provenance"]
        if not leads:
            missing_fields = ["consensus_mom_pct", "consensus_source_url", *missing_fields]
        rows.append({
            "event_id": f"BLS-CPI-U-MOM-SA-{event}",
            "development_block": "2018–2020" if release_day.year <= 2020 else "2021–2023",
            "reference_month": f"{prior_month:%Y-%m}",
            "release_utc": clock.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "release_time_evidence": "Release-day BLS notice, 08:30 New York embargo expiration",
            "first_print_headline_cpi_mom_sa_pct": raw["actual_mom_pct"],
            "bls_first_print_url": raw["bls_url"],
            "verified_consensus_mom_pct": None,
            "verified_consensus_publication_utc": None,
            "consensus_source_lead": leads,
            "missing_consensus_fields": missing_fields,
            "bid_ask_coverage": "not requested while consensus gate is unmet",
            "eligible_for_replay": False,
        })
    assert len(rows) == 72
    assert len({row["event_id"] for row in rows}) == 72
    assert len({row["reference_month"] for row in rows}) == 72
    assert Counter(row["development_block"] for row in rows) == {"2018–2020": 36, "2021–2023": 36}
    return rows


def main():
    assert sha256(RULES.read_bytes()).hexdigest() == FROZEN_DIGEST
    rows = release_rows()
    manifest = {
        "decision": "INSUFFICIENT EVIDENCE",
        "first_failed_gate": "pre-release consensus provenance and sample coverage",
        "frozen_spec_sha256": FROZEN_DIGEST,
        "scope": "Release dates January 2018 through December 2023, not reference dates.",
        "bls_archive_index": "https://www.bls.gov/bls/news-release/cpi.htm",
        "metric": "All-items U.S. CPI-U, seasonally adjusted percentage change from prior month",
        "checks": {
            "first_prints_with_official_release_time": len(rows),
            "verified_consensus_records": 0,
            "dated_consensus_preview_with_unverified_utc_clock": len(REUTERS),
            "minimum_non_ties_per_block": 12,
            "minimum_each_direction_per_block": 3,
            "new_bid_ask_windows_fetched": 0,
            "replay_ran": False,
            "prospective_holdout_2027_2029_opened": False,
        },
        "consensus_source_audit": {
            "existing_reuters_or_bloomberg_export": "No usable export in the searched Codex or Downloads artifacts.",
            "prior_local_core_cpi_work": "The November 2026 R09 evidence and December 2026 Issue 19 registration cover core CPI, outside the frozen blocks. Neither establishes a qualified historical survey archive for this metric.",
            "reuters_export_lead": "https://www.lseg.com/en/data-catalogue/economics/economic-macro-forecasts/reuters-polls-consensus",
            "bloomberg_export_lead": "https://www.prnewswire.com/news-releases/bloomberg-introduces-point-in-time-economic-data-to-power-quantitative-research-and-strategy-development-302765281.html",
            "trading_economics_review": "The documented calendar point-in-time example preserves release-time fields, but LastUpdate is an event-row timestamp. It does not establish when the consensus became available before release.",
            "trading_economics_docs": "https://docs.tradingeconomics.com/economic_calendar/point-in-time/",
        },
        "reproduction_command": "python -B work/build_cpi_release_manifest.py",
        "release_manifest": rows,
    }
    path = OUTPUT / "eurusd-cpi-release-manifest-2018-2023.json"
    path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(rows)} BLS first prints with UTC clocks, 0 verified consensus timestamps")
    print(manifest["decision"], path.name)


if __name__ == "__main__":
    main()
