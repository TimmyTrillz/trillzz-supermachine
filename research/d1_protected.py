"""Signal-generating D1 replay with durable settlement; frozen outputs stay intact."""
import argparse
from datetime import date
from decimal import Decimal as D
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from research.audusd_d1 import MANIFEST, PIP, atr, candidate, metrics, read_archive
from research.durable_loss import DurableLossStore

SPEC = Path(__file__).with_name('calendar_d1_preregistration.json')


def direction_for(name, history, month_ends, upcoming, end_dates):
    if name != 'month_end':
        return candidate(name, history)
    if upcoming not in end_dates:
        return 0, D(0)
    prior = month_ends.get((history[-1].session.year, history[-1].session.month - 1))
    if history[-1].session.month == 1:
        prior = month_ends.get((history[-1].session.year - 1, 12))
    if prior is None:
        return 0, D(0)
    close = history[-1].close_mid
    return int(close < prior) - int(close > prior), atr(history)


def replay(bars, name, cost, adverse, cap=D(1000)):
    if cap not in (1000, 1500, 2000) or (name != 'month_end' and cap != 1000):
        raise ValueError('unknown research notional scenario')
    ends = {bar.session for bar, following in zip(bars, bars[1:])
            if bar.session.month != following.session.month}
    history, trades, blocked = [], [], []
    month_ends = {}
    with TemporaryDirectory() as tmp:
        store = DurableLossStore.initialize(Path(tmp) / 'research.sqlite', 'D1')
        for signal, bar in zip(bars, bars[1:]):
            history.append(signal.mid)
            if signal.session in ends:
                month_ends[(signal.session.year, signal.session.month)] = signal.mid.close_mid
            if len(history) < 22 or bar.session.year < 2018:
                continue
            side, distance = direction_for(name, history, month_ends, bar.session, ends)
            if not side:
                continue
            price = bar.ask_open if side > 0 else bar.bid_open
            opposite = bar.bid_open if side > 0 else bar.ask_open
            trigger = price - side * distance
            extreme = bar.bid_low if side > 0 else bar.ask_high
            with store.mutation() as account:
                reason = None
                if account.halted:
                    reason = 'halted'
                elif (bar.bid_open >= bar.ask_open or bar.bid_close >= bar.ask_close
                      or side * (opposite - trigger) <= 0 or distance <= 0):
                    reason = 'quote_or_stop_at_open'
                else:
                    unit_reserve = (distance / PIP + cost + 20) / 10
                    daily_losses = account.daily_losses if account.day == bar.session else D(0)
                    budget = min(D('12.50'), account.equity * D('.0025'),
                                 50 - daily_losses, account.equity - 4850)
                    minimum_notional = 1000 * bar.ask_open
                    units = min(int(cap // minimum_notional), int(budget // unit_reserve))
                    if units <= 0:
                        reason = 'risk_budget'
                if reason:
                    blocked.append(dict(session=bar.session, signal=signal.session, reason=reason,
                                        equity_usd=account.equity))
                    continue
                if cap == 1000:
                    account.admit(bar.session, unit_reserve * units, minimum_notional * units)
                else:
                    account._admit(bar.session, unit_reserve * units, minimum_notional * units, cap)
                stop = side * (extreme - trigger) <= 0
                exit_price = (extreme if adverse else trigger) if stop else (
                    bar.bid_close if side > 0 else bar.ask_close)
                pnl = (side * (exit_price - price) / PIP - cost) / 10 * units
                flags = account.settle(pnl, bar.session)
                trades.append(dict(signal=signal.session, session=bar.session, units_aud=1000 * units,
                                   pnl_usd=pnl, equity_usd=account.equity, breach=flags))
    return dict(trades=trades, blocked=blocked, metrics=metrics(trades),
                primary=metrics([row for row in trades if row['session'] < date(2020, 1, 1)]),
                later=metrics([row for row in trades if row['session'] >= date(2020, 1, 1)]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive')
    args = parser.parse_args()
    bars, audit = read_archive(args.archive, json.loads(MANIFEST.read_bytes()))
    comparison = {}
    for cap in (1000, 1500, 2000):
        for cost in (2, 5):
            for adverse in (False, True):
                comparison[f'{cap}/{cost}/{adverse}'] = replay(bars, 'month_end', D(cost), adverse, D(cap))
    print(json.dumps(dict(archive=audit['archive_sha256'], preregistration=sha256(SPEC.read_bytes()).hexdigest(),
                          protected_frozen_diagnostic=replay(bars, 'shock_fade', D(2), True),
                          month_end=comparison), default=str, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
