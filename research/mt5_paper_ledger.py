"""Independent arithmetic/lifecycle oracle for tester-only AUDUSD V2 ledgers."""
import argparse
import csv
from decimal import Decimal as D
import json
from pathlib import Path


def verify(rows, hold_hours):
    equity, daily = D(5000), D(0)
    day = None
    previous = 0
    position = None
    halted = False
    unresolved = False
    closes = 0
    pip = D('.0001')
    reserve = D('6.20')

    def require(condition, index, detail):
        if not condition:
            raise ValueError(f'row {index}: {detail}')

    def near(a, b):
        return abs(a-b) <= D('.000001')

    for index, row in enumerate(rows, 2):
        action, stamp, side = row['event'], int(row['tester_time']), int(row['direction'])
        price, pnl, reported_equity, reported_loss, bid, ask = (
            D(row[k]) for k in ('price','pnl_usd','equity_usd','gross_daily_loss','bid','ask'))
        require(stamp > 0 and all(v.is_finite() for v in
                (price,pnl,reported_equity,reported_loss,bid,ask)), index, 'invalid timestamp or amount')
        require(not unresolved, index, 'row after unresolved termination')
        if action == 'clock_halt':
            halted = True
            continue
        require(stamp >= previous, index, 'backward clock')
        previous = stamp
        risk_day = (stamp - 17 * 3600) // 86400
        if day != risk_day and action != 'unresolved':
            day, daily = risk_day, D(0)
        if action in ('open','rejected','float_halt','close','close_halt'):
            require(side in (1,-1) and ask > bid > 0, index, 'invalid quote or direction')
        if action == 'open':
            require(not halted and position is None, index, 'inadmissible additional exposure')
            require(near(price, ask+pip if side == 1 else bid-pip) and pnl == 0,
                    index, 'entry fill mismatch')
            trade_cap = min(D('12.50'), equity * D('.0025'))
            close_quote = bid if side == 1 else ask
            require(max(price, ask)*1000 <= 1000
                    and reserve <= min(trade_cap, 50-daily, equity-4850)
                    and side * (close_quote - (price - side*40*pip)) > 0
                    and (stamp + hold_hours*3600 - 17*3600)//86400 == day,
                    index, 'entry risk breach')
            position = stamp, side, price, trade_cap
        elif action in ('float_halt','close','close_halt'):
            require(position is not None and position[1] == side, index, 'unmatched settlement')
            entry_at, _, entry, trade_cap = position
            close_quote = bid if side == 1 else ask
            mark = close_quote - side*pip
            model = side*(mark-entry)*1000-D('.10')
            loss = max(D(0), -model)
            require(near(price, mark) and near(pnl, model), index, 'mark prices or P/L mismatch')
            float_breach = equity + model < 4850 or daily + loss > 50
            if action == 'float_halt':
                require(float_breach, index, 'unjustified floating halt')
                halted = True
            else:
                trigger = entry - side * 40 * pip
                require(side*(close_quote-trigger) <= D('.000000001')
                        or stamp-entry_at >= hold_hours*3600, index, 'early close')
                equity += model
                daily += loss
                halted |= float_breach or loss > reserve or loss > trade_cap
                require((action == 'close_halt') == halted, index, 'incorrect halt flag')
                position = None
                closes += 1
        elif action == 'unresolved':
            require(position is not None and position[1] == side and near(price, position[2])
                    and pnl == 0, index, 'invalid unresolved state')
            unresolved = True
        else:
            require(action == 'rejected' and pnl == 0 and position is None,
                    index, 'unexpected event')
        require(near(reported_equity, equity) and near(reported_loss, daily),
                index, 'balance or gross loss mismatch')
    require(position is None or unresolved, 'EOF', 'truncated open position')
    return dict(closes=closes, halted=halted, unresolved=unresolved, closed_equity_usd=str(equity))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ledger', type=Path)
    parser.add_argument('--hold-hours', required=True, type=int, choices=range(1, 13))
    args = parser.parse_args()
    with args.ledger.open(encoding='ascii', newline='') as stream:
        print(json.dumps(verify(csv.DictReader(stream, delimiter=';'), args.hold_hours)))


if __name__ == '__main__':
    main()
