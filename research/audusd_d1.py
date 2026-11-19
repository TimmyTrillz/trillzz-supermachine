"""Integrity, stop-feasibility and preregistered D1 scenario study."""
import argparse
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import UTC, date, datetime
from decimal import Decimal as D
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

from research.monthly_momentum import ClosedSession, monthly_decision

MANIFEST = Path(__file__).with_name('audusd_d1_preregistration.json')
PIP = D('.0001')


@dataclass(frozen=True)
class Bar:
    session: date
    mid: ClosedSession
    bid_open: D
    ask_open: D
    bid_low: D
    ask_high: D
    bid_close: D
    ask_close: D


def read_archive(path, spec):
    raw = Path(path).read_bytes()
    digest = sha256(raw).hexdigest()
    if digest != spec['archive_sha256']:
        raise ValueError('source checksum mismatch')
    bars = []
    audit = {}
    expected = {f'AUDUSD/D1/{year}.json.gz': year for year in spec['years']}
    with ZipFile(BytesIO(raw)) as archive:
        if sorted(archive.namelist()) != sorted([*expected, 'manifest.json']):
            raise ValueError('unexpected archive members')
        manifest = json.loads(archive.read('manifest.json'))
        declared = {row['key']: row['year'] for row in manifest['files']
                    if row['symbol'] == 'AUDUSD' and row['tf'] == 'D1'}
        if declared != expected or len(manifest['files']) != len(expected) or manifest['failed']:
            raise ValueError('unexpected manifest coverage')
        for name, year in expected.items():
            member = archive.read(name)
            rows = json.loads(gzip.decompress(member), parse_float=D)
            counts = Counter()
            for row in rows:
                if set(row) != set('ts o h l c ao ah al ac v'.split()) or type(row['ts']) is not int:
                    raise ValueError('unexpected row schema')
                session = datetime.fromtimestamp(row['ts'], UTC)
                if session.year != year or row['ts'] % 86400:
                    raise ValueError('unexpected source day key')
                day = session.date()
                if bars and day <= bars[-1].session:
                    raise ValueError('duplicate or backward source day')
                o, h, l, c, ao, ah, al, ac = map(lambda key: D(row[key]),
                                                ('o','h','l','c','ao','ah','al','ac'))
                if any(not v.is_finite() or v <= 0 for v in (o,h,l,c,ao,ah,al,ac)):
                    raise ValueError('invalid price')
                if not (l <= min(o,c) <= max(o,c) <= h and al <= min(ao,ac) <= max(ao,ac) <= ah):
                    raise ValueError('malformed OHLC')
                counts['rows'] += 1
                counts['weekend_labels'] += day.weekday() >= 5
                counts['crossed_open_or_close'] += o > ao or c > ac
                counts['zero_open_or_close'] += o == ao or c == ac
                counts['extrema_bid_above_ask'] += h > ah or l > al
                mid = ClosedSession(day, (h+ah)/2, (l+al)/2, (c+ac)/2)
                bars.append(Bar(day, mid, o, ao, l, ah, c, ac))
            audit[str(year)] = dict(member_sha256=sha256(member).hexdigest(), **counts)
    return bars, dict(archive_sha256=digest, members=audit, source=manifest['source'],
                      license=manifest['license'])


def frozen_screen(bars):
    calendar = tuple(bar.session for bar in bars)
    history = []
    results = []
    for bar, upcoming in zip(bars, bars[1:]):
        history.append(bar.mid)
        if bar.session.month == upcoming.session.month:
            continue
        decision = monthly_decision(history, calendar, bar.session)
        if decision is None or not decision.direction:
            continue
        pips = decision.stop_distance / PIP
        results.append(dict(signal=bar.session, entry_day=upcoming.session, stop_pips=pips,
                            direction=decision.direction, risk_only=pips <= 125,
                            cost_and_gap=pips + 22 <= 125))
    return dict(signals=len(results), risk_only=sum(r['risk_only'] for r in results),
                cost_and_gap=sum(r['cost_and_gap'] for r in results), rows=results)


def atr(closed):
    return sum((max(bar.high_mid - bar.low_mid, abs(bar.high_mid - prior.close_mid),
                    abs(bar.low_mid - prior.close_mid))
                for prior, bar in zip(closed[-21:-1], closed[-20:])), D(0)) / 20


def candidate(name, closed):
    last = closed[-1].close_mid
    if name == 'breakout':
        prior = [bar.close_mid for bar in closed[-21:-1]]
        return int(last > max(prior)) - int(last < min(prior)), atr(closed)
    if name != 'shock_fade':
        raise ValueError('unknown hypothesis')
    volatility = atr(closed[:-1])
    change = last - closed[-2].close_mid
    direction = -1 if change >= D('1.5') * volatility else (
        1 if change <= -D('1.5') * volatility else 0)
    return direction, D('.75') * volatility


def simulate(bars, name, cost, adverse):
    equity = D(5000)
    closed = []
    trades = []
    failures = Counter()
    for signal, entry in zip(bars, bars[1:]):
        closed.append(signal.mid)
        if len(closed) < 22 or entry.session.year < 2018:
            continue
        side, stop_distance = candidate(name, closed)
        if not side:
            continue
        price = entry.ask_open if side == 1 else entry.bid_open
        reserve = (stop_distance / PIP + cost + 20) / 10
        if (stop_distance <= 0 or price * 1000 > 1000
                or reserve > min(D('12.50'), equity * D('.0025'), D(50), equity - 4850)):
            failures['risk'] += 1
            continue
        if entry.bid_open >= entry.ask_open or entry.bid_close >= entry.ask_close:
            failures['quote'] += 1
            continue
        trigger = price - side * stop_distance
        opposite_open = entry.bid_open if side == 1 else entry.ask_open
        if side * (opposite_open - trigger) <= 0:
            failures['stop_at_open'] += 1
            continue
        extreme = entry.bid_low if side == 1 else entry.ask_high
        stopped = side * (extreme - trigger) <= 0
        exit_price = ((extreme if adverse else trigger) if stopped
                      else (entry.bid_close if side == 1 else entry.ask_close))
        pnl = (side * (exit_price - price) / PIP - cost) / 10
        equity += pnl
        trades.append(dict(signal=signal.session, session=entry.session, direction=side,
                           stop=stopped, reserved_usd=reserve, pnl_usd=pnl, equity_usd=equity))
        if pnl < -50 or equity < 4850:
            failures['protection_breach'] += 1
            break
    return trades, dict(failures)


def metrics(trades):
    values = [row['pnl_usd'] for row in trades]
    gross_loss = -sum(value for value in values if value < 0)
    peak = equity = drawdown = D(0)
    for pnl in values:
        equity += pnl
        peak = max(peak, equity)
        drawdown = max(drawdown, peak - equity)
    return dict(trades=len(values), net_usd=equity,
                expectancy_usd=equity / len(values) if values else None,
                profit_factor=sum(value for value in values if value > 0) / gross_loss if gross_loss else None,
                closed_drawdown_usd=drawdown)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive')
    args = parser.parse_args()
    spec = json.loads(MANIFEST.read_bytes())
    bars, audit = read_archive(args.archive, spec)
    runs = {}
    for name in spec['rules']:
        for cost in (D(2), D(5)):
            for adverse in (False, True):
                trades, rejects = simulate(bars, name, cost, adverse)
                runs[f'{name}/{cost}/{"adverse" if adverse else "threshold"}'] = dict(
                    metrics=metrics(trades), primary=metrics([r for r in trades if r['session'].year <= 2019]),
                    stability_2020=metrics([r for r in trades if r['session'].year == 2020]),
                    rejected=rejects, ledger=trades)
    print(json.dumps(dict(preregistration_sha256=sha256(MANIFEST.read_bytes()).hexdigest(), audit=audit, frozen=frozen_screen(bars), scenarios=runs),
                     default=str, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
