"""Verify original bill-auction releases and test the frozen USD/JPY demand rule."""
import argparse
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from hashlib import file_digest
from itertools import groupby
import json
from pathlib import Path
import re
from statistics import median
import sys

from backtest_offline import json_value
from execution_offline import D
from supermachine_cost_window import attribute
from supermachine_equity_handoff import FX, STOP_FRACTION, inventory_from_marks
from supermachine_intraday import calendar, replay_plans
from supermachine_oil_impulse import matched_summary, observed_cuts
from supermachine_portfolio import Archives


DEV = ('202303', '202304')
SECOND = ('202306', '202307')
TERMS = {f'{weeks}-Week': weeks for weeks in (4, 8, 13, 17, 26, 52)}
VARIANTS = ('auction-demand', 'opposite', 'always-buy')
MONTH_NAMES = ('January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
               'September', 'October', 'November', 'December')
RELEASE_DATE = re.compile(r'^(' + '|'.join(MONTH_NAMES) + r')\s+(\d{1,2}),\s+(\d{4})\b', re.M)
RELEASE_RATIO = re.compile(r'Bid-to-Cover Ratio\s*:[^=\r\n]*=\s*(\d+\.\d+)', re.I)


@dataclass(frozen=True)
class Release:
    date: date
    cusip: str
    weeks: int
    demand: D
    filename: str


def verified_release(row, text):
    date_match = RELEASE_DATE.search(text)
    ratio = RELEASE_RATIO.search(text)
    ids = set(re.findall(r'CUSIP Number\s+([A-Z0-9]{9})\b', text))
    if (date_match is None or ratio is None or ids != {row['cusip']}
        or 'For Immediate Release' not in text or 'TREASURY AUCTION RESULTS' not in text):
        raise ValueError(f"cannot authenticate the result PDF for {row['cusip']}")
    month, day, year = date_match.groups()
    published = date(int(year), MONTH_NAMES.index(month) + 1, int(day))
    if published.isoformat() != row['auction_date']:
        raise ValueError(f"printed release date disagrees with catalogue: {row['cusip']}")
    return Release(published, row['cusip'], TERMS[row['security_term']], D(ratio[1]),
                   row['pdf_filenm_comp_results'])


def load_releases(directory, wheel):
    if wheel is not None:
        sys.path.insert(0, str(wheel.resolve()))
    from pypdf import PdfReader

    metadata = json.loads((directory / 'catalogue.json').read_bytes())
    if metadata['links']['next']:
        raise ValueError("incomplete catalogue")
    fingerprints = {}
    records = []
    for row in metadata['data']:
        if (row['security_type'] != 'Bill' or row['security_term'] not in TERMS
            or row['cash_management_bill_cmb'] != 'No'):
            continue
        name = row['pdf_filenm_comp_results']
        if not re.fullmatch(r'R_\d{8}_\d+\.pdf', name):
            raise ValueError("malformed original release filename")
        with (directory / name).open('rb') as source:
            fingerprints[name] = file_digest(source, 'sha256').hexdigest()
            source.seek(0)
            text = '\n'.join(page.extract_text() for page in PdfReader(source).pages)
        records.append(verified_release(row, text))
    return records, fingerprints


def decisions(records):
    history = defaultdict(list)
    picked = {}
    for published, items in groupby(sorted(records, key=lambda record: record.date), key=lambda x: x.date):
        batch = list(items)
        candidates = []
        for auction in batch:
            prior = history[auction.weeks][-8:]
            if len(prior) != 8:
                continue
            deviation = auction.demand - median(row.demand for row in prior)
            if abs(deviation) >= D('.15'):
                candidates.append((auction, deviation))
        for auction in batch:
            history[auction.weeks].append(auction)
        if candidates:
            auction, deviation = min(candidates, key=lambda p: (-abs(p[1]), p[0].weeks, p[0].cusip))
            next_day = published + timedelta(days=1)
            while next_day.weekday() > 4:
                next_day += timedelta(days=1)
            picked[next_day] = dict(side='sell' if deviation > 0 else 'buy',
                                    source_date=published.isoformat(), cusip=auction.cusip,
                                    tenor_weeks=auction.weeks, deviation=deviation,
                                    result_pdf=auction.filename)
    return picked


def prior_marks(archives, months, records):
    weekdays = calendar(months)
    possible = decisions(records)
    selected = {}
    for month in months:
        days = [day for day in weekdays if day in possible and day.strftime('%Y%m') == month]
        if not days:
            continue
        cuts = {datetime.combine(day, time(10, 20), UTC) for day in days}
        data = observed_cuts(archives.read(FX, month), cuts)
        for stamp, (source, bid, ask) in data.items():
            selected[stamp.date()] = dict(**possible[stamp.date()], bid=bid, ask=ask, cut=stamp,
                                          end=datetime.combine(stamp.date(), time(15), UTC),
                                          source_quote_stamp=source.decode())
    raw_count = sum(day in possible for day in weekdays)
    return weekdays, raw_count, selected


def experiment(archives, config, months, releases, screen=None):
    days, raw_count, eligible = prior_marks(archives, months, releases)
    if screen:
        marks = {day.isoformat(): observation['source_quote_stamp'] for day, observation in eligible.items()}
        if (marks != {day: item['source_quote_stamp'] for day, item in screen['windows'].items()}
            or any(digest != screen['archive_sha256'].get(name) for name, digest in archives.hashes.items())):
            raise ValueError("replay inputs differ from frozen inventory")
    plans = []
    for signal in eligible.values():
        predicted = signal['side']
        for name, side in zip(VARIANTS, (predicted, 'sell' if predicted == 'buy' else 'buy', 'buy')):
            plans.append((name, signal['cut'], signal['end'], FX, side, signal['bid'], signal['ask']))
    replay = replay_plans(archives, config, months, {name: (name,) for name in VARIANTS},
                          days, plans, screen=True, stop_fractions=dict.fromkeys(VARIANTS, STOP_FRACTION),
                          priority=VARIANTS, pairs=(FX,))
    attribute(replay, config)
    matched = matched_summary(replay, VARIANTS)
    matched['pass_screen'] &= replay['runs'][VARIANTS[0]]['stress']['net_without_top_three'] > 0
    replay.update(raw_signal_dates=raw_count, eligible_decisions=len(eligible), matched=matched,
                  cash=dict(net=D(0), fills=0, floating_drawdown=D(0)))
    return replay


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    parser.add_argument('releases', type=Path)
    parser.add_argument('--pypdf-wheel', type=Path)
    gates = parser.add_mutually_exclusive_group()
    gates.add_argument('--inventory-file', type=Path)
    gates.add_argument('--first-block', type=Path)
    args = parser.parse_args()
    evidence = None
    months = DEV
    if args.inventory_file:
        evidence = json.loads(args.inventory_file.read_bytes())
        if not evidence['pass_inventory']:
            parser.error("the optimistic development inventory did not qualify")
    if args.first_block:
        first = json.loads(args.first_block.read_bytes())
        if not first['matched']['pass_screen']:
            parser.error("the first block did not qualify for independent testing")
        months = SECOND
    original, hashes = load_releases(args.releases, args.pypdf_wheel)
    if evidence and evidence['original_pdf_sha256'] != hashes:
        raise ValueError("the original auction releases changed since the inventory")
    cfg = json.loads((args.work / 'five-year/base.json').read_bytes())
    archives = Archives(args.work)
    if args.inventory_file or args.first_block:
        report = experiment(archives, cfg, months, original, evidence)
    else:
        days, raw_count, eligible = prior_marks(archives, months, original)
        report = inventory_from_marks(archives, cfg, months, days, eligible, persistent_exit=True)
        report['raw_signal_dates'] = raw_count
    report.update(original_pdf_count=len(original), original_pdf_sha256=hashes,
                  source='dated original Treasury releases and HistData bid/ask; modeled FX costs')
    print(json.dumps(report, default=json_value, indent=2))
