"""Run the frozen silver/gold signal's return-blind source and quote preflight."""

from bisect import bisect_left
from collections import Counter
import csv
from datetime import datetime, time, timezone
from decimal import Decimal
from fractions import Fraction
import json
from pathlib import Path
import re
from zipfile import ZipFile

from fx_development_clock_coverage import HERE, WORK, clock, dates
from gbpusd_dollar_confirmation_preflight import MAP, PROFILE, digest, save_receipt
from gbpusd_sofr_dispersion_replay import profile


STEM = 'audusd-silver-gold-v1'
METALS = Path.home() / ('Downloads/TRILLZZ_TRUE_OPUS_CLEAN_START_20261120/'
                        'TRILLZZ_TRUE_OPUS_100/external_data/mt5_demo/hist')
QUOTES = WORK / 'go-x20-2/work/m21-ticks'
ENTRY, EXIT = 'New York 09:30', 'New York 12:00'
RAW_QUOTE = re.compile(rb'(\d{9}),([0-9.]+),([0-9.]+),[^\r\n]*')


def closes(path):
    result = {}
    with path.open(newline='', encoding='utf-8-sig') as file:
        for row in csv.DictReader(file):
            day, at = row['server_time'].split()
            if at not in ('07:45', '12:45'):
                continue
            key = (day.replace('.', '-'), at)
            if key in result:
                raise ValueError(f'Duplicate bar in {path.name}: {key}')
            price = Decimal(row['close'])
            result[key] = price if price.is_finite() and price > 0 and int(row['tick_volume']) > 0 else None
    return result


def opportunities(year, silver, gold):
    rows = {}
    for day in dates(year, 1, 12):
        label = str(day)
        row = rows[day] = {'date': label}
        before, after = (label, '07:45'), (label, '12:45')
        values = [metal.get(when) for when in (before, after) for metal in (silver, gold)]
        if any(value is None for value in values):
            row['status'] = 'missing_or_invalid_metal_bar'
            continue
        available = datetime.combine(day, time(13, 5), timezone.utc)
        decision = clock(day, ENTRY).astimezone(timezone.utc)
        if available >= decision:
            row['status'] = 'source_timing_failed'
            continue
        silver_early, gold_early, silver_late, gold_late = values
        numerator = silver_late * gold_early * 10000
        denominator = silver_early * gold_late
        side = 1 if numerator >= 10015 * denominator else -1 if numerator <= 9985 * denominator else 0
        row.update(status='signal' if side else 'within_band', side=side,
                   available_by_utc=available.isoformat(),
                   minutes_before_decision=int((decision - available).total_seconds() / 60))
    return rows


def millis(hhmmssmmm):
    return (((hhmmssmmm // 10_000_000) * 60 + hhmmssmmm // 100_000 % 100) * 60
            + hhmmssmmm // 1000 % 100) * 1000 + hhmmssmmm % 1000


def verify_path(raw, day):
    start, end = (clock(day, label) for label in (ENTRY, EXIT))
    prefix = day.strftime('%Y%m%d ').encode()
    left = raw.find(b'\n' + prefix + start.strftime('%H').encode())
    if left < 0:
        return 'raw_window_missing'
    right = raw.find(b'\n' + prefix + end.strftime('%H').encode(), left + 1)
    if right < 0:
        return 'raw_window_missing'
    entry, exit = (millis(int(moment.strftime('%H%M%S') + '000')) for moment in (start, end))
    cutoff = exit + 5000
    times = []
    for match in RAW_QUOTE.finditer(raw, left + 10):
        offset = match.start()
        if raw[offset - 9:offset] != prefix:
            break
        stamp = millis(int(match[1]))
        if stamp > cutoff:
            break
        if stamp >= entry - 5000 and 0 < float(match[2]) <= float(match[3]):
            if times and stamp < times[-1]:
                raise ValueError(f'Unsorted quotes on {day}')
            times.append(stamp)

    prior = bisect_left(times, entry) - 1
    if prior < 0:
        return 'raw_prior_missing'
    endpoints = [bisect_left(times, anchor + delay) for anchor in (entry, exit) for delay in (250, 1000)]
    if any(index == len(times) or times[index] > anchor + 5000
           for index, anchor in zip(endpoints, (entry, entry, exit, exit))):
        return 'raw_endpoint_missing'
    segment = times[endpoints[0]:endpoints[-1] + 1]
    return 'path_gap' if any(b - a > 120000 for a, b in zip(segment, segment[1:])) else 'executable'


def main():
    profile()
    coverage = json.loads(MAP.read_text())
    expected = {item['name']: item['sha256'] for item in coverage['sources']}
    sources, blocks, days = {}, {}, []
    for year in (2023, 2024):
        bars = [METALS / f'{symbol}_M15_{year}.csv' for symbol in ('XAGUSD', 'XAUUSD')]
        sources.update({path.name: digest(path) for path in bars})
        rows = opportunities(year, *(closes(path) for path in bars))
        for month in range(1, 13):
            path = QUOTES / f'AUDUSD_{year}{month:02}.zip'
            sources[path.name] = digest(path)
            if sources[path.name] != expected[path.name]:
                raise ValueError(f'Archive differs from development map: {path.name}')
            candidates = []
            for day, row in rows.items():
                if day.month != month or row['status'] != 'signal':
                    continue
                masks = coverage['days'][f'AUDUSD {day}']
                if masks[ENTRY] != 7 or masks[EXIT] & 6 != 6:
                    row['status'] = 'map_endpoint_missing'
                else:
                    candidates.append(day)
            if candidates:
                with ZipFile(path) as archive:
                    member, = (name for name in archive.namelist() if name.lower().endswith('.csv'))
                    raw = archive.read(member)
                for day in candidates:
                    rows[day]['status'] = verify_path(raw, day)
            print(path.name, flush=True)
        executable = [row for row in rows.values() if row['status'] == 'executable']
        directions = Counter(row['side'] for row in executable)
        counts = Counter(row['status'] for row in rows.values())
        blocks[year] = {'weekdays': len(rows), 'signals': sum(bool(row.get('side')) for row in rows.values()),
                        'executable': len(executable), 'longs': directions[1], 'shorts': directions[-1],
                        'counts': dict(counts), 'pass': len(executable) >= 35}
        days.extend(rows.values())

    proportions = {year: Fraction(block['executable'], block['weekdays']) for year, block in blocks.items()}
    slower = min(proportions, key=proportions.get)
    projected = int(180 * proportions[slower])
    receipt = {'decision': 'FREQUENCY_PASS' if all(block['pass'] for block in blocks.values()) else 'BLOCKED',
               'blocks': blocks, 'slower_block': slower, 'projected_executable_dates': projected,
               'required_net_per_trade_usd': str(Decimal(400) / projected) if projected else None,
               'days': days, 'inputs_sha256': sources, 'spec_sha256': digest(HERE / f'{STEM}-spec.txt'),
               'risk_profile_sha256': digest(PROFILE), 'coverage_map_sha256': digest(MAP),
               'returns_calculated': False, 'holdout_opened': False, 'live_trading': False}
    save_receipt(HERE / f'{STEM}-preflight.json', receipt)
    print(json.dumps({key: value for key, value in receipt.items() if key not in ('days', 'inputs_sha256')}, indent=2))


if __name__ == '__main__':
    main()
