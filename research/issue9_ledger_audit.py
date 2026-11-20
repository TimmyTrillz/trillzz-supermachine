"""Independent quote, stop, size and floating-risk audit of a frozen lab ledger."""
import argparse
from collections import Counter
from datetime import datetime, timedelta
from decimal import Decimal as D
import gzip
from hashlib import sha256
import json
from pathlib import Path

from research.floating_protection import protect_mark
from research.h1_local_hours import pinned, read_bars
from research.loss_accounting import LossAccount

FROZEN_SHA = 'aef82a02e00f2527274a0a20d8c599893e85920bc2b0861b8d28b2c702cd79fe'
PIPS = {'AUDUSD': D('.0001'), 'USDCHF': D('.0001'), 'USDJPY': D('.01')}
HOUR = timedelta(hours=1)


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def usd(symbol, amount, bid, ask):
    if symbol == 'AUDUSD':
        return amount
    require(ask > bid > 0, 'invalid FX conversion quotes')
    return amount / (bid if amount < 0 else ask)


def verify_path(case, bars, stress, adverse):
    equity = D(5000)
    closed_net = D(0)
    first_float_breach = None
    peak_closed = equity
    worst_mark = equity
    mark_drawdown = D(0)
    count = 0
    prior_exit = None
    for row in case['ledger']:
        symbol = row['symbol']
        side = row['direction']
        entry_at, exit_at = (datetime.fromisoformat(row[key]) for key in ('entry', 'exit'))
        signal = datetime.fromisoformat(row['signal_at'])
        day = entry_at.date() - timedelta(days=entry_at.hour < 17)
        require(signal < entry_at < exit_at and (prior_exit is None or prior_exit < entry_at),
                'noncausal or overlapping ledger rows')
        prior_exit = exit_at
        start = bars[symbol][entry_at]
        require(start.ask_open > start.bid_open > 0, 'invalid opening spread')
        pip = PIPS[symbol]
        slip = (2 if stress else 1) * pip
        fee = D('.20') if stress else D('.10')
        entry = start.ask_open + slip if side == 1 else start.bid_open - slip
        stop = entry - side * 40 * pip
        expected_notional = max(start.ask_open, entry) * 1000 if symbol == 'AUDUSD' else D(1000)
        quote_reserve = (60 * pip + slip) * 1000
        if symbol != 'AUDUSD':
            worst_conversion_bid = min(start.bid_open, stop if side == 1 else entry) - 20 * pip - slip
            require(worst_conversion_bid > 0, 'invalid stressed conversion')
            quote_reserve /= worst_conversion_bid
        reserve = quote_reserve + fee
        require(row['size_base_units'] == 1000 and D(row['notional_usd']) == expected_notional
                and D(row['commission_usd']) == fee and D(row['reserve_usd']) == reserve
                and D(row['modeled_entry']) == entry, 'entry sizing and costs do not reconcile')
        original_admission = LossAccount(equity)
        original_admission.admit(day, reserve, expected_notional)
        hours = (exit_at - entry_at) // HOUR
        max_hours = 6 if symbol == 'AUDUSD' else 12
        require(0 < hours <= max_hours and hours * HOUR == exit_at - entry_at,
                'invalid H1 holding time')
        require(exit_at.date() - timedelta(days=exit_at.hour < 17) == day,
                'exit crosses risk-day boundary')
        for i in range(hours):
            mark_at = entry_at + i * HOUR
            bar = bars[symbol][mark_at]
            require(bar.ask_open > bar.bid_open > 0 and bar.ask_close > bar.bid_close > 0,
                    'invalid held spread')
            extreme = bar.bid_low if side == 1 else bar.ask_high
            tested_stop = (extreme <= stop if side == 1 else extreme >= stop)
            require(not tested_stop or i == hours - 1, 'stop was passed in an earlier hour')
            mark = usd(symbol, side * (extreme - side * slip - entry) * 1000,
                       bar.bid_low, bar.ask_high) - fee
            check = protect_mark(original_admission, day, mark)
            worst_mark = min(worst_mark, check.marked_equity_usd)
            mark_drawdown = max(mark_drawdown, peak_closed - check.marked_equity_usd)
            if check.breaches and first_float_breach is None:
                first_float_breach = dict(hour=mark_at, flags=check.breaches,
                                          marked_equity_usd=check.marked_equity_usd)
        require(tested_stop == (row['reason'] == 'stop_hour'), 'stop classification mismatch')
        if tested_stop:
            opening = bar.bid_open if side == 1 else bar.ask_open
            price = extreme if adverse else (min(opening, stop) if side == 1 else max(opening, stop))
            bid, ask = bar.bid_low, bar.ask_high
        else:
            require(hours == max_hours, 'premature scheduled close')
            price = bar.bid_close if side == 1 else bar.ask_close
            bid, ask = bar.bid_close, bar.ask_close
        out = price - side * slip
        pnl = usd(symbol, side * (out - entry) * 1000, bid, ask) - fee
        flags = original_admission.settle(pnl, day)
        equity += pnl
        closed_net += pnl
        require(D(row['modeled_exit']) == out and D(row['pnl_usd']) == pnl
                and D(row['equity_usd']) == equity and tuple(row['breach']) == flags,
                'settlement or loss flags do not reconcile')
        peak_closed = max(peak_closed, equity)
        count += 1
    require(D(case['metrics']['net_usd']) == closed_net, 'net P/L mismatch')
    require(case['scheduled'] == count + len(case['rejected']) + bool(case['unresolved']),
            'signal accounting mismatch')
    return dict(closes_checked=count, closed_net_usd=closed_net, worst_sampled_equity_usd=worst_mark,
                closed_peak_to_sampled_low_usd=mark_drawdown, first_float_breach=first_float_breach,
                unresolved_not_marked=bool(case['unresolved']))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('ev_zip', 'calendar', 'frozen_ledger'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    raw = pinned(args.frozen_ledger, FROZEN_SHA)
    original = json.loads(gzip.decompress(raw))
    source = original['source_sha256']
    bars, _ = read_bars(pinned(args.ev_zip, source['ev_sha256']),
                       json.loads(pinned(args.calendar, source['calendar_sha256']))['expected_hours'])
    results = {}
    for hypothesis, strategy in original['results'].items():
        for split, cases in strategy['splits'].items():
            for path, case in cases.items():
                results[f'{hypothesis}/{split}/{path}'] = verify_path(
                    case, bars, path.startswith('stress/'), '/adverse/' in path)
    print(json.dumps(dict(frozen_ledger_sha256=sha256(raw).hexdigest(), paths=len(results),
                          closes=sum(row['closes_checked'] for row in results.values()),
                          results=results), indent=2, sort_keys=True, default=str))


if __name__ == '__main__':
    main()
