"""Audit one original sparse MetaTrader AUDUSD export in source row order."""
import argparse
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import Decimal, DecimalException
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from zipfile import BadZipFile, ZipFile
from zoneinfo import ZoneInfo

from execution_offline import Quote, require_executable_quote


MEMBER = 'AUDUSD_TICKS_OCT2026.csv'
HEADER = b'<DATE>\t<TIME>\t<BID>\t<ASK>\t<LAST>\t<VOLUME>\t<FLAGS>'
WALL_TIME = re.compile(rb'\d{4}\.\d{2}\.\d{2} \d{2}:\d{2}:\d{2}\.\d{3}')
EXPECTED_FLAGS = {(True, False): b'2', (False, True): b'4', (True, True): b'6'}


@dataclass(frozen=True)
class SourceEvent:
    sequence: int
    wall_time: datetime
    flags: int
    bid: Decimal | None
    ask: Decimal | None
    bid_updated: datetime | None
    ask_updated: datetime | None

    @property
    def spread(self):
        if self.bid is None or self.ask is None:
            return None
        return self.ask - self.bid

    @property
    def wall_ages(self):
        """Diagnostic ages on the unverified source clock."""
        return tuple(self.wall_time - stamp if stamp is not None else None
                     for stamp in (self.bid_updated, self.ask_updated))

    def to_quote(self, *, clock, max_side_age):
        """Convert a fresh positive-spread state using independently sourced clock evidence."""
        if (not isinstance(clock, SourceClock)
                or not isinstance(max_side_age, timedelta)
                or not timedelta(0) <= max_side_age <= timedelta(seconds=2)):
            raise ValueError('verified source clock and side-age limit required')
        if self.spread is None or self.spread <= 0:
            raise ValueError('complete positive-spread state required')
        event_time = clock.to_utc(self.wall_time)
        if self.bid_updated is None or self.ask_updated is None:
            raise ValueError('missing quote side update time')
        bid_time, ask_time = map(clock.to_utc, (self.bid_updated, self.ask_updated))
        if any(not timedelta(0) <= event_time - stamp <= max_side_age for stamp in (bid_time, ask_time)):
            raise ValueError('stale or future quote side')
        quote = Quote(event_time, self.bid, self.ask, bid_time, ask_time)
        require_executable_quote(quote)
        return quote


@dataclass(frozen=True)
class SourceClock:
    zone: ZoneInfo
    evidence_sha256: str

    def __post_init__(self):
        if not isinstance(self.zone, ZoneInfo) or not valid_digest(self.evidence_sha256):
            raise ValueError('documented IANA clock and evidence digest required')

    def to_utc(self, wall):
        if wall.tzinfo is not None:
            raise ValueError('expected source wall time without offset')
        candidates = set()
        for fold in (0, 1):
            instant = wall.replace(tzinfo=self.zone, fold=fold).astimezone(UTC)
            if instant.astimezone(self.zone).replace(tzinfo=None) == wall:
                candidates.add(instant)
        if len(candidates) != 1:
            raise ValueError('ambiguous or nonexistent source clock time')
        return candidates.pop()


def valid_digest(value):
    return isinstance(value, str) and re.fullmatch(r'[0-9a-f]{64}', value) is not None


def read_events(stream, member_digest):
    header = stream.readline()
    member_digest.update(header)
    if header.rstrip(b'\r\n') != HEADER:
        raise ValueError('unexpected MetaTrader header')
    bid = ask = bid_updated = ask_updated = previous = None
    for sequence, line in enumerate(stream, 1):
        member_digest.update(line)
        try:
            date, time, bid_field, ask_field, last, volume, flag = line.rstrip(b'\r\n').split(b'\t')
            stamp = date + b' ' + time
            if not WALL_TIME.fullmatch(stamp):
                raise ValueError('unexpected source timestamp format')
            wall = datetime.fromisoformat(stamp.replace(b'.', b'-', 2).decode('ascii'))
            if previous is not None and wall < previous:
                raise ValueError('source wall clock went backwards')
            if last or volume or EXPECTED_FLAGS.get((bool(bid_field), bool(ask_field))) != flag:
                raise ValueError('unsupported field or quote update flag mismatch')
            if bid_field:
                bid = parse_price(bid_field)
                bid_updated = wall
            if ask_field:
                ask = parse_price(ask_field)
                ask_updated = wall
        except (ValueError, DecimalException) as exc:
            raise ValueError(f'source event {sequence}: {exc}') from exc
        previous = wall
        yield SourceEvent(sequence, wall, int(flag), bid, ask, bid_updated, ask_updated)


def parse_price(field):
    if not re.fullmatch(rb'[0-9]+\.[0-9]+', field):
        raise ValueError('invalid source price encoding')
    price = Decimal(field.decode('ascii'))
    if price <= 0:
        raise ValueError('nonpositive source price')
    return price


@dataclass(frozen=True)
class OriginalAudusd:
    archive: bytes
    archive_sha256: str

    def __post_init__(self):
        if (not isinstance(self.archive, bytes) or not valid_digest(self.archive_sha256)
                or sha256(self.archive).hexdigest() != self.archive_sha256):
            raise ValueError('archive SHA-256 mismatch')

    @classmethod
    def open(cls, path, expected_sha256):
        return cls(Path(path).read_bytes(), expected_sha256)

    def events(self, *, member_digest=None):
        digest = member_digest if member_digest is not None else sha256()
        with ZipFile(BytesIO(self.archive)) as archive:
            if archive.namelist() != [MEMBER]:
                raise ValueError('unexpected archive members')
            with archive.open(MEMBER) as stream:
                yield from read_events(stream, digest)

    def audit(self, wide_threshold):
        if not isinstance(wide_threshold, Decimal) or not wide_threshold.is_finite() or wide_threshold <= 0:
            raise ValueError('positive wide-spread threshold required')
        member_digest = sha256()
        counts = Counter()
        daily = {}
        previous = None
        for event in self.events(member_digest=member_digest):
            if previous is None:
                first = event.wall_time
            equal = previous == event.wall_time
            previous = event.wall_time
            day = daily.setdefault(event.wall_time.date().isoformat(), {
                'events': 0, 'incomplete': 0, 'equal_previous': 0, 'zero': 0,
                'crossed': 0, 'wide': 0, 'min_spread': None, 'max_spread': None})
            day['events'] += 1
            day['equal_previous'] += equal
            counts[str(event.flags)] += 1
            spread = event.spread
            if spread is None:
                day['incomplete'] += 1
                continue
            day['zero'] += spread == 0
            day['crossed'] += spread < 0
            day['wide'] += spread >= wide_threshold
            if day['min_spread'] is None or spread < day['min_spread']:
                day['min_spread'] = spread
            if day['max_spread'] is None or spread > day['max_spread']:
                day['max_spread'] = spread
        if previous is None:
            raise ValueError('archive contains no source events')
        totals = {key: sum(day[key] for day in daily.values())
                  for key in ('events', 'equal_previous', 'incomplete', 'zero', 'crossed', 'wide')}
        return dict(archive_sha256=self.archive_sha256, member_sha256=member_digest.hexdigest(),
                    member=MEMBER, clock='unverified source wall time', flag_counts=dict(counts),
                    first=first.isoformat(), last=previous.isoformat(), totals=totals,
                    wide_threshold=str(wide_threshold), daily=daily)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive')
    parser.add_argument('--sha256', required=True)
    parser.add_argument('--wide-threshold', required=True, type=Decimal)
    args = parser.parse_args()
    try:
        audit = OriginalAudusd.open(args.archive, args.sha256).audit(args.wide_threshold)
    except (OSError, ValueError, BadZipFile) as exc:
        parser.error(str(exc))
    print(json.dumps(audit, default=str, indent=2, sort_keys=True))
