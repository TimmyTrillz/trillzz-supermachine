"""Independent event reconstruction over a complete ordered tester tick tape."""
import argparse
import csv
from decimal import Decimal as D
import json
from pathlib import Path

PIP = D('.0001')


def simulate(ticks, signals, *, hold=1, symbol='AUDUSD', existing_ledger=False):
    if symbol != 'AUDUSD' or existing_ledger or not 1 <= hold <= 12:
        raise ValueError('tester admission blocked')
    if any(stamp <= 0 or direction not in (-1, 1) for stamp, direction in signals) or any(
            a[0] >= b[0] for a, b in zip(signals, signals[1:])):
        raise ValueError('malformed signal tape')
    output = []
    equity, gross = D(5000), D(0)
    pos = None
    blocked = False
    position_day = None
    last = bid_time = ask_time = 0
    cursor = 0

    def emit(event, now, side, price, pnl, bid, ask):
        output.append(dict(event=event, tester_time=now, direction=side, price=str(price),
                           pnl_usd=str(pnl), equity_usd=str(equity), gross_daily_loss=str(gross),
                           bid=str(bid), ask=str(ask)))

    for row in ticks:
        stamp, bid, ask = int(row['time_ms']), D(row['bid']), D(row['ask'])
        now = stamp // 1000
        available = row['available'] == '1'
        if available and stamp < last:
            blocked = True
            emit('clock_halt', now, pos[1] if pos else 0, 0, 0, bid, ask)
            continue
        if available:
            last = stamp
        valid = available and stamp > 0 and bid.is_finite() and ask.is_finite() and ask > bid > 0
        if valid:
            bid_time = stamp if row['bid_update'] == '1' else bid_time
            ask_time = stamp if row['ask_update'] == '1' else ask_time
            valid = bool(bid_time and ask_time and stamp-min(bid_time, ask_time) <= 2000)
        else:
            bid_time = ask_time = 0
        if not valid:
            if pos:
                blocked = True
                emit('quote_halt', now, pos[1], 0, 0, bid, ask)
            continue
        key = (now - 61200) // 86400
        if key != position_day:
            position_day, gross = key, D(0)
        if pos is not None:
            opened, direction, entry, cap = pos
            mark_quote = bid if direction == 1 else ask
            price = mark_quote - direction * PIP
            pnl = (price-entry)*direction * 1000 - D('.10')
            loss = max(-pnl, D(0))
            if not blocked and (gross+loss > 50 or equity+pnl < 4850):
                blocked = True
                emit('float_halt', now, direction, price, pnl, bid, ask)
            stop = entry - direction * 40 * PIP
            if (mark_quote-stop)*direction <= 0 or now-opened >= 3600*hold:
                equity += pnl
                gross += loss
                blocked |= loss > min(D('6.20'), cap) or gross > 50 or equity < 4850
                emit('close_halt' if blocked else 'close', now, direction, price, pnl, bid, ask)
                pos = None
            continue
        if blocked:
            continue
        while cursor < len(signals) and now-signals[cursor][0] > 60:
            cursor += 1
        if cursor == len(signals) or now < signals[cursor][0]:
            continue
        _, direction = signals[cursor]
        cursor += 1
        price = ask+PIP if direction == 1 else bid-PIP
        cap = min(D('12.50'), equity * D('.0025'))
        mark_quote = bid if direction == 1 else ask
        if ((now + 3600*hold - 61200)//86400 != key or max(price, ask)*1000 > 1000
                or (mark_quote-price)*direction <= -40*PIP
                or D('6.20') > min(cap, 50-gross, equity-4850)):
            emit('rejected', now, direction, price, 0, bid, ask)
            continue
        emit('open', now, direction, price, 0, bid, ask)
        pos = now, direction, price, cap
    if pos:
        emit('unresolved', last//1000, pos[1], pos[2], 0, 0, 0)
    return output


def compare(expected, actual):
    if len(expected) != len(actual):
        raise ValueError('native event count differs from full tick prediction')
    for i, (left, right) in enumerate(zip(expected, actual), 1):
        for key, value in left.items():
            same = (value == right[key] if key == 'event'
                    else abs(D(value) - D(right[key])) <= D('.000001'))
            if not same:
                raise ValueError(f'event {i}: {key} differs from full tick prediction')


def load(path, csv_rows=True):
    with Path(path).open(newline='', encoding='ascii') as stream:
        if csv_rows:
            return list(csv.DictReader(stream, delimiter=';'))
        return [(int(t), int(side)) for t, side in csv.reader(stream, delimiter=';')]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ticks')
    parser.add_argument('signals')
    parser.add_argument('--native-ledger')
    parser.add_argument('--native-ticks', help='Compare tester callback capture to separately sourced input ticks')
    parser.add_argument('--hold-hours', type=int, default=1)
    args = parser.parse_args()
    reference = load(args.ticks)
    if args.native_ticks:
        captured = load(args.native_ticks)
        fields = ('time_ms','bid','ask','bid_update','ask_update','available')
        if ([tuple(D(t[k]) for k in fields) for t in reference] !=
                [tuple(D(t[k]) for k in fields) for t in captured]):
            raise ValueError('native tick tape differs in length, order or value')
    expected = simulate(reference, load(args.signals, False), hold=args.hold_hours)
    if args.native_ledger:
        compare(expected, load(args.native_ledger))
    print(json.dumps(expected, indent=2))


if __name__ == '__main__':
    main()
