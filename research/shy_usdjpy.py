"""Frozen SHY-to-USDJPY development replay using observed mean-free direction."""
import argparse
from collections import Counter
import csv
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal as D
from hashlib import sha1, sha256
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from research.audusd_d1 import metrics
from research.durable_loss import DurableLossStore
from research.h1_local_hours import HOUR, exit_trade, pinned, read_bars, reserve_usd, usd_pnl

SPEC = Path(__file__).with_name('shy_usdjpy_preregistration.json')
CALENDAR_SHA = 'e787e7ab3b032ebb3b06a39f8b4b080c4d1088095e11fef2da529f2afe9de778'
PIP = D('.01')
MODES = ('rule', 'reverse', 'long', 'short')


def signals(raw, blob):
    if sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest() != blob:
        raise ValueError('market-data Git blob mismatch')
    prior = None
    result = []
    for row in csv.DictReader(StringIO(raw.decode())):
        day = date.fromisoformat(row['Date'])
        if not 2017 <= day.year <= 2020 or not row['SHY']:
            continue
        price = D(row['SHY'])
        if not price.is_finite() or price <= 0 or (prior and day <= prior[0]):
            raise ValueError('invalid adjusted close chronology')
        if prior:
            direction = int(price < prior[1]) - int(price > prior[1])
            opening = datetime.combine(day + timedelta(days=1), time(0), UTC)
            if direction and opening.weekday() < 5 and opening.year <= 2020:
                result.append((day, opening, direction))
        prior = day, price
    return result


def replay(bars, entries, years, mode, *, stress, adverse):
    fee, slip = (D('.20'), 2) if stress else (D('.10'), 1)
    ledger, rejected = [], []
    unresolved = None
    with TemporaryDirectory() as tmp:
        store = DurableLossStore.initialize(Path(tmp) / 'loss.sqlite', 'SHY-USDJPY')
        for signal, opening, direction in entries:
            if opening.year not in years:
                continue
            side = {'rule': direction, 'reverse': -direction, 'long': 1, 'short': -1}[mode]
            quote = bars.get(opening)
            with store.mutation() as account:
                reason = None
                if unresolved:
                    reason = 'unresolved_prior_position'
                elif account.halted:
                    reason = 'halted'
                elif quote is None:
                    reason = 'missing_open'
                elif quote.bid_open >= quote.ask_open:
                    reason = 'invalid_open_spread'
                if reason:
                    rejected.append(dict(entry=opening, reason=reason, equity_usd=account.equity))
                    continue
                entry = (quote.ask_open if side > 0 else quote.bid_open) + side * slip * PIP
                trigger = entry - side * 40 * PIP
                opposite = quote.bid_open if side > 0 else quote.ask_open
                if side * (opposite - trigger) <= 0:
                    rejected.append(dict(entry=opening, reason='stop_at_open', equity_usd=account.equity))
                    continue
                reserve = reserve_usd('USDJPY', entry, side, quote.bid_open, slip, fee)
                day = opening.date() - timedelta(days=1)
                try:
                    account.admit(day, reserve, D(1000))
                except ValueError as exc:
                    if str(exc) != 'entry exceeds account risk budget':
                        raise
                    rejected.append(dict(entry=opening, reason='risk_budget', equity_usd=account.equity))
                    continue
                for index in range(12):
                    hour = opening + index * HOUR
                    bar = bars.get(hour)
                    if bar is None or not (bar.bid_open < bar.ask_open and bar.bid_close < bar.ask_close):
                        unresolved = dict(entry=opening, first_invalid_hour=hour,
                                          reserve_usd=reserve, entry_price=entry, side=side)
                        break
                    out, exit_at, bid, ask, why = exit_trade(
                        'USDJPY', [bar], side, trigger, slip, adverse)
                    if why == 'stop_hour' or index == 11:
                        pnl = usd_pnl('USDJPY', side * (out - entry) * 1000, bid, ask) - fee
                        flags = account.settle(pnl, day)
                        ledger.append(dict(signal_date=signal, entry=opening, exit=exit_at, side=side,
                                           execution=why, entry_spread_pips=(quote.ask_open-quote.bid_open)/PIP,
                                           commission_usd=fee, notional_usd=1000, reserve_usd=reserve,
                                           pnl_usd=pnl, equity_usd=account.equity, breach=flags))
                        break
    m = metrics(ledger)
    m.update(win_rate=(D(sum(t['pnl_usd'] > 0 for t in ledger)) / len(ledger) if ledger else None),
             peak_equity_usd=max([D(5000), *(t['equity_usd'] for t in ledger)]),
             first_breach=next((t['exit'] for t in ledger if t['breach']), None),
             target_before_floor=next(('target' if t['equity_usd'] >= 5400 else 'floor'
                                       for t in ledger if t['equity_usd'] >= 5400
                                       or t['equity_usd'] < 4850), 'neither'))
    return dict(metrics=m, unresolved=unresolved, ledger=ledger, rejected=rejected,
                rejected_counts=dict(Counter(r['reason'] for r in rejected)),
                annual={str(year): metrics([r for r in ledger if r['entry'].year == year]) for year in years})


def evaluate(bars, entries):
    splits = {}
    failures = []
    for first, last in ((2017, 2018), (2019, 2020)):
        years = range(first, last + 1)
        label = f'{first}-{last}'
        cases = {}
        for stress in (False, True):
            for adverse in (False, True):
                for mode in MODES:
                    key = '/'.join(('stress' if stress else 'ordinary',
                                    'adverse' if adverse else 'threshold', mode))
                    cases[key] = replay(bars, entries, years, mode, stress=stress, adverse=adverse)
        splits[label] = cases
        control_reference = cases['ordinary/adverse/rule']['metrics']['expectancy_usd']
        for cost in ('ordinary', 'stress'):
            rule = cases[f'{cost}/adverse/rule']
            if (rule['metrics']['expectancy_usd'] or D(0)) <= 0:
                failures.append(f'{label}: {cost} adverse expectancy nonpositive or unavailable')
            if rule['metrics']['first_breach'] or rule['unresolved']:
                failures.append(f'{label}: {cost} adverse protection halt or unresolved position')
            if not all(m['trades'] for m in rule['annual'].values()):
                failures.append(f'{label}: {cost} adverse lacks accepted trades in a year')
        if any((other := cases[f'ordinary/adverse/{mode}']['metrics']['expectancy_usd']) is not None
               and (control_reference is None or control_reference <= other) for mode in MODES[1:]):
            failures.append(f'{label}: ordinary adverse did not beat all measured controls')
    return splits, failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('asset_csv', 'ev_h1', 'calendar'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    freeze = SPEC.read_bytes()
    spec = json.loads(freeze)
    asset = args.asset_csv.read_bytes()
    entries = signals(asset, spec['source_blob'])
    calendar = json.loads(pinned(args.calendar, CALENDAR_SHA))
    bars, hashes = read_bars(pinned(args.ev_h1, spec['archive_sha256']), calendar['expected_hours'])
    results, failures = evaluate(bars['USDJPY'], entries)
    print(json.dumps(dict(
        classification='provisional development only',
        decision='reject_frozen' if failures else 'pass_development_only',
        failures=failures, scheduled_by_year=dict(Counter(t[1].year for t in entries)),
        source_sha256=sha256(asset).hexdigest(), archive_sha256=spec['archive_sha256'],
        calendar_sha256=CALENDAR_SHA, prereg_sha256=sha256(freeze).hexdigest(),
        member_sha256=hashes, splits=results), default=str, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
