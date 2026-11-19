"""Prepare one owner-supplied normalized AUDUSD bid/ask export for research."""
from contextlib import contextmanager
import csv
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
import re
import shutil
from tempfile import TemporaryDirectory
from zoneinfo import ZoneInfo

from execution_offline import Quote, require_executable_quote
from tick_validation import audit_ticks, utc_timestamp


@dataclass(frozen=True)
class AudusdManifest:
    source: str
    source_sha256: str
    vendor_zone: str
    rights_evidence: str
    extreme_spread: Decimal
    gap_seconds: int


@contextmanager
def open_audusd(path, manifest):
    """Yield the complete audit and a single-pass UTC stream of positive spreads."""
    if not manifest.rights_evidence.strip() or not re.fullmatch(
            r'[0-9a-f]{64}', manifest.source_sha256):
        raise ValueError("source SHA-256 and usage rights evidence required")
    with TemporaryDirectory(prefix='audusd-audit-') as temporary:
        copy = Path(temporary) / 'source.csv'
        shutil.copyfile(path, copy)
        audit = audit_ticks(copy, source=manifest.source, zone_name=manifest.vendor_zone,
                            extreme_spread=manifest.extreme_spread, gap_seconds=manifest.gap_seconds)
        if audit['sha256'] != manifest.source_sha256 or not audit['structurally_valid']:
            raise ValueError("AUDUSD source checksum or structural audit failed")
        if audit['zero_spread'] == audit['rows']:
            raise ValueError("AUDUSD dataset has no positive-spread quotes")
        zone = ZoneInfo(manifest.vendor_zone)
        with copy.open(encoding='utf-8-sig', newline='') as stream:
            rows = csv.reader(stream, strict=True)
            next(rows)

            def quotes():
                for timestamp, raw_bid, raw_ask in rows:
                    bid, ask = Decimal(raw_bid), Decimal(raw_ask)
                    if bid == ask:
                        continue
                    quote = Quote(utc_timestamp(timestamp, zone), bid, ask)
                    require_executable_quote(quote)
                    yield quote

            yield audit, quotes()
