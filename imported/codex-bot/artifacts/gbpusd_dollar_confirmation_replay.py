"""Run the GBP/USD confirmation test at most once after saved coverage passes."""

from collections import Counter
import json
import sys

import numpy as np

from gbpusd_dollar_confirmation_preflight import (
    BLOCKS, HERE, KIT, MODES, PROFILE, RECEIPT, check_inputs, digest, run_preflight,
    save_receipt, utc,
)

sys.path.insert(0, str(KIT / 'workers'))
from stellar_lite_risk import D, Order, StellarLiteRisk


RESULTS = HERE / 'gbpusd-dollar-confirmation-v1-results.json'
STOP = 2000                      # Quote price in millionths, 20 pips.
COMMISSION = 140                 # Quote price equivalent, 1.4 pips.
STRESS_EXIT = MODES['stress'][1]
PLANNED = STOP + STRESS_EXIT + COMMISSION + 200


def dollars(mills):
    return float(mills) / 1000


def position_violations(policy, balance, entry, stop, side, count, bid, ask, mark, midpoint_entry=None):
    """Apply the profile's marked thresholds to every quote of one stopped intraday position."""
    floating = ((mark.astype(np.int64) - entry) * side - COMMISSION) * count
    if midpoint_entry is not None:
        floating = ((bid.astype(np.int64) + ask) / 2 - midpoint_entry) * side * count
    equity = balance + floating
    remaining = np.maximum(0, ((mark.astype(np.int64) - stop) * side + STRESS_EXIT) * count)
    aggregate = np.maximum(PLANNED * count, np.maximum(0, -floating) + remaining)
    gross_doubled = (bid.astype(np.int64) + ask) * count
    mill_limit = lambda key: int(policy.amount(key) * 1000)
    day_open = (float if midpoint_entry is not None else int)(policy.day_open_balance * 1000)
    daily = day_open - equity
    total = int(policy.initial * 1000) - np.minimum(balance, equity)
    masks = {
        'internal:daily_loss': daily >= mill_limit('internal_daily_loss_usd'),
        'internal:total_loss': total >= mill_limit('internal_total_loss_usd'),
        'internal:gross_notional': gross_doubled > 2 * mill_limit('max_gross_notional_usd'),
        'internal:aggregate_risk': aggregate > int(policy.open_cap * 1000),
        'firm:daily_loss': daily >= mill_limit('firm_daily_loss_usd'),
        'firm:total_loss': total >= mill_limit('firm_total_loss_usd'),
    }
    return equity, daily, total, masks


def simulate(rows, windows, arm, mode, profile, *, midpoint_account=False):
    """Book chronologically. A midpoint screen keeps executable stop and fill timing."""
    policy = StellarLiteRisk(profile, 'phase1')
    delay, slip = MODES[mode]
    balance = peak = int(policy.initial * 1000)
    drawdown = max_day = max_total = 0
    trades, rejected, breaches, qualifying = [], [], [], set()
    brakes = Counter()

    for row in rows:
        day = row['date']
        side = row[arm]
        window = windows[day]
        t, bid, ask = (window[k] for k in ('t', 'bid', 'ask'))
        start, end = window['indexes'][mode]
        pre = policy.observe(utc(window['entry']), D(balance) / 1000, qualifying_days=len(qualifying))
        for brake in ('drawdown_brake', 'finish_line_brake', 'phase_entry_lock'):
            brakes[brake] += int(pre[brake])

        planned_per_lot = D(PLANNED) / 10
        estimated_notional = D(window['previous_ask'] + slip) / 10
        decision = policy.pre_order(Order(estimated_notional, planned_per_lot, True))
        if decision['decision'] == 'REJECT':
            rejected.append({'date': day, 'when': 'submission', **decision})
            continue

        entry = int(ask[start] if side == 1 else bid[start]) + side * slip
        policy.observe(utc(t[start]), D(balance) / 1000, qualifying_days=len(qualifying))
        sizing = policy.pre_order(Order(D(entry) / 10, planned_per_lot, True,
                                        requested_lots=D(decision['lots'])))
        if sizing['decision'] == 'REJECT':
            rejected.append({'date': day, 'when': 'fill check', **sizing})
            continue
        count = int(D(sizing['lots']) * 100)
        stop = entry - side * STOP
        marks = bid if side == 1 else ask
        midpoint_entry = (int(bid[start]) + int(ask[start])) / 2 if midpoint_account else None
        triggers = np.flatnonzero(((marks[start:end + 1] - stop) * side <= 0)
                                  & (t[start:end + 1] < window['end']))
        stop_trigger = start + int(triggers[0]) if len(triggers) else None
        reason, exit_at = 'time', end
        if stop_trigger is not None:
            exit_at = int(np.searchsorted(t, t[stop_trigger] + delay))
            if exit_at > end:
                raise ValueError('Stop fill exceeded scheduled liquidation window')
            reason = 'protective_stop'

        path = slice(start, exit_at + 1)
        equity, daily, total, masks = position_violations(
            policy, balance, entry, stop, side, count, bid[path], ask[path], marks[path], midpoint_entry)
        hit = np.flatnonzero(np.logical_or.reduce(list(masks.values())))
        if len(hit):
            first = start + int(hit[0])
            risk_fill = int(np.searchsorted(t, t[first] + delay))
            if risk_fill < exit_at:
                reason, exit_at = 'risk_liquidation', risk_fill
            length = exit_at - start + 1
            for name, mask in masks.items():
                relevant = np.flatnonzero(mask[:length])
                if len(relevant):
                    breaches.append({'date': day, 'type': name, 'when': 'open mark',
                                     'first_utc': utc(t[start + relevant[0]]),
                                     'last_utc': utc(t[start + relevant[-1]]), 'quote_marks': len(relevant)})
            # Carry the policy's loss locks into the close even if equity recovered during latency.
            policy.daily_lock |= bool(np.any(masks['internal:daily_loss'][:length]))
            policy.total_lock |= bool(np.any(masks['internal:total_loss'][:length]))
            policy.firm_loss_lock |= any(np.any(masks[key][:length]) for key in ('firm:daily_loss', 'firm:total_loss'))

        length = exit_at - start + 1
        if midpoint_account:
            exit_price = (int(bid[exit_at]) + int(ask[exit_at])) / 2
            book_entry = midpoint_entry
            pnl = (exit_price - book_entry) * side * count
        else:
            exit_price = int(marks[exit_at]) - side * slip
            book_entry = entry
            pnl = ((exit_price - book_entry) * side - COMMISSION) * count
        balance += pnl
        qualifying.add(policy.day)
        close = policy.observe(utc(t[exit_at]), D(balance) / 1000, qualifying_days=len(qualifying))
        for key, prefix in (('internal_breaches', 'internal'), ('firm_loss_limit_breaches', 'firm')):
            breaches.extend({'date': day, 'type': f'{prefix}:{label}', 'when': 'closed fill',
                             'first_utc': utc(t[exit_at])} for label in close[key])
        marked = np.r_[peak, equity[:length], balance]
        scalar = float if midpoint_account else int
        drawdown = max(drawdown, scalar(np.max(np.maximum.accumulate(marked) - marked)))
        peak = scalar(marked.max())
        max_day = max(max_day, scalar(daily[:length].max()), scalar(D(close['daily_loss_usd']) * 1000))
        max_total = max(max_total, scalar(total[:length].max()), scalar(D(close['total_loss_usd']) * 1000))
        trades.append({'date': day, 'side': side, 'lots': sizing['lots'], 'net_usd': dollars(pnl),
                       'entry_utc': utc(t[start]), 'exit_utc': utc(t[exit_at]), 'exit_reason': reason,
                       'entry': book_entry / 1e6, 'exit': exit_price / 1e6, 'stop': stop / 1e6,
                       'stop_delay_ms': int(t[exit_at] - t[stop_trigger]) if reason == 'protective_stop' else None,
                       'stop_exceeds_planned_loss': reason == 'protective_stop' and -pnl > PLANNED * count,
                       'pre_order': sizing})

    best = sorted(trades, key=lambda item: item['net_usd'], reverse=True)[:3]
    net = dollars(balance - int(policy.initial * 1000))
    return {'net_usd': net, 'completed': len(trades), 'drawdown_usd': dollars(drawdown),
            'max_daily_loss_usd': dollars(max_day), 'max_total_loss_usd': dollars(max_total),
            'best_three': best, 'net_ex_best_three_usd': round(net - sum(t['net_usd'] for t in best), 3),
            'late_stop_fills': [t['date'] for t in trades if (t['stop_delay_ms'] or 0) > 5000],
            'stop_overruns': [t['date'] for t in trades if t['stop_exceeds_planned_loss']],
            'breaches': breaches, 'brake_checks': dict(brakes), 'rejections': rejected, 'trades': trades}


def run_replay(preflight, windows, profile):
    overall = {}
    for block, (first, last) in BLOCKS.items():
        rows = [row for row in preflight['days'] if row.get('candidate') and first <= int(row['date'][5:7]) <= last]
        modes = {mode: {arm: simulate(rows, windows, arm, mode, profile)
                        for arm in ('candidate', 'benchmark')} for mode in MODES}
        a, b = (modes['stress'][arm] for arm in ('candidate', 'benchmark'))
        a_by_day, b_by_day = ({t['date']: t['net_usd'] for t in arm['trades']} for arm in (a, b))
        contributions = sorted(((a_by_day.get(d, 0) - b_by_day.get(d, 0), d)
                                for d in a_by_day.keys() | b_by_day.keys()), reverse=True)
        best_paired = [(round(value, 3), day) for value, day in contributions if value > 0][:3]
        uplift = round(a['net_usd'] - b['net_usd'], 3)
        gates = {'positive_base_and_stress': all(mode['candidate']['net_usd'] > 0 for mode in modes.values()),
                 'positive_stress_uplift': uplift > 0,
                 'positive_stress_ex_best_three': a['net_ex_best_three_usd'] > 0,
                 'minimum_executed_per_arm': all(arm['completed'] >= 50 for mode in modes.values() for arm in mode.values()),
                 'candidate_zero_breaches_or_late_stops': all(not mode['candidate']['breaches'] and
                                                            not mode['candidate']['late_stop_fills']
                                                            for mode in modes.values())}
        overall[block] = {'modes': modes, 'gates': gates, 'stressed_uplift_usd': uplift,
                          'best_three_paired_contributions': best_paired,
                          'stressed_uplift_ex_best_three_usd': round(uplift - sum(v for v, _ in best_paired), 3)}
    passed = all(all(block['gates'].values()) for block in overall.values())
    return {'decision': 'DEVELOPMENT_PASS' if passed else 'NO CANDIDATE', 'periods': overall,
            'preflight_sha256': digest(RECEIPT), 'spec_sha256': preflight['spec_sha256'],
            'profile_sha256': digest(PROFILE), 'holdout_opened': False, 'live_trading': False}


if __name__ == '__main__':
    if RESULTS.exists() or RECEIPT.exists():
        raise FileExistsError('Frozen attempt already started; reuse the saved receipts')
    profile = check_inputs()
    preflight, windows = run_preflight()
    save_receipt(RECEIPT, preflight)
    print(json.dumps({'decision': preflight['decision'], 'periods': preflight['periods']}), flush=True)
    if preflight['decision'] == 'PASS':
        results = run_replay(preflight, windows, profile)
        save_receipt(RESULTS, results)
        print(results['decision'], flush=True)
