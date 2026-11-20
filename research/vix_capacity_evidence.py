"""Verify the rejected VIX frequency screen using only FX entry quotes."""
import argparse
from collections import Counter
import csv
from datetime import date, timedelta
from decimal import Decimal as D
import gzip
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
from zipfile import ZipFile

VIX_SHA = '570e05630c9a5e7350d0c3dbe3acc58e793cb5248181ab0e949c121cc082fb83'
EV_SHA = '89b51e8aaaeefa4155a718834fc254fb1ff48db4518d6c2b8b278fd07e84820e'


def checked(path, expected):
    data = Path(path).read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError('input checksum mismatch')
    return data


def screen(vix, quotes):
    observations = []
    for row in csv.DictReader(StringIO(vix.decode('utf-8-sig'))):
        day = date.fromisoformat(row['DATE'])
        if 2017 <= day.year <= 2020 and row['CLOSE']:
            observations.append((day, D(row['CLOSE'])))
    if (len(observations) != 1007 or any(not value.is_finite() or value <= 0 for _, value in observations)
            or any(a[0] >= b[0] for a, b in zip(observations, observations[1:]))):
        raise ValueError('unexpected development observations')
    by_year = {y: Counter() for y in range(2017, 2021)}
    entries = {}
    epoch = date(1970, 1, 1)
    for (_, previous), (day, close) in zip(observations, observations[1:]):
        if abs(close / previous - 1) < D('.10'):
            continue
        stats = by_year[day.year]
        stats['shocks'] += 1
        next_day = day + timedelta(days=1)
        if next_day.weekday() >= 5:
            stats['weekend_excluded'] += 1
            continue
        entries[(next_day - epoch).days * 86400] = stats
    with ZipFile(BytesIO(quotes)) as archive:
        for year in by_year:
            rows = json.loads(gzip.decompress(archive.read(f'AUDUSD/H1/{year}.json.gz')), parse_float=D)
            for row in rows:
                stats = entries.get(row['ts'])
                if stats is None:
                    continue
                stats['opening_quotes'] += 1
                if 0 < row['o'] < row['ao'] <= 1:
                    stats['eligible'] += 1
    return dict(
        classification='rejected opportunity screen, no strategy performance',
        source=dict(vix_mirror_sha256=VIX_SHA, ev_zip_sha256=EV_SHA, observed_closes=len(observations),
                    official_cboe_bytes='unverified', actual_publication_times='unverified'),
        minimum_eligible_each_year=40,
        years={year: dict(stats, required_net_usd_per_close=str((D(400) / stats['eligible']).quantize(D('.01')))
                         if stats['eligible'] else None) for year, stats in by_year.items()},
        decision='reject_low_capacity' if any(stats['eligible'] < 40 for stats in by_year.values())
        else 'frequency_only_pass')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('vix_mirror')
    parser.add_argument('ev_archive')
    args = parser.parse_args()
    print(json.dumps(screen(checked(args.vix_mirror, VIX_SHA), checked(args.ev_archive, EV_SHA)),
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
