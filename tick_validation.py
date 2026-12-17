"""Streaming audit of an immutable CSV quote export."""
import argparse
import csv
from datetime import UTC, datetime, timedelta
from decimal import Decimal, InvalidOperation
import hashlib
import io
import json
from zoneinfo import ZoneInfo


def utc_timestamp(value, zone):
    timestamp = datetime.fromisoformat(value)
    if timestamp.tzinfo is None:
        raise ValueError("explicit UTC offset required")
    utc = timestamp.astimezone(UTC)
    if timestamp.utcoffset() != utc.astimezone(zone).utcoffset():
        raise ValueError("offset disagrees with declared IANA zone")
    return utc


def audit_ticks(path, *, source, zone_name, extreme_spread, gap_seconds, on_quote=None):
    if not source.strip() or not extreme_spread.is_finite() or extreme_spread <= 0 or gap_seconds <= 0:
        raise ValueError("source and positive audit thresholds required")
    zone = ZoneInfo(zone_name)
    digest = hashlib.sha256()
    report = dict(source=source, zone=zone_name, rows=0, missing=0,
                  invalid=0, out_of_order=0, equal_timestamp=0, crossed=0,
                  zero_spread=0, extreme_spread=0, gaps=0, first_utc=None,
                  last_utc=None, schema_ok=False, extreme_threshold=str(extreme_spread),
                  gap_seconds=gap_seconds)
    previous = None
    with open(path, 'rb') as raw:
        for chunk in iter(lambda: raw.read(1024 * 1024), b''):
            digest.update(chunk)
        raw.seek(0)
        try:
            stream = io.TextIOWrapper(raw, encoding='utf-8-sig', newline='')
            try:
                rows = csv.reader(stream, strict=True)
                report['schema_ok'] = next(rows, None) == ['timestamp', 'bid', 'ask']
                if report['schema_ok']:
                    for row in rows:
                        report['rows'] += 1
                        if len(row) != 3 or any(not value.strip() for value in row):
                            report['missing' if len(row) < 3 or '' in [v.strip() for v in row]
                                   else 'invalid'] += 1
                            continue
                        try:
                            timestamp = utc_timestamp(row[0], zone)
                            bid, ask = map(Decimal, row[1:])
                            if any(not price.is_finite() or price <= 0 for price in (bid, ask)):
                                raise ValueError("invalid quote")
                        except (ValueError, OverflowError, InvalidOperation):
                            report['invalid'] += 1
                            continue
                        if previous is not None:
                            report['out_of_order'] += timestamp < previous
                            report['equal_timestamp'] += timestamp == previous
                            report['gaps'] += timestamp - previous > timedelta(seconds=gap_seconds)
                        previous = timestamp
                        report['first_utc'] = report['first_utc'] or timestamp.isoformat()
                        report['last_utc'] = timestamp.isoformat()
                        spread = ask - bid
                        report['crossed'] += spread < 0
                        report['zero_spread'] += spread == 0
                        report['extreme_spread'] += spread >= extreme_spread
                        if on_quote is not None and not any(
                            report[key] for key in ('missing', 'invalid', 'crossed', 'out_of_order')
                        ):
                            on_quote(timestamp, bid, ask)
            finally:
                stream.detach()
        except (csv.Error, UnicodeError):
            report['invalid'] += 1
        if raw.seekable():
            raw.seek(0)
            check = hashlib.sha256()
            for chunk in iter(lambda: raw.read(1024 * 1024), b''):
                check.update(chunk)
            if check.digest() != digest.digest():
                raise ValueError("source changed during audit")
    report['sha256'] = digest.hexdigest()
    report['structurally_valid'] = bool(report['schema_ok'] and report['rows'] and
                                       not any(report[key] for key in
                                               ('missing', 'invalid', 'crossed', 'out_of_order')))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path')
    parser.add_argument('--source', required=True)
    parser.add_argument('--zone', required=True)
    parser.add_argument('--extreme-spread', required=True, type=Decimal)
    parser.add_argument('--gap-seconds', required=True, type=int)
    args = parser.parse_args()
    try:
        result = audit_ticks(args.path, source=args.source, zone_name=args.zone,
                             extreme_spread=args.extreme_spread, gap_seconds=args.gap_seconds)
    except (OSError, ValueError, KeyError, InvalidOperation) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, sort_keys=True))
    raise SystemExit(0 if result['structurally_valid'] else 1)
