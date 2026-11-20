"""Reproducible USD paper backtests on approved development archives only."""
import argparse
from collections import Counter
import csv
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal as D
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from research.audusd_d1 import metrics
from research.durable_loss import DurableLossStore
from research.h1_local_hours import HOUR, PIP, exit_trade, pinned, read_bars, reserve_usd, usd_pnl

SPEC = Path(__file__).with_name('issue8_preregistration.json')
MODES = ('rule', 'reverse', 'long', 'short')


@dataclass(frozen=True)
class Signal:
    observed_at: datetime
    entry: datetime
    symbol: str
    side: int
    hours: int
    strength: D


def etf_relative(raw, numerator, denominator, symbol, orientation):
    last = None
    entries = []
    for row in csv.DictReader(StringIO(raw.decode())):
        day = date.fromisoformat(row['Date'])
        if not 2017 <= day.year <= 2020:
            continue
        top, bottom = D(row[numerator]), D(row[denominator])
        if not (top.is_finite() and bottom.is_finite() and min(top, bottom) > 0):
            raise ValueError('bad development ETF price')
        value = top / bottom
        if last:
            prior_day, prior = last
            if day <= prior_day:
                raise ValueError('ETF rows out of order')
            opening = datetime.combine(day + timedelta(days=1), time(0), UTC)
            move = value / prior - 1
            if move and opening.weekday() < 5 and opening.year <= 2020:
                # 21 UTC is after the assumed US close in standard and daylight time.
                observed = datetime.combine(day, time(21), UTC)
                entries.append(Signal(observed, opening, symbol,
                                      orientation * (1 if move > 0 else -1), 12, move))
        last = day, value
    return entries


def weekend_inventory(bars):
    entries = []
    for opening, monday in sorted(bars.items()):
        if opening.weekday() or opening.hour or opening.minute:
            continue
        friday = bars.get(opening - timedelta(days=2, hours=4))
        if not friday or monday.bid_open >= monday.ask_open or friday.bid_close >= friday.ask_close:
            continue
        move = ((monday.bid_open + monday.ask_open) - (friday.bid_close + friday.ask_close)) / 2
        if abs(move) >= 10 * PIP['AUDUSD']:
            entries.append(Signal(opening, opening + HOUR, 'AUDUSD', -1 if move > 0 else 1, 6, move))
    return entries


def risk_day(stamp):
    return stamp.date() - timedelta(days=stamp.hour < 17)


def replay(bars, entries, years, mode, *, stress, adverse):
    slip, fee = (2, D('.20')) if stress else (1, D('.10'))
    ledger, rejected = [], []
    unresolved = None
    prior_exit = None
    scheduled = 0
    with TemporaryDirectory() as directory:
        store = DurableLossStore.initialize(Path(directory) / 'risk.sqlite', 'profitability-lab')
        for signal in entries:
            opening, symbol = signal.entry, signal.symbol
            if opening.year not in years:
                continue
            scheduled += 1
            if signal.observed_at >= opening or signal.hours <= 0:
                raise ValueError('noncausal signal or invalid horizon')
            side = {'rule': signal.side, 'reverse': -signal.side, 'long': 1, 'short': -1}[mode]
            market = bars[symbol]
            quote = market.get(opening)
            day = risk_day(opening)
            with store.mutation() as account:
                reason = None
                if unresolved:
                    reason = 'unresolved'
                elif account.halted:
                    reason = 'halted'
                elif prior_exit is not None and opening <= prior_exit:
                    reason = 'overlap'
                elif day != risk_day(opening + signal.hours * HOUR):
                    reason = 'reset_window'
                elif quote is None or quote.bid_open >= quote.ask_open:
                    reason = 'missing_or_invalid_open'
                elif account.equity < 100:
                    reason = 'provisional_margin'
                if reason:
                    rejected.append(dict(entry=opening, symbol=symbol, reason=reason))
                    continue
                pip = PIP[symbol]
                entry = (quote.ask_open if side == 1 else quote.bid_open) + side * slip * pip
                trigger = entry - side * 40 * pip
                opposite = quote.bid_open if side == 1 else quote.ask_open
                if side * (opposite - trigger) <= 0:
                    rejected.append(dict(entry=opening, symbol=symbol, reason='stop_at_open'))
                    continue
                reserve = reserve_usd(symbol, entry, side, quote.bid_open, slip, fee)
                notional = max(entry, quote.ask_open) * 1000 if symbol == 'AUDUSD' else D(1000)
                try:
                    account.admit(day, reserve, notional)
                except ValueError as exc:
                    if str(exc) != 'entry exceeds account risk budget':
                        raise
                    rejected.append(dict(entry=opening, symbol=symbol, reason='risk_budget'))
                    continue
                for i in range(signal.hours):
                    hour = opening + i * HOUR
                    bar = market.get(hour)
                    if bar is None or not (bar.bid_open < bar.ask_open and bar.bid_close < bar.ask_close):
                        unresolved = dict(entry=opening, hour=hour, side=side, symbol=symbol,
                                          reserve_usd=reserve, entry_proxy=entry)
                        break
                    out, exit_at, bid, ask, why = exit_trade(symbol, [bar], side, trigger, slip, adverse)
                    if why != 'stop_hour' and i < signal.hours - 1:
                        continue
                    gross = usd_pnl(symbol, side * (out - entry) * 1000, bid, ask)
                    net = gross - fee
                    breached = account.settle(net, day)
                    prior_exit = exit_at
                    ledger.append(dict(signal_at=signal.observed_at, entry=opening, exit=exit_at,
                                       symbol=symbol, direction=side, signal_strength=signal.strength,
                                       observed_entry_spread_pips=(quote.ask_open-quote.bid_open)/pip,
                                       modeled_entry=entry, modeled_exit=out,
                                       conversion_bid=bid if symbol != 'AUDUSD' else None,
                                       conversion_ask=ask if symbol != 'AUDUSD' else None,
                                       notional_usd=notional, size_base_units=1000, reserve_usd=reserve,
                                       commission_usd=fee, pnl_pips=side*(out-entry)/pip, pnl_usd=net,
                                       equity_usd=account.equity, reason=why, breach=breached))
                    break
    if scheduled != len(ledger) + len(rejected) + int(unresolved is not None):
        raise ValueError('signal accounting incomplete')
    return dict(metrics=summary(ledger), scheduled=scheduled, ledger=ledger, rejected=rejected,
                unresolved=unresolved, rejected_counts=dict(Counter(t['reason'] for t in rejected)),
                annual={str(y): summary([t for t in ledger if t['entry'].year == y]) for y in years})


def summary(ledger):
    report = metrics(ledger)
    report.update(win_rate=D(sum(t['pnl_usd'] > 0 for t in ledger))/len(ledger) if ledger else None,
                  first_breach=next((t['exit'] for t in ledger if t['breach']), None),
                  peak_closed_usd=max([D(5000), *(t['equity_usd'] for t in ledger)]),
                  target_before_floor=next(('target' if t['equity_usd'] >= 5400 else 'floor'
                                            for t in ledger if t['equity_usd'] >= 5400
                                            or t['equity_usd'] < 4850), 'neither'))
    return report


def experiment(bars, entries):
    results, reasons = {}, []
    for first in (2017, 2019):
        years = range(first, first + 2)
        split = f'{first}-{first+1}'
        cases = {}
        for stress in (False, True):
            for adverse in (False, True):
                for mode in MODES:
                    key = '/'.join(('stress' if stress else 'ordinary',
                                    'adverse' if adverse else 'threshold', mode))
                    cases[key] = replay(bars, entries, years, mode, stress=stress, adverse=adverse)
        results[split] = cases
        ordinary = cases['ordinary/adverse/rule']['metrics']['expectancy_usd']
        for scenario in ('ordinary', 'stress'):
            rule = cases[f'{scenario}/adverse/rule']
            if (rule['metrics']['expectancy_usd'] or 0) <= 0:
                reasons.append(f'{split}: {scenario} adverse nonpositive or unavailable expectancy')
            if rule['unresolved'] or rule['metrics']['first_breach']:
                reasons.append(f'{split}: {scenario} adverse unresolved or breached protection')
            if not all(v['trades'] for v in rule['annual'].values()):
                reasons.append(f'{split}: {scenario} adverse missing annual closes')
        for mode in MODES[1:]:
            control = cases[f'ordinary/adverse/{mode}']['metrics']['expectancy_usd']
            if control is not None and (ordinary is None or ordinary <= control):
                reasons.append(f'{split}: did not beat {mode}')
    return dict(verdict='reject' if reasons else 'pass_provisional_development_only',
                gate_reasons=reasons, splits=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('ev_zip', 'calendar', 'etf_csv'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    frozen = SPEC.read_bytes()
    spec = json.loads(frozen)
    bars, hashes = read_bars(pinned(args.ev_zip, spec['ev_sha256']),
                             json.loads(pinned(args.calendar, spec['calendar_sha256']))['expected_hours'])
    etf = pinned(args.etf_csv, spec['etf_sha256'])
    entries = {
        'credit_funding': etf_relative(etf, 'HYG', 'LQD', 'USDCHF', 1),
        'inflation_compensation': etf_relative(etf, 'TIP', 'IEF', 'USDJPY', -1),
        'weekend_inventory': weekend_inventory(bars['AUDUSD']),
    }
    print(json.dumps(dict(prereg_sha256=sha256(frozen).hexdigest(),
                          source_sha256={key: spec[key] for key in ('ev_sha256','calendar_sha256','etf_sha256')},
                          ev_member_sha256=hashes, classification=spec['classification'],
                          results={name: experiment(bars, values) for name, values in entries.items()}),
                     default=str, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
