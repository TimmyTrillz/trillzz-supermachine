"""Map exact clock execution availability on already-used HistData months."""

from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, time, timedelta, timezone
import hashlib
import json
from pathlib import Path
import re
from zipfile import ZipFile
from zoneinfo import ZoneInfo


HERE = Path(__file__).resolve().parent
CODEX = Path.home() / 'Documents/Codex'
WORK = CODEX / '2026-11-26'
KIT = CODEX / '2026-11-25/new-chat/outputs/trillzz-autonomy-kit'
FEED_TZ = timezone(timedelta(hours=-5))
GRID = {
    'Tokyo 09:00': ('Asia/Tokyo', 9, 0),
    'London 08:00': ('Europe/London', 8, 0),
    'London 12:00': ('Europe/London', 12, 0),
    'London 13:00': ('Europe/London', 13, 0),
    'London 14:00': ('Europe/London', 14, 0),
    'London 16:00': ('Europe/London', 16, 0),
    'New York 08:00': ('America/New_York', 8, 0),
    'New York 08:30': ('America/New_York', 8, 30),
    'New York 09:30': ('America/New_York', 9, 30),
    'New York 12:00': ('America/New_York', 12, 0),
    'New York 16:00': ('America/New_York', 16, 0),
}
SCOPE = {('AUDUSD', 2023): (1, 12), ('AUDUSD', 2024): (1, 12)}
SCOPE.update({(pair, 2026): (1, 10) for pair in
              ('AUDJPY', 'GBPJPY', 'GBPUSD', 'NZDUSD', 'USDCAD', 'USDCHF', 'USDJPY')})
SCOPE.update({(pair, 2026): (5, 10) for pair in ('AUDUSD', 'EURUSD')})
WINDOWS = (('Tokyo 09:00', 'London 08:00'), ('London 08:00', 'London 12:00'),
           ('London 12:00', 'London 16:00'), ('London 13:00', 'London 14:00'),
           ('New York 08:00', 'New York 12:00'), ('New York 08:30', 'New York 09:30'),
           ('New York 09:30', 'New York 12:00'), ('New York 12:00', 'New York 16:00'))


def clock(day, label):
    zone, hour, minute = GRID[label]
    return datetime.combine(day, time(hour, minute), ZoneInfo(zone)).astimezone(FEED_TZ)


def dates(year, first, last):
    day = date(year, first, 1)
    while day.year == year and day.month <= last:
        if day.weekday() < 5:
            yield day
        day += timedelta(days=1)


def inspect_archive(job):
    path, slots = job
    by_minute = defaultdict(list)
    for moment, identifier in slots:
        for offset in (-5, 0):
            edge = moment + timedelta(seconds=offset)
            by_minute[edge.strftime('%Y%m%d %H%M').encode()].append((identifier, offset))
    if not by_minute:
        return {}, None
    times = sorted({key[-4:] for key in by_minute})
    pattern = re.compile(rb' (' + b'|'.join(times) + rb')([05]\d{4}),([0-9.]+),([0-9.]+),')
    with ZipFile(path) as archive:
        member, = (name for name in archive.namelist() if name.lower().endswith('.csv'))
        raw = archive.read(member)
    results = defaultdict(int)
    for match in pattern.finditer(raw):
        start = match.start()
        entries = by_minute.get(raw[start - 8:start + 5])
        if not entries:
            continue
        elapsed = int(match[2])
        bid, ask = float(match[3]), float(match[4])
        if not 0 < bid <= ask:
            continue
        for key, offset in entries:
            if offset and elapsed >= 55000:
                results[key] |= 1
            elif not offset and 250 <= elapsed <= 5000:
                results[key] |= 2 + (4 if elapsed >= 1000 else 0)
    with path.open('rb') as file:
        digest = hashlib.file_digest(file, 'sha256').hexdigest()
    return dict(results), {'name': path.name, 'sha256': digest, 'member': member}


def audit():
    flags = json.loads((KIT / 'config/autopilot.json').read_text(encoding='utf-8-sig'))
    if any(flags[key] for key in ('enabled', 'live_trading', 'broker_access', 'demo_orders', 'paid_data')):
        raise ValueError('Offline flags must remain disabled')
    jobs, calendar, bounds = {}, {}, {}
    for (pair, year), (first, last) in SCOPE.items():
        root = WORK / ('go-x20/work/quotes' if year == 2026 else 'go-x20-2/work/m21-ticks')
        paths = {}
        for month in range(first, last + 1):
            path = root / f'{pair}_{year}{month:02}.zip'
            paths[(year, month)] = path
            jobs[path] = []
        for day in dates(year, first, last):
            calendar[pair, day] = dict.fromkeys(GRID, 0)
            for label in GRID:
                moment = clock(day, label)
                for part in (moment, moment - timedelta(seconds=5)):
                    path = paths.get((part.year, part.month))
                    if path is not None:
                        slot = (moment, (pair, day, label))
                        if part == moment or path != paths.get((moment.year, moment.month)):
                            jobs[path].append(slot)
    sources = []
    with ThreadPoolExecutor(max_workers=3) as pool:
        for results, source in pool.map(inspect_archive, jobs.items()):
            print(source['name'], flush=True)
            sources.append(source)
            for (pair, day, label), status in results.items():
                calendar[pair, day][label] |= status

    periods = {}
    for (pair, year), (first, last) in SCOPE.items():
        split = 6 if first == 1 and last <= 10 else (7 if first == 1 else 8)
        for lower, upper in ((first, split - 1), (split, last), (first, last)):
            days = [day for day in dates(year, lower, upper)]
            records = [calendar[pair, day] for day in days]
            bounds[pair, lower, upper] = len(days)
            periods[f'{pair} {year} {lower:02}–{upper:02}'] = {
                'weekdays': len(days),
                'clocks': {label: {
                    'prior_5s': sum(bool(row[label] & 1) for row in records),
                    'both_delays_by_5s': sum((row[label] & 6) == 6 for row in records),
                    'prior_and_both_delays': sum(row[label] == 7 for row in records),
                } for label in GRID},
                'paired_endpoints': {f'{start} to {end}': sum(row[start] == 7 and (row[end] & 6) == 6
                                                            for row in records)
                                     for start, end in WINDOWS},
            }
    return {'description': 'Coverage only. No price returns or P&L computed.',
            'quote_coverage': 'Bit 1 prior quote within 5s; bit 2 base fill; bit 4 stress fill; both fill deadlines +5s.',
            'limitation': 'Counts check endpoints. They do not certify the intervening path or stop fills.',
            'holdout_opened': False, 'live_trading': False, 'sources': sources, 'periods': periods,
            'days': {f'{pair} {day}': masks for (pair, day), masks in calendar.items()}}


if __name__ == '__main__':
    result = audit()
    with (HERE / 'fx-development-clock-coverage.json').open('x', encoding='utf-8') as file:
        json.dump(result, file, indent=2)
