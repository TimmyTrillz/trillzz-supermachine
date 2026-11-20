"""Frozen H4 single-leg development replay with provisional venue terms."""
import argparse
from bisect import bisect_left
from collections import Counter
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal as D
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from research.audusd_d1 import metrics
from research.durable_loss import DurableLossStore
from research.h1_local_hours import (
    HOUR, PIP, SYMBOLS, exit_trade, pinned, read_bars, reserve_usd, usd_pnl,
)

SPEC = Path(__file__).with_name('h4_relative_strength_preregistration.json')
FOREIGN_LONG = {'AUDUSD': 1, 'USDJPY': -1, 'USDCHF': -1}
SPLITS = ((2017, 2018), (2019, 2020))
CONTROLS = ('rule', 'opposite', *SYMBOLS)


def winner_at(bars, blocks, opening):
    count = bisect_left(blocks, opening)
    if count < 20:
        return None
    first, last = blocks[count - 20], blocks[count - 1] + 3 * HOUR
    scores = {}
    for symbol in SYMBOLS:
        initial = bars[symbol][first]
        terminal = bars[symbol][last]
        start_mid = (initial.bid_open + initial.ask_open) / 2
        end_mid = (terminal.bid_close + terminal.ask_close) / 2
        scores[symbol] = (end_mid / start_mid if symbol == 'AUDUSD' else start_mid / end_mid) - 1
    winner = max(SYMBOLS, key=scores.__getitem__)
    return (winner, first, last + HOUR, scores[winner]) if scores[winner] > 0 else None


def schedule(bars, first_year, last_year):
    aligned = set.intersection(*(set(bars[symbol]) for symbol in SYMBOLS))
    blocks = sorted(ts for ts in aligned if ts.hour % 4 == 0 and
                    all(ts + i * HOUR in aligned for i in range(4)))
    day = date(first_year, 1, 1)
    end = date(last_year + 1, 1, 1)
    counts = Counter()
    signals = []
    while day < end:
        opening = datetime.combine(day, time(0), UTC)
        if day.weekday() < 5:
            counts['weekday_clocks'] += 1
            if not all(opening + i * HOUR in aligned for i in range(12)):
                counts['incomplete_common_window'] += 1
            elif bisect_left(blocks, opening) < 20:
                counts['warmup'] += 1
            else:
                signal = winner_at(bars, blocks, opening)
                if signal is None:
                    counts['flat_no_positive_currency'] += 1
                else:
                    signals.append((opening, *signal))
        day += timedelta(days=1)
    counts['positive_signals'] = len(signals)
    return signals, dict(counts)


def summarize(trades, opening_equity=D(5000)):
    summary = metrics(trades)
    peak = max((opening_equity, *(trade['equity_usd'] for trade in trades)))
    summary.update(
        opening_equity_usd=opening_equity,
        win_rate=(D(sum(t['pnl_usd'] > 0 for t in trades)) / len(trades)) if trades else None,
        peak_closed_equity_usd=peak,
        final_equity_usd=trades[-1]['equity_usd'] if trades else opening_equity,
        first_breach=next((t['exit'] for t in trades if t['breach']), None),
        target_before_floor=next(('target' if t['equity_usd'] >= 5400 else 'floor'
                                  for t in trades if t['equity_usd'] >= 5400
                                  or t['equity_usd'] < 4850), 'neither'))
    return summary


def replay(bars, signals, years, control, *, stressed, adverse):
    slip = 2 if stressed else 1
    commission = D('.20') if stressed else D('.10')
    trades, rejected = [], []
    with TemporaryDirectory() as tmp:
        store = DurableLossStore.initialize(Path(tmp) / 'relative.sqlite', 'H4')
        for opening, winner, lookback_start, lookback_end, score in signals:
            symbol = winner if control in ('rule', 'opposite') else control
            side = FOREIGN_LONG[symbol] * (-1 if control == 'opposite' else 1)
            quote = bars[symbol][opening]
            pip = PIP[symbol]
            entry = (quote.ask_open if side == 1 else quote.bid_open) + side * slip * pip
            trigger = entry - side * 40 * pip
            opening_side = quote.bid_open if side == 1 else quote.ask_open
            notional = max(entry, quote.ask_open) * 1000 if symbol == 'AUDUSD' else D(1000)
            # The pinned provisional risk day resets at 17:00, outside this window.
            day = opening.date() - timedelta(days=1)
            with store.mutation() as account:
                reason = None
                if account.halted:
                    reason = 'halted'
                elif quote.bid_open >= quote.ask_open:
                    reason = 'invalid_entry_spread'
                elif side * (opening_side - trigger) <= 0:
                    reason = 'stop_at_open'
                elif account.equity < 100:
                    reason = 'margin'
                else:
                    reserve = reserve_usd(symbol, entry, side, quote.bid_open, slip, commission)
                    try:
                        account.admit(day, reserve, notional)
                    except ValueError as exc:
                        if str(exc) != 'entry exceeds account risk budget':
                            raise
                        reason = 'risk_budget'
                if reason:
                    rejected.append(dict(entry=opening, symbol=symbol, reason=reason,
                                         equity_usd=account.equity))
                    continue
                future = [bars[symbol][opening + i * HOUR] for i in range(12)]
                price_out, exit_time, bid, ask, execution = exit_trade(
                    symbol, future, side, trigger, slip, adverse)
                pnl = usd_pnl(symbol, side * (price_out - entry) * 1000, bid, ask) - commission
                flags = account.settle(pnl, day)
                trades.append(dict(entry=opening, exit=exit_time, symbol=symbol, side=side,
                                   winner=winner, lookback_start=lookback_start,
                                   lookback_end=lookback_end, winner_return=score,
                                   entry_spread_pips=(quote.ask_open - quote.bid_open) / pip,
                                   notional_usd=notional, commission_usd=commission,
                                   reserve_usd=reserve, pnl_usd=pnl, equity_usd=account.equity,
                                   execution=execution, breach=flags))
    annual = {}
    opening_equity = D(5000)
    for year in years:
        annual[str(year)] = summarize([t for t in trades if t['entry'].year == year], opening_equity)
        opening_equity = annual[str(year)]['final_equity_usd']
    return dict(metrics=summarize(trades),
                annual=annual,
                accepted_by_symbol=dict(Counter(t['symbol'] for t in trades)),
                rejected_counts=dict(Counter(r['reason'] for r in rejected)),
                trades=trades, rejected=rejected)


def gate(splits):
    reasons = []
    for label, split in splits.items():
        ordinary = split['cases']['ordinary/adverse/rule']
        stress = split['cases']['stress/adverse/rule']
        for name, case in (('ordinary', ordinary), ('stress', stress)):
            if (case['metrics']['expectancy_usd'] or D(0)) <= 0:
                reasons.append(f'{label}: {name} adverse expectancy nonpositive or unavailable')
            if case['metrics']['first_breach']:
                reasons.append(f'{label}: {name} adverse protection breach')
            if not all(year['trades'] for year in case['annual'].values()):
                reasons.append(f'{label}: {name} adverse has a year without trades')
        expectancy = ordinary['metrics']['expectancy_usd']
        for control in CONTROLS[1:]:
            other = split['cases'][f'ordinary/adverse/{control}']['metrics']['expectancy_usd']
            if other is not None and (expectancy is None or expectancy <= other):
                reasons.append(f'{label}: ordinary adverse does not beat {control}')
    return {'decision': 'reject' if reasons else 'pass_development_only', 'reasons': reasons}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('archive', 'calendar', 'terms'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    frozen = SPEC.read_bytes()
    spec = json.loads(frozen)
    raw = pinned(args.archive, spec['archive_sha256'])
    calendar = json.loads(pinned(args.calendar, spec['calendar_sha256']))
    pinned(args.terms, spec['terms_sha256'])  # Exact inputs fixed in preregistration.
    bars, member_hashes = read_bars(raw, calendar['expected_hours'])
    splits = {}
    for first, last in SPLITS:
        signals, counts = schedule(bars, first, last)
        cases = {}
        for stressed in (False, True):
            for adverse in (False, True):
                for control in CONTROLS:
                    label = '/'.join(('stress' if stressed else 'ordinary',
                                      'adverse' if adverse else 'threshold', control))
                    cases[label] = replay(bars, signals, range(first, last + 1), control,
                                          stressed=stressed, adverse=adverse)
        splits[f'{first}-{last}'] = dict(schedule=counts, cases=cases)
    print(json.dumps(dict(classification=spec['classification'], prereg_sha256=sha256(frozen).hexdigest(),
                          archive_sha256=spec['archive_sha256'], calendar_sha256=spec['calendar_sha256'],
                          terms_sha256=spec['terms_sha256'], member_sha256=member_hashes,
                          result=gate(splits), splits=splits), default=str, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
