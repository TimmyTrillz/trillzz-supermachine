"""Measure a relaxed one-round-trip ceiling from original bid/ask ticks."""
import argparse
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
import json
from pathlib import Path

from backtest_offline import json_value
from execution_offline import D, Quote, market_price
from supermachine_intraday import calendar
from supermachine_portfolio import Archives, at, raw_session_rows, settings


MONTHS = ('202110', '202111')
SYMBOLS = ('AUDUSD', 'NZDUSD', 'USDJPY', 'USDCHF', 'USDCAD', 'USDMXN')
WINDOWS = ((b'0210', b'0510', '07:10–10:10 UTC'),
           (b'0510', b'1010', '10:10–15:10 UTC'),
           (b'1010', b'1410', '15:10–19:10 UTC'))
STOP = D('.004')


@dataclass
class Envelope:
    cheap: tuple | None = None
    rich: tuple | None = None
    low: tuple | None = None
    high: tuple | None = None
    buy: tuple | None = None
    sell: tuple | None = None
    quotes: int = 0

    def observe(self, stamp, raw_bid, raw_ask):
        bid, ask = float(raw_bid), float(raw_ask)
        if not 0 < bid < ask:
            return
        row = stamp, raw_bid, raw_ask, bid, ask
        self.quotes += 1
        if self.cheap is not None:
            up = bid - self.cheap[4]
            down = self.rich[3] - ask
            if self.buy is None or up > self.buy[0]:
                self.buy = up, self.cheap, row
            if self.sell is None or down > self.sell[0]:
                self.sell = down, self.rich, row
        if self.cheap is None or ask < self.cheap[4]:
            self.cheap = row
        if self.rich is None or bid > self.rich[3]:
            self.rich = row
        if self.low is None or bid < self.low[3]:
            self.low = row
        if self.high is None or ask > self.high[4]:
            self.high = row


def quote(row):
    return Quote(at(row[0]), D(row[1].decode()), D(row[2].decode()))


def summarize(symbol, envelope, market, gap_ticks):
    _, contract, costs, lots, *_ = market
    if envelope.quotes < 2:
        return dict(status='insufficient_quotes', quotes=envelope.quotes)
    minimum = D(envelope.low[1].decode())
    maximum = D(envelope.high[2].decode())
    units = lots * contract.units_per_lot
    tick = contract.tick_size
    fee = 2 * costs.commission_per_side_per_lot * lots
    max_fill = maximum + (costs.slip_ticks + 1) * tick
    min_fill = minimum - (costs.slip_ticks + 1) * tick
    adverse_move = STOP * max_fill + (1 + gap_ticks + costs.slip_ticks) * tick
    risk_conversion = min_fill - adverse_move if symbol.startswith('USD') else D(1)
    if risk_conversion <= 0:
        return dict(status='cannot_certify_risk', quotes=envelope.quotes)
    max_risk = units * adverse_move / risk_conversion + fee
    max_notional = units if symbol.startswith('USD') else units * max_fill
    if (max_risk > D('12.50') or max_notional > 1000 or contract.margin_per_lot_account * lots > 100
        or not contract.min_lot <= lots <= contract.max_lot or (lots - contract.min_lot) % contract.lot_step):
        return dict(status='cannot_certify_risk', quotes=envelope.quotes,
                    planned_risk_bound=max_risk, notional_bound=max_notional)
    raw_up = D(envelope.buy[2][1].decode()) - D(envelope.buy[1][2].decode())
    raw_down = D(envelope.sell[1][1].decode()) - D(envelope.sell[2][2].decode())
    # A tiny cushion covers binary-float tie selection only. Exact witness
    # arithmetic below retains the original decimal prices and tick rounding.
    move = max(raw_up, raw_down) + D('1e-10') - 2 * costs.slip_ticks * tick
    conversion = minimum if symbol.startswith('USD') else D(1)
    cap = max(D(0), move * units / conversion - fee)
    witnesses = []
    for side, record in (('buy', envelope.buy), ('sell', envelope.sell)):
        _, opening, closing = record
        entry, exit_at = quote(opening), quote(closing)
        a = market_price(entry, side, contract, costs)
        b = market_price(exit_at, 'sell' if side == 'buy' else 'buy', contract, costs)
        delta = b - a if side == 'buy' else a - b
        divisor = (exit_at.ask if delta >= 0 else exit_at.bid) if symbol.startswith('USD') else D(1)
        witnesses.append(dict(side=side, entry=entry.__dict__, exit=exit_at.__dict__,
                              stressed_net=units * delta / divisor - fee))
    return dict(status='certified', quotes=envelope.quotes, planned_risk_bound=max_risk,
                notional_bound=max_notional, upper_net=cap,
                witness=max(witnesses, key=lambda record: record['stressed_net']))


def measure(archives, config):
    dates = calendar(MONTHS)
    markets = settings(config, stress=True, symbols=SYMBOLS)
    combinations = {label: defaultdict(dict) for _, _, label in WINDOWS}
    for month in MONTHS:
        days = [day for day in dates if day.strftime('%Y%m') == month]
        for symbol in SYMBOLS:
            data = archives.read(symbol, month)
            stats = defaultdict(Envelope)
            for line in raw_session_rows(data, days):
                stamp = line[:18]
                moment = stamp[9:13]
                if not WINDOWS[0][0] <= moment < WINDOWS[-1][1]:
                    continue
                bucket = 0 if moment < WINDOWS[0][1] else 1 if moment < WINDOWS[1][1] else 2
                _, bid, ask, _ = line.strip().split(b',')
                stats[stamp[:8], bucket].observe(stamp, bid, ask)
            for (day, bucket), env in stats.items():
                label = WINDOWS[bucket][2]
                d = date.fromisoformat(day.decode()).isoformat()
                combinations[label][d][symbol] = summarize(
                    symbol, env, markets[symbol], config['account_model']['stop_gap_ticks'])
    final = {}
    for label, observed in combinations.items():
        net = D(0)
        possible = 0
        choices = []
        for day, by_pair in sorted(observed.items()):
            caps = [(entry['upper_net'], pair) for pair, entry in by_pair.items()
                    if entry['status'] == 'certified']
            if caps:
                best, pair = min(caps, key=lambda row: (-row[0], row[1]))
                net += best
                possible += best > 0
                if best > 0:
                    choices.append(dict(day=day, symbol=pair, bound=best))
        final[label] = dict(total_ceiling_usd=net, ceiling_per_week=net * 5 / len(dates),
                            positive_windows=possible, ceiling_252_usd=net * 252 / len(dates),
                            selected_bound_pairs=choices, pair_windows=dict(observed))
    return dict(weekdays=len(dates), windows=final,
                total_disjoint_ceiling_252_usd=sum(r['ceiling_252_usd'] for r in final.values()),
                archive_sha256=dict(archives.hashes))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    args = parser.parse_args()
    config = json.loads((args.work / 'five-year/base.json').read_bytes())
    if D(config['account_model']['starting_equity']) != 5000:
        parser.error("the ceiling is registered only for the $5,000 model")
    print(json.dumps(measure(Archives(args.work), config), default=json_value, indent=2))
