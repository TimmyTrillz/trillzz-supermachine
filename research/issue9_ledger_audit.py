"""Independent chronological verifier and isolated exposure sensitivities."""
import argparse
import csv
from collections import Counter, defaultdict
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal as D
import gzip
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from random import Random

from research.floating_protection import protect_mark
from research.h1_local_hours import pinned, read_bars
from research.loss_accounting import LossAccount

FROZEN_SHA = 'aef82a02e00f2527274a0a20d8c599893e85920bc2b0861b8d28b2c702cd79fe'
PIPS = {'AUDUSD': D('.0001'), 'USDCHF': D('.0001'), 'USDJPY': D('.01')}
HOUR = timedelta(hours=1)
MODES = ('rule', 'reverse', 'long', 'short')


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def usd(symbol, amount, bid, ask):
    if symbol == 'AUDUSD':
        return amount
    require(ask > bid > 0, 'invalid FX conversion quotes')
    return amount / (bid if amount < 0 else ask)


def schedules(raw, bars):
    """Construct signals independently of the frozen profitability engine."""
    configs = {
        'credit_funding': ('HYG', 'LQD', 'USDCHF', 1),
        'inflation_compensation': ('TIP', 'IEF', 'USDJPY', -1),
    }
    result = {name: [] for name in (*configs, 'weekend_inventory')}
    previous = {}
    for row in csv.DictReader(StringIO(raw.decode())):
        day = date.fromisoformat(row['Date'])
        if not 2017 <= day.year <= 2020:
            continue
        observed = datetime(day.year, day.month, day.day, 21, tzinfo=UTC)
        opening = observed + 3 * HOUR
        for name, (n, d, symbol, orient) in configs.items():
            value = D(row[n]) / D(row[d])
            prior = previous.get(name)
            previous[name] = value
            if prior is None or prior == value or opening.weekday() >= 5 or opening.year > 2020:
                continue
            strength = value / prior - 1
            result[name].append((observed, opening, symbol, orient * (1 if strength > 0 else -1), 12, strength))
    aud = bars['AUDUSD']
    for monday, quote in aud.items():
        if monday.weekday() or monday.hour or monday.minute:
            continue
        friday = aud.get(monday - 52 * HOUR)
        if friday is None or quote.ask_open <= quote.bid_open or friday.ask_close <= friday.bid_close:
            continue
        change = ((quote.bid_open + quote.ask_open) - (friday.bid_close + friday.ask_close)) / 2
        if abs(change) >= D('.001'):
            result['weekend_inventory'].append((monday, monday+HOUR, 'AUDUSD',
                                               -1 if change > 0 else 1, 6, change))
    return result


def weekly_uncertainty(closes, unresolved):
    clusters = defaultdict(list)
    for row in closes:
        stamp = row['entry'].isocalendar()
        clusters[(stamp.year, stamp.week)].append(row['pnl_usd'])
    if unresolved or len(clusters) < 30 or len(closes) < 50:
        return dict(status='NOT ESTIMABLE', week_clusters=len(clusters),
                    reason='unresolved exposure or fewer than 30 weeks or 50 settled trades')
    groups = [(float(sum(values)), len(values)) for values in clusters.values()]
    rng = Random(912)
    estimates = []
    for _ in range(2000):
        selected = rng.choices(groups, k=len(groups))
        estimates.append(sum(item[0] for item in selected) / sum(item[1] for item in selected))
    estimates.sort()
    return dict(status='descriptive only', week_clusters=len(groups),
                expectancy_usd_week_cluster_percentile_95=[estimates[50], estimates[1949]],
                conditional_on='settled selected trades, no independent validation or familywise correction')


def replay(entries, bars, years, mode, stress, adverse, exposure_cap=1000):
    account = LossAccount()
    ledger, rejected = [], []
    unresolved = first_breach = prior_exit = None
    worst = peak = D(5000)
    fee = D('.20') if stress else D('.10')
    for observed, at, symbol, direction, hours, strength in entries:
        if at.year not in years:
            continue
        require(observed < at, 'noncausal signal')
        side = {'rule': direction, 'reverse': -direction, 'long': 1, 'short': -1}[mode]
        market = bars[symbol]
        start = market.get(at)
        day = (at - 17 * HOUR).date()
        reason = None
        if unresolved:
            reason = 'unresolved'
        elif account.halted:
            reason = 'halted'
        elif prior_exit is not None and at <= prior_exit:
            reason = 'overlap'
        elif (at + (hours-17)*HOUR).date() != day:
            reason = 'reset_window'
        elif start is None or start.ask_open <= start.bid_open:
            reason = 'missing_or_invalid_open'
        elif account.equity < 100:
            reason = 'provisional_margin'
        if reason:
            rejected.append(dict(entry=at, symbol=symbol, reason=reason))
            continue
        pip = PIPS[symbol]
        slip = (2 if stress else 1) * pip
        entry = start.ask_open + slip if side > 0 else start.bid_open - slip
        stop = entry - side * 40 * pip
        incoming_close = start.bid_open if side > 0 else start.ask_open
        if side * (incoming_close - stop) <= 0:
            rejected.append(dict(entry=at, symbol=symbol, reason='stop_at_open'))
            continue
        unit_notional = max(start.ask_open, entry)*1000 if symbol == 'AUDUSD' else D(1000)
        reserve = (60*pip + slip)*1000
        if symbol != 'AUDUSD':
            conversion = min(start.bid_open, stop if side > 0 else entry) - 20*pip - slip
            require(conversion > 0, 'invalid stressed conversion')
            reserve /= conversion
        reserve += fee
        if exposure_cap == 1000:
            increments = 1
        else:
            losses = account.daily_losses if account.day == day else 0
            budget = min(D('12.50'), account.equity*D('.0025'), 50-losses, account.equity-4850)
            increments = min(int(D(exposure_cap)//unit_notional), max(0, int(budget//reserve)),
                             int(account.equity//100))
        if increments < 1:
            rejected.append(dict(entry=at, symbol=symbol, reason='risk_budget'))
            continue
        notional = unit_notional * increments
        reserve *= increments
        try:
            if exposure_cap == 1000:
                account.admit(day, reserve, notional)
            else:
                account._admit(day, reserve, notional, D(exposure_cap))
        except ValueError as exc:
            if str(exc) != 'entry exceeds account risk budget':
                raise
            rejected.append(dict(entry=at, symbol=symbol, reason='risk_budget'))
            continue
        qty = 1000 * increments
        charged = fee * increments
        last_valid = None
        position_low = account.equity
        for offset in range(hours):
            hour = at + offset*HOUR
            bar = market.get(hour)
            if bar is None or not (bar.ask_open > bar.bid_open > 0 and bar.ask_close > bar.bid_close > 0):
                unresolved = dict(entry=at, hour=hour, side=side, symbol=symbol,
                                  reserve_usd=reserve, entry_proxy=entry)
                unresolved_risk = dict(status='RISK_UNKNOWN_UNRESOLVED',
                                       last_valid_hour=last_valid, first_unverified_hour=hour,
                                       reason='missing_bar' if bar is None else 'invalid_spread',
                                       symbol=symbol, direction=side, reserved_usd=reserve,
                                       minimum_sampled_equity_usd=position_low if last_valid is not None else None,
                                       verified_lower_bound_on_loss_usd=(
                                           account.equity-position_low if last_valid is not None else None),
                                       terminal_liquidation='unknown')
                break
            last_valid = hour
            extreme = bar.bid_low if side > 0 else bar.ask_high
            mark_price = extreme - side*slip
            mark = usd(symbol, side*(mark_price-entry)*qty, bar.bid_low, bar.ask_high) - charged
            checked = protect_mark(account, day, mark)
            worst = min(worst, checked.marked_equity_usd)
            position_low = min(position_low, checked.marked_equity_usd)
            if checked.breaches and first_breach is None:
                first_breach = dict(hour=hour, flags=checked.breaches)
            stopped = side*(extreme-stop) <= 0
            if not stopped and offset != hours - 1:
                continue
            if stopped:
                opening_side = bar.bid_open if side > 0 else bar.ask_open
                price = extreme if adverse else (min(opening_side, stop) if side > 0 else max(opening_side, stop))
                bid, ask = bar.bid_low, bar.ask_high
            else:
                price = bar.bid_close if side > 0 else bar.ask_close
                bid, ask = bar.bid_close, bar.ask_close
            out = price-side*slip
            pnl = usd(symbol, side*(out-entry)*qty, bid, ask) - charged
            flags = account.settle(pnl, day)
            prior_exit = hour + HOUR
            peak = max(peak, account.equity)
            ledger.append(dict(signal_at=observed, entry=at, exit=prior_exit, symbol=symbol,
                               direction=side, signal_strength=strength,
                               observed_entry_spread_pips=(start.ask_open-start.bid_open)/pip,
                               modeled_entry=entry, modeled_exit=out, size_base_units=qty,
                               conversion_bid=bid if symbol != 'AUDUSD' else None,
                               conversion_ask=ask if symbol != 'AUDUSD' else None,
                               notional_usd=notional, reserve_usd=reserve, commission_usd=charged,
                               pnl_pips=side*(out-entry)/pip, pnl_usd=pnl, equity_usd=account.equity,
                               reason='stop_hour' if stopped else 'window_close', breach=flags))
            break
    return dict(ledger=ledger, rejected=rejected, unresolved=unresolved,
                unresolved_risk=unresolved_risk if unresolved else None,
                worst_sampled_equity_usd=worst, peak_closed_usd=peak, floating_breach=first_breach,
                halt_latched=account.halted)


def compare(expected, actual):
    # Normalize Decimals and datetimes exactly as the frozen producer did.
    for key in ('ledger', 'rejected', 'unresolved'):
        require(expected[key] == json.loads(json.dumps(actual[key], default=str)),
                f'{key} differs from frozen path')
    require(expected['scheduled'] == len(actual['ledger']) + len(actual['rejected'])
            + bool(actual['unresolved']), 'scheduled count differs')


def compact(result):
    closed = result['ledger']
    net = sum((row['pnl_usd'] for row in closed), D(0))
    return dict(closes=len(closed), net_usd=net, expectancy_usd=net / len(closed) if closed else None,
                multi_increment=sum(t['size_base_units'] > 1000 for t in closed),
                max_units=max((t['size_base_units'] for t in closed), default=0),
                rejected_counts=Counter(r['reason'] for r in result['rejected']),
                target_before_floor=next(('target' if r['equity_usd'] >= 5400 else 'floor'
                                          for r in closed if r['equity_usd'] >= 5400
                                          or r['equity_usd'] < 4850), 'neither'),
                **{k: result[k] for k in ('unresolved_risk','worst_sampled_equity_usd',
                                         'peak_closed_usd','floating_breach','halt_latched')})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('ev_zip', 'calendar', 'frozen_ledger', 'etf_csv'):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    raw = pinned(args.frozen_ledger, FROZEN_SHA)
    original = json.loads(gzip.decompress(raw))
    source = original['source_sha256']
    bars, _ = read_bars(pinned(args.ev_zip, source['ev_sha256']),
                       json.loads(pinned(args.calendar, source['calendar_sha256']))['expected_hours'])
    signals = schedules(pinned(args.etf_csv, source['etf_sha256']), bars)
    results, matrix = {}, {}
    for hypothesis, strategy in original['results'].items():
        for split, cases in strategy['splits'].items():
            years = tuple(map(int, split.split('-')))
            for path, case in cases.items():
                cost, stops, mode = path.split('/')
                key = f'{hypothesis}/{split}/{path}'
                args_ = (signals[hypothesis], bars, years, mode, cost == 'stress', stops == 'adverse')
                current = replay(*args_)
                try:
                    compare(case, current)
                except ValueError as exc:
                    raise ValueError(f'{key}: {exc}') from exc
                results[key] = compact(current)
                results[key]['uncertainty'] = weekly_uncertainty(current['ledger'], current['unresolved'])
                if mode == 'rule':
                    matrix[key] = {'APPROVED_1000': results[key], **{
                        f'COUNTERFACTUAL_NOT_APPROVED_{cap}': compact(replay(*args_, exposure_cap=cap))
                        for cap in (1500, 2000)}}
    print(json.dumps(dict(frozen_ledger_sha256=sha256(raw).hexdigest(), source_sha256=source,
                          paths=len(results), closes=sum(row['closes'] for row in results.values()),
                          results=results, exposure_matrix=matrix), indent=2, sort_keys=True, default=str))


if __name__ == '__main__':
    main()
