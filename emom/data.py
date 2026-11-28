"""Verified local EMOM pack loading; performs no performance calculations."""

from __future__ import annotations

import csv
import hashlib
from datetime import date
from pathlib import Path


MACRO_COUNTRY_BY_CURRENCY = {
    "AUD": "AU", "CAD": "CA", "CHF": "CH", "EUR": "EA",
    "GBP": "GB", "JPY": "JP", "NOK": "NO", "NZD": "NZ", "SEK": "SE",
}


def _hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_emom_pack(data_dir: str | Path, expected_manifest_sha256: str,
                   verify_series_hashes: bool = True) -> tuple[dict, dict]:
    """Read all manifest-listed CSVs and verify their recorded bytes/horizon."""
    root = Path(data_dir)
    manifest_path = root / "MANIFEST.csv"
    if _hash(manifest_path).upper() != expected_manifest_sha256.upper():
        raise ValueError("MANIFEST.csv SHA-256 mismatch")
    with manifest_path.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != 59:
        raise ValueError(f"Expected 59 manifest rows, found {len(rows)}")
    macro = {currency: {} for currency in MACRO_COUNTRY_BY_CURRENCY}
    fx_series = {}
    for row in rows:
        if row.get("status") != "OK":
            raise ValueError(f"Non-OK manifest series: {row['file']}")
        path = root / row["file"]
        if not path.is_file():
            raise FileNotFoundError(f"Missing manifest series: {row['file']}")
        if verify_series_hashes and _hash(path).lower() != row["sha256"].lower():
            raise ValueError(f"Series SHA-256 mismatch: {row['file']}")
        with path.open(newline="", encoding="utf-8-sig") as handle:
            reader = csv.DictReader(handle)
            columns = reader.fieldnames or []
            value_column = row["series_id"]
            if value_column not in columns or "observation_date" not in columns:
                raise ValueError(f"Unexpected CSV columns: {row['file']}")
            values = {}
            for item in reader:
                observation_date = date.fromisoformat(item["observation_date"][:10])
                text = (item.get(value_column) or "").strip()
                values[observation_date] = (
                    None if text in {"", ".", "NA", "NaN"} else float(text))
        if any(day.year > 2024 for day in values):
            raise ValueError(f"2025+ observation found in {row['file']}")
        if row["variable"] == "FX_DAILY":
            fx_series[row["country_or_ccy"]] = values
        else:
            country = row["country_or_ccy"]
            currencies = [currency for currency, macro_country
                          in MACRO_COUNTRY_BY_CURRENCY.items()
                          if macro_country == country]
            if not currencies:
                continue  # US macro is not an EMOM portfolio currency.
            currency = currencies[0]
            macro[currency][row["variable"]] = {
                "frequency": row["frequency"], "values": values,
            }
    if set(fx_series) != set(MACRO_COUNTRY_BY_CURRENCY):
        raise ValueError("The FX series set does not match the nine-currency universe")
    return macro, fx_series


def usd_per_currency_rates(fx_series: dict[str, dict[date, float]]) -> dict[str, dict[date, float]]:
    """Orient each FRED H.10 series as USD per one unit of foreign currency."""
    inverted = {"CAD", "CHF", "JPY", "NOK", "SEK"}
    result = {}
    for currency, observations in fx_series.items():
        result[currency] = {}
        for day, value in observations.items():
            if value is None or value <= 0:
                continue
            result[currency][day] = 1.0 / value if currency in inverted else value
    return result


def common_spot_calendar(spot_by_currency: dict[str, dict[date, float]]) -> tuple[list[date], int, dict[str, dict[date, float]]]:
    """Keep only dates with valid observations for all nine DEX crosses."""
    if not spot_by_currency:
        return [], 0, {}
    date_sets = [set(series) for series in spot_by_currency.values()]
    union = set().union(*date_sets)
    common = set.intersection(*date_sets)
    calendar = sorted(common)
    aligned = {currency: {day: values[day] for day in calendar}
               for currency, values in spot_by_currency.items()}
    return calendar, len(union - common), aligned


def forward_fill_spot_calendar(spot_by_currency: dict[str, dict[date, float]],
                               calendar: list[date] | None = None
                               ) -> tuple[list[date], dict[str, dict[date, float]]]:
    """Carry the last observed noon quote across dates with no new observation."""
    calendar = (sorted(set().union(*(set(series) for series in spot_by_currency.values())))
                if calendar is None else sorted(calendar))
    filled = {currency: {} for currency in spot_by_currency}
    last = {currency: None for currency in spot_by_currency}
    for day in calendar:
        for currency, series in spot_by_currency.items():
            if day in series:
                last[currency] = series[day]
            if last[currency] is not None:
                filled[currency][day] = last[currency]
    return calendar, filled


def instrument_pair_prices(spot_by_currency: dict[str, dict[date, float]]) -> dict[str, dict[date, float]]:
    """Convert USD-per-currency values into the FundedNext USD-cross symbols."""
    pair_for_currency = {
        "AUD": ("AUDUSD", False), "CAD": ("USDCAD", True),
        "CHF": ("USDCHF", True), "EUR": ("EURUSD", False),
        "GBP": ("GBPUSD", False), "JPY": ("USDJPY", True),
        "NOK": ("USDNOK", True), "NZD": ("NZDUSD", False),
        "SEK": ("USDSEK", True),
    }
    prices = {}
    for currency, (symbol, inverse) in pair_for_currency.items():
        rates = spot_by_currency[currency]
        prices[symbol] = {day: (1.0 / value if inverse else value)
                          for day, value in rates.items()}
    return prices


def month_end_dates(calendar: list[date]) -> list[date]:
    last_by_month = {}
    for day in calendar:
        last_by_month[(day.year, day.month)] = day
    return list(last_by_month.values())
