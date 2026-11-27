"""Score the frozen AUD/USD silver/gold development rule once, offline."""

from collections import Counter
from datetime import date
from decimal import Decimal
import json
from zipfile import ZipFile

import numpy as np

from audusd_silver_gold_preflight import ENTRY, EXIT, HERE, METALS, QUOTES, RAW_QUOTE, STEM, clock, millis, profile
from gbpusd_dollar_confirmation_preflight import MAP, MODES, PROFILE, digest, save_receipt, stamp
from gbpusd_dollar_confirmation_replay import simulate
from gbpusd_triangle_dislocation_replay import score_stress
from phase1_target_gate import evaluate_midpoint_target


PREFLIGHT = HERE / f'{STEM}-preflight.json'
RESULT = HERE / f'{STEM}-result.json'
CLOSURE = HERE / f'{STEM}-closure.json'
PREFLIGHT_HASH = '95a10a3243da8033be21a7bb3c046456d153ab540b44dd6364b5d733c63cda0f'


def ticks_for_window(raw, day):
    entry_clock, exit_clock = (clock(day, label) for label in (ENTRY, EXIT))
    epoch = round(entry_clock.replace(hour=0, minute=0).timestamp() * 1000)
    entry, end = (stamp(day, label) for label in (ENTRY, EXIT))
    prefix = day.strftime('%Y%m%d ').encode()
    start = raw.index(b'\n' + prefix + entry_clock.strftime('%H').encode()) + 10
    ticks = []
    for match in RAW_QUOTE.finditer(raw, start):
        if raw[match.start() - 9:match.start()] != prefix:
            break
        timestamp = epoch + millis(int(match[1]))
        if timestamp > end + 5000:
            break
        if timestamp < entry - 5000:
            continue
        bid, ask = (float(match[index]) for index in (2, 3))
        if 0 < bid <= ask:
            ticks.append((timestamp, round(bid * 1_000_000), round(ask * 1_000_000)))
    times, bid, ask = np.asarray(ticks, dtype=np.int64).T
    prior = int(np.searchsorted(times, entry)) - 1
    indexes = {mode: tuple(map(int, np.searchsorted(times, (entry + delay, end + delay))))
               for mode, (delay, _) in MODES.items()}
    if (np.any(np.diff(times) < 0) or prior < 0
            or any(b >= len(times) or times[a] > entry + 5000 or times[b] > end + 5000
                   for a, b in indexes.values())):
        raise ValueError(f'Frozen quote endpoints changed on {day}')
    left, right = indexes['base'][0], indexes['stress'][1]
    if np.diff(times[left:right + 1]).max() > 120000:
        raise ValueError(f'Frozen quote path changed on {day}')
    return {'entry': entry, 'end': end, 't': times, 'bid': bid, 'ask': ask,
            'previous_ask': int(ask[prior]), 'indexes': indexes}


def read_windows(receipt, block_rows):
    windows = {}
    for name, expected in receipt['inputs_sha256'].items():
        path = (QUOTES if name.endswith('.zip') else METALS) / name
        if digest(path) != expected:
            raise ValueError(f'Frozen source changed: {name}')
        if path.suffix != '.zip':
            continue
        rows = [row for row in block_rows[name[7:11]] if row['date'].replace('-', '')[:6] == name[7:13]]
        if not rows:
            continue
        with ZipFile(path) as archive:
            member, = (name for name in archive.namelist() if name.lower().endswith('.csv'))
            raw = archive.read(member)
        for row in rows:
            windows[row['date']] = ticks_for_window(raw, date.fromisoformat(row['date']))
        print(f'Verified {name}: {len(rows)} frozen opportunities', flush=True)
    return windows


def main():
    if CLOSURE.exists():
        raise RuntimeError('The frozen silver/gold rule is closed')
    if RESULT.exists():
        raise FileExistsError('The frozen run already has a saved result')
    if digest(PREFLIGHT) != PREFLIGHT_HASH:
        raise ValueError('Frozen preflight receipt changed')
    receipt = json.loads(PREFLIGHT.read_text(encoding='utf-8'))
    for path, field in ((HERE / f'{STEM}-spec.txt', 'spec_sha256'),
                        (MAP, 'coverage_map_sha256'), (PROFILE, 'risk_profile_sha256')):
        if digest(path) != receipt[field]:
            raise ValueError(f'Frozen input changed: {path.name}')
    if receipt['decision'] != 'FREQUENCY_PASS':
        raise ValueError('The frequency gate did not pass')
    initial = Decimal(receipt['required_net_per_trade_usd'])
    print(f'Frozen midpoint hurdle: ${initial:.2f} per trade', flush=True)
    rules = profile()
    periods = receipt['blocks']
    executable = {year: [dict(row, candidate=row['side'], benchmark=1, status='booked')
                         for row in receipt['days'] if row['date'].startswith(year) and row['status'] == 'executable']
                  for year in periods}
    if any(len(rows) != periods[year]['executable'] for year, rows in executable.items()):
        raise ValueError('Frozen date count mismatch')
    windows = read_windows(receipt, executable)

    midpoint = {year: simulate(rows, windows, 'candidate', 'stress', rules, midpoint_account=True)
                for year, rows in executable.items()}
    blocks = {year: (periods[year]['weekdays'], [trade['net_usd'] for trade in report['trades']])
              for year, report in midpoint.items()}
    gate = evaluate_midpoint_target(blocks)
    actual = gate['required_net_per_trade_usd']
    if actual is not None and Decimal(actual) < initial:
        raise ValueError('Booking cannot lower the frozen hurdle')
    outcome = {
        'decision': 'MIDPOINT_GATE_PASSED' if gate['passed'] else 'BLOCKED_MIDPOINT_TARGET',
        'preflight_sha256': PREFLIGHT_HASH, 'spec_sha256': receipt['spec_sha256'],
        'initial_hurdle_usd': str(initial), 'booking_raised_hurdle': actual is None or Decimal(actual) > initial,
        'midpoint_gate': gate, 'midpoint_accounts': midpoint,
        'midpoint_accounting': 'Chronological midpoint equity with stressed order sizing and executable stop timing.',
        'stressed_results': None, 'holdout_opened': False, 'live_trading': False,
    }
    if gate['passed']:
        # The shared scorer uses all calendar weekdays as its frequency denominator.
        calendar_rows = {year: [row for row in receipt['days'] if row['date'].startswith(year)] for year in periods}
        for year, rows in executable.items():
            booked_by_date = {row['date']: row for row in rows}
            calendar_rows[year] = [booked_by_date.get(row['date'], row) for row in calendar_rows[year]]
        outcome['stressed_results'] = score_stress(calendar_rows, windows, rules)

    profile()
    save_receipt(RESULT, outcome)
    print(json.dumps({year: {'rejections': dict(Counter(item['reason'] for item in report['rejections'])),
                            'breaches': report['breaches'], 'drawdown_usd': report['drawdown_usd']}
                      for year, report in midpoint.items()}, indent=2))
    print(json.dumps({key: outcome[key] for key in ('decision', 'booking_raised_hurdle', 'midpoint_gate')}, indent=2))


if __name__ == '__main__':
    main()
