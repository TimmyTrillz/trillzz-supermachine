"""Match the development CPI roster and document why the survey gate is blocked."""
from collections import Counter
import csv
from datetime import datetime, timezone
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT.parent / "go-x20/outputs/eurusd-cpi-release-manifest-2018-2023.json"
ARCHIVE = ROOT.parents[1] / (
    "2026-11-25/new-chat/outputs/trillzz-autonomy-kit/data/calendar/raw/forex_factory_cache.csv"
)
KELO = ROOT / "work/cpi-consensus-evidence/reuters-jul-2022.html"
OUT = ROOT / "outputs/eurusd-cpi-consensus-source-audit.json"


def instant(value):
    probe = datetime.fromisoformat(value)
    if probe.utcoffset() is None:
        raise ValueError("publication time is not timezone-aware")
    return probe.astimezone(timezone.utc)


def hash_file(path):
    return sha256(path.read_bytes()).hexdigest()


def main():
    manifest = json.loads(SOURCE.read_bytes())
    official = {row["release_utc"][:10]: row for row in manifest["release_manifest"]}
    if len(official) != 72:
        raise ValueError("unexpected BLS roster")
    history = {}
    with ARCHIVE.open(encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            date_label = row["DateTime"][:10]
            if row["Currency"] != "USD" or row["Event"] != "CPI m/m":
                continue
            if date_label in official:
                if date_label in history:
                    raise ValueError(f"duplicate local calendar entry for {date_label}")
                history[date_label] = row
    page = KELO.read_text(encoding="utf-8")
    published, = re.findall(r'"datePublished"\s*:\s*"([^"]+)"', page)
    modified, = re.findall(r'"dateModified"\s*:\s*"([^"]+)"', page)
    previews = {
        "2022-06-10": {
            "provider": "Reuters poll",
            "reference_month": "2022-05",
            "forecast_mom_pct": "0.7",
            "publicly_available_no_later_than_utc": "2022-06-10T09:20:00Z",
            "evidence": [
                "https://fortune.com/2022/06/10/may-cpi-report-investors-fear-inflation-will-force-fed-to-raise-interest-rates-higher/",
                "https://www.investing.com/news/economy/cpi-preview-searching-for-inflation-cooling-trends-2835456",
            ],
            "timing_basis": "Fortune public preview timestamp, 05:20 America/New_York; Reuters preview corroborates value.",
        },
        "2022-08-10": {
            "provider": "Reuters poll",
            "reference_month": "2022-07",
            "forecast_mom_pct": "0.2",
            "publicly_available_no_later_than_utc": max(instant(published), instant(modified)).isoformat(),
            "evidence": ["https://kelo.com/2022/08/10/u-s-consumer-price-growth-expected-to-slow-due-to-lower-gasoline-costs/"],
            "timing_basis": "Reuters syndication datePublished and dateModified in page metadata.",
            "evidence_sha256": hash_file(KELO),
        },
    }
    ledger = []
    for date_label, row in sorted(official.items()):
        entry = {k: row[k] for k in ("event_id", "reference_month", "release_utc",
                                    "first_print_headline_cpi_mom_sa_pct", "bls_first_print_url")}
        past = history.get(date_label)
        entry["historical_calendar"] = None
        if past:
            actual = past["Actual"].removesuffix("%")
            forecast = past["Forecast"].removesuffix("%")
            entry["historical_calendar"] = {
                "raw_event_label": past["DateTime"], "forecast_mom_pct": forecast or None,
                "actual_mom_pct": actual or None,
                "actual_matches_bls_first_print": bool(actual) and
                    Decimal(actual) == Decimal(row["first_print_headline_cpi_mom_sa_pct"]),
                "forecast_publication_time": None,
            }
        evidence = previews.get(date_label)
        if evidence:
            if (evidence["reference_month"] != row["reference_month"] or
                    instant(evidence["publicly_available_no_later_than_utc"]) >= instant(row["release_utc"])):
                raise ValueError(f"invalid public preview match for {date_label}")
        entry.update(confirmed_public_preview=evidence, usable_vendor_consensus_vintage=None,
                     status="missing latest identifiable pre-release survey vintage")
        ledger.append(entry)
    results = {}
    for label, years in (("2018–2020", ("2018", "2019", "2020")),
                         ("2021–2023", ("2021", "2022", "2023"))):
        rows = [r for r in ledger if r["release_utc"][:4] in years]
        results[label] = dict(Counter({
            "official_releases": len(rows),
            "calendar_date_matches": sum(bool(r["historical_calendar"]) for r in rows),
            "calendar_forecasts_present": sum(bool((r["historical_calendar"] or {}).get("forecast_mom_pct"))
                                              for r in rows),
            "calendar_actual_matches": sum(bool((r["historical_calendar"] or {}).get("actual_matches_bls_first_print"))
                                           for r in rows),
            "public_previews_confirmed_before_release": sum(bool(r["confirmed_public_preview"]) for r in rows),
            "eligible_survey_export_rows": 0,
        }))
    data = {
        "decision": "BLOCKED", "results": results, "holdout_opened": False, "replay_run": False,
        "original_spec_sha256": manifest["frozen_spec_sha256"],
        "bls_manifest_sha256": hash_file(SOURCE), "retrospective_calendar_sha256": hash_file(ARCHIVE),
        "missing": ("A single provider's headline CPI-U seasonally adjusted month-over-month survey medians, "
                    "joined by reference month and release ID, with the publication or availability time of each "
                    "exact vintage and enough revision history to identify the last value before the BLS release."),
        "source_notes": {
            "local_calendar": "Matched only by wall-date label. Midnight labels are not BLS release instants and have no forecast publication metadata.",
            "public_previews": "Publication proves the stated value was public by that time, but does not identify the last survey update or supply an export.",
            "Bloomberg": "https://www.prnewswire.com/news-releases/bloomberg-introduces-point-in-time-economic-data-to-power-quantitative-research-and-strategy-development-302765281.html",
            "LSEG": "https://www.lseg.com/en/data-catalogue/economics/economic-macro-forecasts/reuters-polls-consensus",
            "Trading Economics": "https://docs.tradingeconomics.com/economic_calendar/point-in-time/",
            "connected_vendor": None,
        },
        "reproduce": "python -B work/audit_cpi_consensus_sources.py",
        "ledger": ledger,
    }
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
    print(json.dumps(results, ensure_ascii=True), flush=True)


if __name__ == "__main__":
    main()
