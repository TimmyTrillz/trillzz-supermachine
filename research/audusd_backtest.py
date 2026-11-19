"""Run frozen, source-clock AUDUSD bid/ask diagnostics. No account or broker APIs."""
import argparse
from collections import deque
import csv
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal as D
from hashlib import sha256
from html import escape
import json
from pathlib import Path

from metatrader_audusd import OriginalAudusd


PIP = D('0.0001')
ONE_MILLISECOND = timedelta(milliseconds=1)
MANIFEST = Path(__file__).with_name('audusd_preregistration.json')


@dataclass(frozen=True)
class Friction:
    spread: D
    slip: D
    fee: D

    def __post_init__(self):
        if (not all(value.is_finite() for value in (self.spread, self.slip, self.fee))
                or self.spread < 1 or min(self.slip, self.fee) < 0):
            raise ValueError('invalid simulated friction')

    def price(self, event, direction):
        # Additional spread is applied symmetrically around the observed midpoint.
        extra = (event.spread * (self.spread - 1)) / 2
        return event.ask + extra + self.slip * PIP if direction == 1 else event.bid - extra - self.slip * PIP


@dataclass(frozen=True)
class Trade:
    signal_sequence: int
    signal_time: str
    entry_sequence: int
    entry_time: str
    exit_sequence: int
    exit_time: str
    direction: int
    exit_reason: str
    entry_spread_pips: D
    exit_spread_pips: D
    pnl_pips: D


def signals(closes, pressure):
    """Only completed bars enter these fixed rules."""
    momentum = reversal = 0
    if len(closes) == 4:
        first, second, third, last = closes
        if first < second < third < last and last - first >= 2 * PIP:
            momentum = 1
        elif first > second > third > last and first - last >= 2 * PIP:
            momentum = -1
        if abs(third - first) <= PIP and abs(last - third) >= 3 * PIP:
            reversal = -1 if last > third else 1
    return dict(trend=momentum, reversion=reversal,
                pressure=1 if pressure >= 20 else -1 if pressure <= -20 else 0)


class Simulation:
    def __init__(self, hypothesis, scenario, control, friction):
        self.hypothesis = hypothesis
        self.scenario = scenario
        self.control = control
        self.friction = friction
        self.pending = None
        self.position = None
        self.trades = []
        self.signals = 0
        self.expired = 0
        self.realized = self.marked_peak = self.marked_drawdown = D(0)

    def submit(self, event, direction):
        if direction and self.pending is None and self.position is None:
            self.signals += 1
            self.pending = event, -direction if self.control else direction

    def mark(self, position_pips):
        equity = self.realized + position_pips
        self.marked_peak = max(self.marked_peak, equity)
        self.marked_drawdown = max(self.marked_drawdown, self.marked_peak - equity)

    def advance(self, event, ordinal, interrupted, config):
        if self.position:
            signal, entry, direction, price, opened = self.position
            executable = self.friction.price(event, -direction)
            loss = (executable - price) * direction
            net = loss / PIP - 2 * self.friction.fee
            self.mark(net)
            reason = None
            if loss <= -config['stop_pips'] * PIP:
                reason = 'stop'
            elif interrupted:
                reason = 'gap_or_date'
            elif event.wall_time - entry.wall_time >= config['timeout']:
                reason = 'timeout'
            elif ordinal - opened >= config['hold_events']:
                reason = 'event_limit'
            if reason:
                self.trades.append(Trade(
                    signal.sequence, signal.wall_time.isoformat(), entry.sequence, entry.wall_time.isoformat(),
                    event.sequence, event.wall_time.isoformat(), direction, reason,
                    entry.spread / PIP, event.spread / PIP, net))
                self.realized += net
                self.position = None
        elif self.pending:
            signal, direction = self.pending
            elapsed = event.wall_time - signal.wall_time
            if interrupted or elapsed > config['max_wait']:
                self.expired += 1
                self.pending = None
            elif elapsed >= config['latency']:
                price = self.friction.price(event, direction)
                self.position = signal, event, direction, price, ordinal
                self.mark((self.friction.price(event, -direction) - price) * direction / PIP
                          - 2 * self.friction.fee)
                self.pending = None


def run(events, spec):
    start, end = map(date.fromisoformat, spec['dates'])
    if start > end or start < date(2026, 10, 1) or end > date(2026, 10, 30):
        raise ValueError('this study accepts only registered October 2026 development dates')
    models = []
    for name in spec['hypotheses']:
        for scenario, values in spec['cost_scenarios'].items():
            friction = Friction(*(D(values[key]) for key in
                                  ('spread_multiplier', 'slippage_pips_per_side',
                                   'commission_equivalent_pips_per_side')))
            for control in (False, True):
                models.append(Simulation(name, scenario, control, friction))

    config = dict(spec, timeout=timedelta(seconds=spec['timeout_seconds']),
                  max_wait=spec['max_entry_wait_ms'] * ONE_MILLISECOND,
                  latency=spec['entry_latency_ms'] * ONE_MILLISECOND)
    age_limit = spec['max_side_age_ms'] * ONE_MILLISECOND
    if (not timedelta(0) < config['latency'] <= config['max_wait']
            or not timedelta(0) < age_limit <= timedelta(seconds=2)):
        raise ValueError('invalid research latency or quote-side age')
    reset_gap = timedelta(seconds=spec['reset_gap_seconds'])
    closes = deque(maxlen=4)
    previous = None
    bar_count = pressure = eligible = 0
    rejected = dict(nonpositive_or_incomplete=0, stale_side=0)
    for event in events:
        day = event.wall_time.date()
        if not start <= day <= end:
            continue
        if event.bid is None or event.ask is None or event.bid >= event.ask:
            rejected['nonpositive_or_incomplete'] += 1
            continue
        if any(age is None or not timedelta(0) <= age <= age_limit for age in event.wall_ages):
            rejected['stale_side'] += 1
            continue
        eligible += 1
        interrupted = previous is not None and (
            day != previous.wall_time.date() or event.wall_time - previous.wall_time > reset_gap)
        for model in models:
            if model.position is not None or model.pending is not None:
                model.advance(event, eligible, interrupted, config)
        if interrupted:
            closes.clear()
            bar_count = pressure = 0
        elif previous is not None:
            pressure += int(event.bid > previous.bid) - int(event.ask < previous.ask)
        previous = event
        bar_count += 1
        if bar_count == spec['bar_events']:
            closes.append((event.bid + event.ask) / 2)
            directions = signals(closes, pressure)
            for model in models:
                model.submit(event, directions[model.hypothesis])
            bar_count = pressure = 0
    return models, dict(eligible=eligible, **rejected)


def metrics(trades):
    pnl = [trade.pnl_pips for trade in trades]
    wins = sum(value > 0 for value in pnl)
    losses = sum(value < 0 for value in pnl)
    gains = sum((value for value in pnl if value > 0), D(0))
    losses_pips = -sum((value for value in pnl if value < 0), D(0))
    equity, peak, drawdown = D(0), D(0), D(0)
    for value in pnl:
        equity += value
        peak = max(peak, equity)
        drawdown = max(drawdown, peak - equity)
    return dict(trades=len(pnl), wins=wins, losses=losses, flat=len(pnl) - wins - losses,
                net_pips=equity, expectancy_pips=equity / len(pnl) if pnl else None,
                win_rate_pct=D(100) * wins / len(pnl) if pnl else None,
                profit_factor=gains / losses_pips if losses_pips else None,
                gross_win_pips=gains, gross_loss_pips=losses_pips,
                closed_trade_drawdown_pips=drawdown)


def write_svg(path, models):
    """Render realized equity curves on shared axes within each hypothesis."""
    columns = ['#167269', '#8045ab', '#b24719']
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="880" height="790" viewBox="0 0 880 790">',
           '<rect width="880" height="790" fill="#fff"/>',
           '<g font-family="sans-serif" fill="#24282d">',
           '<text x="40" y="34" font-size="22">AUDUSD October development diagnostic</text>',
           '<text x="40" y="58" font-size="14">Realized P/L in pips against source event sequence</text>']
    for index, name in enumerate(dict.fromkeys(model.hypothesis for model in models)):
        selected = [model for model in models if model.hypothesis == name and not model.control]
        series = []
        for model in selected:
            values = [(0, D(0))]
            for trade in model.trades:
                values.append((trade.exit_sequence, values[-1][1] + trade.pnl_pips))
            series.append(values)
        extent = max(max(values)[0] for values in series) or 1
        low = min(value for values in series for _, value in values)
        high = max(value for values in series for _, value in values)
        span = high - low or D(1)
        top = 108 + index * 224
        svg.append(f'<text x="40" y="{top-17}" font-size="17">{escape(name)}</text>')
        for level in (low, (low + high) / 2, high):
            y = top + 145 - 145 * float((level - low) / span)
            svg.extend((f'<text x="88" y="{y+4:.1f}" text-anchor="end" font-size="11">{level:.0f}</text>',
                        f'<path d="M95 {y:.1f} H835" stroke="#dadde0"/>'))
        for offset, (model, values) in enumerate(zip(selected, series)):
            color = columns[offset]
            points = ' '.join(f'{95 + 740 * seq / extent:.1f},{top + 145 - 145 * float((value - low) / span):.1f}'
                              for seq, value in values)
            svg.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="1.5"/>')
            svg.append(f'<text x="{95+offset*155}" y="{top+171}" fill="{color}" font-size="13">{escape(model.scenario)}</text>')
    svg.append('</g></svg>')
    path.write_text('\n'.join(svg) + '\n', encoding='utf-8')


def write_results(directory, models, counts, spec, spec_bytes):
    directory.mkdir(parents=True, exist_ok=True)
    summaries = {}
    with (directory / 'trades.csv').open('w', encoding='utf-8', newline='') as output:
        writer = csv.writer(output, lineterminator='\n')
        writer.writerow(('hypothesis', 'scenario', 'control', *Trade.__dataclass_fields__))
        for model in models:
            key = '/'.join((model.hypothesis, model.scenario, 'opposite' if model.control else 'rule'))
            totals = metrics(model.trades)
            totals.update(signals=model.signals, expired_entries=model.expired,
                          sampled_liquidation_drawdown_pips=model.marked_drawdown,
                          pending_at_end=int(model.pending is not None),
                          unclosed_at_end=int(model.position is not None))
            for label, (start, end) in spec['segments'].items():
                totals[label] = metrics([trade for trade in model.trades if start <= trade.entry_time[:10] <= end])
            summaries[key] = totals
            for trade in model.trades:
                writer.writerow((model.hypothesis, model.scenario, int(model.control),
                                 *(getattr(trade, name) for name in Trade.__dataclass_fields__)))
    (directory / 'summary.json').write_text(json.dumps(
        dict(manifest_sha256=sha256(spec_bytes).hexdigest(), archive_sha256=spec['archive_sha256'],
             source_observations=counts, simulations=summaries),
        default=str, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    write_svg(directory / 'equity.svg', models)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    spec_bytes = MANIFEST.read_bytes()
    spec = json.loads(spec_bytes)
    archive = OriginalAudusd.open(args.archive, spec['archive_sha256'])
    models, counts = run(archive.events(), spec)
    write_results(args.output, models, counts, spec, spec_bytes)


if __name__ == '__main__':
    main()
