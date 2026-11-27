"""Run the frozen gold equity-open midpoint gate and its conditional stress stage."""

from collections import Counter
from datetime import date
from decimal import Decimal as D
from itertools import groupby
import json

import numpy as np

from phase1_target_gate import evaluate_midpoint_target, evaluate_target
from xauusd_payoff_audit import CACHE, CONTRACT_EXPORT, ENTRY, EXIT, FEE, HERE, Order, PROFILE, STOP, StellarLiteRisk
from xauusd_payoff_audit import RESULT as GOLD, clock, digest, profile, q, save_receipt, tape, utc
from xauusd_equity_input_preflight import OUTPUT as INPUT


SPEC = HERE / 'xauusd-equity-open-v1-spec.txt'
RESULT = HERE / 'xauusd-equity-open-v1-result.json'
CLOSURE = HERE / 'xauusd-equity-open-v1-closure.json'
GOLD_HASH = '9954197beb87565a217326715357837db715907f5f0a10a9941cc37b57415adb'
INPUT_HASH = 'b3e9ae06d5c808f392e22da97a9cbb756913be2b64fc6a55d9f1d9f3dc26e05d'
DELAY = 1000
CONTRACT = 100


def load_windows(gold, blocks):
    dates = sorted(date.fromisoformat(row['date']) for rows in blocks.values() for row in rows)
    expected = {row['file']: row['sha256'] for row in gold['quote_sources']}
    audited = {row['date']: row for rows in gold['rows'].values() for row in rows if row['status'] == 'executable'}
    windows = {}
    for (year, month), selected in groupby(dates, key=lambda d: (d.year, d.month)):
        intervals = {day: (clock(day, ENTRY)[1] - 5000, clock(day, EXIT)[1] + 5001) for day in selected}
        path = CACHE / f'{year}{month:02}.tkc'
        raw, source = tape(path, 'XAUUSD', intervals)
        if source['sha256'] != expected[path.name] or raw.keys() != intervals.keys():
            raise ValueError(f'Frozen quote archive or coverage changed: {path.name}')
        for day, (stamps, bid, ask) in raw.items():
            entry, server_entry = clock(day, ENTRY)
            end, server_end = clock(day, EXIT)
            times = stamps - (server_entry - entry)
            start, finish = map(int, np.searchsorted(stamps, (server_entry + DELAY, server_end + DELAY)))
            prior = int(np.searchsorted(stamps, server_entry)) - 1
            original = audited[str(day)]
            if prior < 0 or [utc(times[start]), utc(times[finish])] != [original['entry_utc'], original['exit_utc']]:
                raise ValueError(f'Frozen fill timestamps changed: {day}')
            windows[str(day)] = (entry, end, times, bid, ask, prior, start, finish)
        print(path.name, flush=True)
    return windows


def size_order(policy, price, slip, requested=None, *, stop=STOP, contract=CONTRACT,
               fee=FEE, minimum=D('0.01'), step=D('0.01')):
    reserve = (stop * D('1.12') + 2 * slip + 2 * price * fee) * contract
    return policy.pre_order(Order(price * contract, reserve, True, minimum, step, requested))


def slippage(spread, floor=D('0.05')):
    return max(floor, D('0.7') * spread)


def risk_marks(policy, balance, qty, price, stop, side, slip, planned, midpoint, bid, ask, mark, fee=FEE):
    mid = (bid + ask) / 2
    if midpoint is not None:
        floating = (mid - float(midpoint)) * side * qty
    else:
        liquidate = mark - side * float(slip)
        floating = ((liquidate - float(price)) * side - (float(price) + liquidate) * float(fee)) * qty
    equity = float(balance) + floating
    daily = float(policy.day_open_balance) - equity
    total = float(policy.initial) - np.minimum(float(balance), equity)
    remaining = np.maximum(0, (mark - float(stop)) * side + float(slip)
                           + (float(price) + mark) * float(fee)) * qty
    at_risk = np.maximum(float(planned), np.maximum(0, -floating) + remaining)
    amount = lambda key: float(policy.amount(key))
    masks = {'internal:daily_loss': daily >= amount('internal_daily_loss_usd') - 1e-9,
             'internal:total_loss': total >= amount('internal_total_loss_usd') - 1e-9,
             'internal:aggregate_risk': at_risk > float(policy.open_cap) + 1e-9,
             'internal:gross_notional': mid * qty > amount('max_gross_notional_usd') + 1e-9,
             'firm:daily_loss': daily >= amount('firm_daily_loss_usd') - 1e-9,
             'firm:total_loss': total >= amount('firm_total_loss_usd') - 1e-9}
    return equity, daily, total, masks


def simulate(rows, windows, rules, *, midpoint=False, benchmark=False, stop_distances=None,
             contract=CONTRACT, fee=FEE, slip_floor=D('0.05'), minimum=D('0.01'), step=D('0.01')):
    policy = StellarLiteRisk(rules, 'phase1')
    balance, peak = policy.initial, float(policy.initial)
    drawdown = max_daily = max_total = 0.0
    trades, rejections, breaches, qualifying = [], [], [], set()
    brakes = Counter()
    for row in rows:
        day = row['date']
        side = 1 if benchmark else row['gold_side']
        distance = STOP if stop_distances is None else stop_distances[day]
        sizing = {'stop': distance, 'contract': contract, 'fee': fee, 'minimum': minimum, 'step': step}
        entry, end, t, bid, ask, prior, start, finish = windows[day]
        state = policy.observe(utc(entry), balance, qualifying_days=len(qualifying))
        for key in ('drawdown_brake', 'finish_line_brake', 'phase_entry_lock'):
            brakes[key] += int(state[key])
        estimated_slip = slippage(q(ask[prior]) - q(bid[prior]), slip_floor)
        request = size_order(policy, q(ask[prior]) + estimated_slip, estimated_slip, **sizing)
        if request['decision'] != 'ALLOW':
            rejections.append({'date': day, 'when': 'submission', **request})
            continue
        slip = slippage(q(ask[start]) - q(bid[start]), slip_floor)
        price = q(ask[start] if side == 1 else bid[start]) + side * slip
        policy.observe(utc(t[start]), balance, qualifying_days=len(qualifying))
        sized = size_order(policy, price, slip, D(request['lots']), **sizing)
        if sized['decision'] != 'ALLOW':
            rejections.append({'date': day, 'when': 'fill', **sized})
            continue
        qty = D(sized['lots']) * contract
        planned = D(sized['stressed_stop_loss_usd'])
        stop = price - side * distance
        marks = bid if side == 1 else ask
        mids = (q(bid[start]) + q(ask[start])) / 2 if midpoint else None
        triggers = np.flatnonzero(((marks[start:finish + 1] - float(stop)) * side <= 1e-9)
                                  & (t[start:finish + 1] < end))
        hit = start + int(triggers[0]) if len(triggers) else None
        out = int(np.searchsorted(t, t[hit] + DELAY)) if hit is not None else finish
        reason = 'protective_stop' if hit is not None else 'time'
        path = slice(start, out + 1)
        equity, daily, total, masks = risk_marks(policy, balance, float(qty), price, stop, side, slip, planned,
                                                  mids, bid[path], ask[path], marks[path], fee)
        risk = np.flatnonzero(np.logical_or.reduce(list(masks.values())))
        if len(risk):
            forced = int(np.searchsorted(t, t[start + risk[0]] + DELAY))
            if forced < out:
                out, reason = forced, 'risk_liquidation'
        length = out - start + 1
        for label, mask in masks.items():
            affected = np.flatnonzero(mask[:length])
            if len(affected):
                breaches.append({'date': day, 'type': label, 'first_utc': utc(t[start + affected[0]]),
                                 'last_utc': utc(t[start + affected[-1]]), 'quote_marks': len(affected)})
        policy.daily_lock |= bool(masks['internal:daily_loss'][:length].any())
        policy.total_lock |= bool(masks['internal:total_loss'][:length].any())
        policy.firm_loss_lock |= any(masks[key][:length].any() for key in ('firm:daily_loss', 'firm:total_loss'))
        if midpoint:
            book_entry = mids
            book_exit = (q(bid[out]) + q(ask[out])) / 2
            pnl = (book_exit - book_entry) * side * qty
        else:
            book_entry = price
            book_exit = q(marks[out]) - side * slip
            pnl = ((book_exit - book_entry) * side - (book_entry + book_exit) * fee) * qty
        balance += pnl
        if pnl != 0:
            qualifying.add(policy.day)
        close = policy.observe(utc(t[out]), balance, qualifying_days=len(qualifying))
        for key, prefix in (('internal_breaches', 'internal'), ('firm_loss_limit_breaches', 'firm')):
            breaches.extend({'date': day, 'type': f'{prefix}:{label}', 'when': 'closed fill',
                             'first_utc': utc(t[out])} for label in close[key])
        path_equity = np.r_[peak, equity[:length], float(balance)]
        drawdown = max(drawdown, float(np.max(np.maximum.accumulate(path_equity) - path_equity)))
        peak = float(np.max(path_equity))
        max_daily = max(max_daily, float(daily[:length].max()), float(close['daily_loss_usd']))
        max_total = max(max_total, float(total[:length].max()), float(close['total_loss_usd']))
        trades.append({'date': day, 'side': side, 'pnl_usd': str(pnl), 'lots': sized['lots'],
                       'entry_utc': utc(t[start]), 'exit_utc': utc(t[out]), 'exit_reason': reason,
                       'entry': str(book_entry), 'exit': str(book_exit), 'protective_stop': str(stop),
                       'stop_delay_ms': int(t[out] - t[hit]) if reason == 'protective_stop' else None,
                       'planned_loss_usd': str(planned),
                       'quote_half_spreads_usd': str((q(ask[start]) - q(bid[start])
                                                     + q(ask[out]) - q(bid[out])) * qty / 2),
                       'modeled_residual_slippage_usd': str(2 * slip * qty),
                       'modeled_commission_usd': str((price + q(marks[out]) - side * slip) * fee * qty),
                       'stop_overrun': reason == 'protective_stop' and -pnl > planned})
    return {'trades': trades, 'booked': len(trades), 'net_usd': str(balance - policy.initial),
            'rejections': rejections, 'breaches': breaches, 'brake_checks': dict(brakes),
            'drawdown_usd': drawdown, 'max_daily_loss_usd': max_daily, 'max_total_loss_usd': max_total,
            'late_stop_fills': [r['date'] for r in trades if (r['stop_delay_ms'] or 0) > 5000],
            'stop_overruns': [r['date'] for r in trades if r['stop_overrun']]}


def compare(blocks, counts, windows, rules, **execution):
    reports, target_blocks = {}, {}
    for name, rows in blocks.items():
        candidate = simulate(rows, windows, rules, **execution)
        benchmark = simulate(rows, windows, rules, benchmark=True, **execution)
        a, b = ({r['date']: D(r['pnl_usd']) for r in arm['trades']} for arm in (candidate, benchmark))
        paired = {day: a[day] - b[day] for day in a.keys() & b.keys()}
        top_uplift = sorted((x for x in paired.values() if x > 0), reverse=True)[:5]
        top_candidate = sorted((x for x in a.values() if x > 0), reverse=True)[:5]
        reports[name] = {'candidate': candidate, 'benchmark': benchmark, 'common_dates': len(paired),
                         'all_booked_uplift_usd': str(sum(a.values()) - sum(b.values())),
                         'same_date_uplift_usd': str(sum(paired.values())),
                         'same_date_uplift_ex_top_five_usd': str(sum(paired.values()) - sum(top_uplift)),
                         'candidate_ex_top_five_usd': str(sum(a.values()) - sum(top_candidate))}
        target_blocks[name] = counts[name], list(a.values())
    return {'blocks': reports, 'target_gate': evaluate_target(target_blocks, largest_wins=5)}


def main():
    if CLOSURE.exists():
        raise RuntimeError('The frozen gold equity-open rule is closed')
    if RESULT.exists():
        raise FileExistsError('This frozen rule already has a result')
    spec_hash = digest(SPEC)
    if digest(GOLD) != GOLD_HASH or digest(INPUT) != INPUT_HASH:
        raise ValueError('Frozen payoff or signal receipt changed')
    gold, inputs = (json.loads(path.read_text(encoding='utf-8')) for path in (GOLD, INPUT))
    if (inputs['gold_audit_sha256'] != GOLD_HASH or not inputs['eligible_to_propose']
            or any(digest(path) != gold['inputs_sha256'][path.name] for path in (PROFILE, CONTRACT_EXPORT))):
        raise ValueError('Preflight or sizing inputs differ from the freeze')
    initial = D(inputs['hurdle_usd_per_signal_date'])
    print(f'Frozen midpoint hurdle: ${initial:.2f} per trade', flush=True)
    rules = profile()
    counts = {name: row['weekdays'] for name, row in gold['blocks'].items()}
    # Use the payoff receipt's canonical labels. The earlier input audit decoded its labels with the host code page.
    names_by_size = {weekdays: name for name, weekdays in counts.items()}
    blocks = {names_by_size[inputs['blocks'][name]['weekdays']]:
              [row for row in rows if row['status'] == 'signal'] for name, rows in inputs['rows'].items()}
    windows = load_windows(gold, blocks)
    midpoint = {name: simulate(rows, windows, rules, midpoint=True) for name, rows in blocks.items()}
    values = {name: (counts[name], [row['pnl_usd'] for row in account['trades']]) for name, account in midpoint.items()}
    gate = evaluate_midpoint_target(values)
    actual = gate['required_net_per_trade_usd']
    if actual is not None and D(actual) < initial:
        raise ValueError('Actual frequency cannot lower the frozen hurdle')
    result = {'decision': 'MIDPOINT_GATE_PASSED' if gate['passed'] else 'BLOCKED_MIDPOINT_TARGET',
              'initial_hurdle_usd': str(initial), 'booking_raised_hurdle': actual is None or D(actual) > initial,
              'midpoint_gate': gate, 'midpoint_accounts': midpoint,
              'stressed': compare(blocks, counts, windows, rules) if gate['passed'] else None,
              'inputs_sha256': {SPEC.name: spec_hash, GOLD.name: GOLD_HASH, INPUT.name: INPUT_HASH},
              'live_trading': False, 'holdout_opened': False}
    profile()
    save_receipt(RESULT, result)
    print(json.dumps({key: result[key] for key in ('decision', 'booking_raised_hurdle', 'midpoint_gate')}, indent=2))
    for name, account in midpoint.items():
        print(name, {key: account[key] for key in ('drawdown_usd', 'breaches', 'late_stop_fills', 'stop_overruns')},
              dict(Counter(row['reason'] for row in account['rejections'])))


if __name__ == '__main__':
    main()
