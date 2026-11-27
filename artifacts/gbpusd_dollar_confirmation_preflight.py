"""Freeze executable GBP/USD and USD/CHF signal inputs before replay."""

from collections import Counter
from datetime import date, timedelta
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

from fx_development_clock_coverage import GRID, clock, dates, HERE, KIT, WORK

sys.path.insert(0, str(WORK / 'go-x20/work'))
import daily_breakout as feed
from session_replay import utc


SPEC = HERE / 'gbpusd-dollar-confirmation-v1-spec.txt'
SPEC_HASH = '718cd48e04a8e9d60c6a91cd4450d811c9c98e944b20c93b78551d348ae6dc5d'
MAP = HERE / 'fx-development-clock-coverage.json'
MAP_HASH = '408c18093d6724a0e4b963e270314c0fb1bdfd05b9bdbed01509e4c97c6461f3'
PROFILE = KIT / 'config/generic-risk-profile.json'
RECEIPT = HERE / 'gbpusd-dollar-confirmation-v1-preflight.json'
MODES = {'base': (250, 80), 'stress': (1000, 180)}
BLOCKS = {'Jan–May 2026': (1, 5), 'Jun–Oct 2026': (6, 10)}
ENTRY = 'New York 09:30'
EXIT = 'New York 12:00'
START = 'New York 08:30'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_inputs():
    if digest(SPEC) != SPEC_HASH or digest(MAP) != MAP_HASH:
        raise ValueError('Frozen specification or original coverage map changed')
    flags = json.loads((KIT / 'config/autopilot.json').read_text())
    if any(flags[key] for key in ('enabled', 'live_trading', 'broker_access', 'demo_orders', 'paid_data')):
        raise ValueError('Offline flag check failed')
    profile = json.loads(PROFILE.read_text())['fundednext_profile']
    if profile['initial_balance_usd'] != 5000 or profile['gross_notional_entry_buffer_usd'] != 100:
        raise ValueError('Stellar Lite profile does not match freeze')
    return profile


def stamp(day, label):
    return int(clock(day, label).timestamp() * 1000)


def preflight_day(day, target, comparator):
    start, entry, end = (stamp(day, label) for label in (START, ENTRY, EXIT))
    row = {'date': day.isoformat(), 'entry_utc': utc(entry), 'time_exit_utc': utc(end)}
    anchors = []
    for pair, tape in (('GBPUSD', target), ('USDCHF', comparator)):
        positions = np.searchsorted(tape.t, (start, entry)) - 1
        if positions[0] < 0 or np.any(np.array([start, entry]) - tape.t[positions] > 5000):
            return dict(row, coverage=f'{pair} stale or missing anchor'), None
        anchors.append(positions)

    orders = {}
    for mode, (delay, _) in MODES.items():
        first, last = map(int, np.searchsorted(target.t, (entry + delay, end + delay)))
        for label, position, order_time in (('entry', first, entry), ('time exit', last, end)):
            if position == len(target.t) or target.t[position] > order_time + 5000:
                return dict(row, coverage=f'{mode} lacks timely GBPUSD {label}'), None
        orders[mode] = (first, last)
    left = min(pair[0] for pair in orders.values())
    right = max(pair[1] for pair in orders.values())
    if np.diff(target.t[left:right + 1]).max() > 120_000:
        return dict(row, coverage='holding quote gap over 120s'), None

    moves = []
    for tape, (a, b) in zip((target, comparator), anchors):
        moves.append(int(tape.bid[b] + tape.ask[b] - tape.bid[a] - tape.ask[a]))
    eligible = min(map(abs, moves)) >= 400
    benchmark = (1 if moves[0] > 0 else -1) if eligible else 0
    candidate = -benchmark if moves[0] * moves[1] > 0 else benchmark
    row.update(coverage='covered', gbp_move_pips=moves[0] / 200, chf_move_pips=moves[1] / 200,
               candidate=candidate, benchmark=benchmark,
               scheduled_fills_utc={mode: [utc(target.t[a]), utc(target.t[b])]
                                    for mode, (a, b) in orders.items()})
    if not eligible:
        return row, None
    segment = slice(left, right + 1)
    window = {key: getattr(target, key)[segment].copy() for key in ('t', 'bid', 'ask')}
    prior = int(anchors[0][1])
    window.update(entry=entry, end=end, previous_bid=int(target.bid[prior]),
                  previous_ask=int(target.ask[prior]),
                  indexes={mode: (a - left, b - left) for mode, (a, b) in orders.items()})
    return row, window


def run_preflight():
    check_inputs()
    archives = {r['name']: r['sha256'] for r in json.loads(MAP.read_text())['sources']}
    records, windows, provenance = [], {}, []
    for month in range(1, 11):
        tapes = []
        for pair in ('GBPUSD', 'USDCHF'):
            tape, metadata = feed.load_month(pair, 2026, month)
            if archives[metadata['archive']] != metadata['sha256']:
                raise ValueError('Source changed after coverage map')
            tapes.append(tape)
            provenance.append(metadata)
        for day in dates(2026, month, month):
            row, window = preflight_day(day, *tapes)
            records.append(row)
            if window is not None:
                windows[row['date']] = window
        print(f'Preflight 2026-{month:02}', flush=True)

    periods = {}
    for block, (first, last) in BLOCKS.items():
        rows = [row for row in records if first <= int(row['date'][5:7]) <= last]
        coverage = Counter(row['coverage'] for row in rows)
        eligible = [row for row in rows if row.get('candidate')]
        directions = Counter(row['candidate'] for row in eligible)
        different = sum(row['candidate'] != row['benchmark'] for row in eligible)
        gates = {'70_percent_coverage': 10 * coverage['covered'] >= 7 * len(rows),
                 '55_matched': len(eligible) >= 55,
                 '12_each_direction': min(directions[-1], directions[1]) >= 12,
                 '15_disagreements': different >= 15}
        periods[block] = dict(weekdays=len(rows), coverage=coverage, eligible=len(eligible),
                              longs=directions[1], shorts=directions[-1], disagreements=different,
                              gates=gates)
    passed = all(all(block['gates'].values()) for block in periods.values())
    return ({'decision': 'PASS' if passed else 'BLOCKED', 'spec_sha256': SPEC_HASH,
             'map_sha256': MAP_HASH, 'risk_profile_sha256': digest(PROFILE),
             'archives': provenance, 'periods': periods, 'days': records,
             'pnl_calculated_in_preflight': False, 'holdout_opened': False}, windows)


def save_receipt(path, contents):
    with path.open('x', encoding='utf-8') as file:
        json.dump(contents, file, indent=2, ensure_ascii=False)
