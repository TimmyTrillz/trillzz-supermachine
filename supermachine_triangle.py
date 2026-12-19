"""Replay the frozen direct CAD/JPY cross-rate signal on separate development dates."""
import argparse
from datetime import UTC, datetime, time, timedelta
import json
from pathlib import Path
import re

from backtest_offline import json_value
from execution_offline import D
from supermachine_cost_window import attribute
from supermachine_intraday import calendar, replay_plans, stamp_at
from supermachine_portfolio import Archives, quote_rows


DEV = ('202203', '202204')
PAIRS = ('USDCAD', 'USDJPY')
DIRECT = 'CADJPY'
NAME = 'direct-cross'
SHORT = timedelta(seconds=2)
THRESHOLD = D('.0002')


def clocks(days):
    return tuple(datetime.combine(day, time(hour, 10), UTC) for day in days for hour in range(10, 15))


def marks(data, cuts):
    wanted = {stamp_at(cut - SHORT)[:13]: cut for cut in cuts}
    prefixes = b'|'.join(sorted({key[-4:] for key in wanted}))
    result = {}
    for stamp, bid, ask in quote_rows(data, rb'[0-9]{8} (?:' + prefixes + rb')'):
        cut = wanted.get(stamp[:13])
        if cut is None or not stamp_at(cut - SHORT) <= stamp < stamp_at(cut):
            continue
        old = result.get(cut)
        if old is None or stamp >= old[0]:
            result[cut] = stamp, bid, ask
    return result


def audit_marks(data, cuts):
    full = marks(data, cuts)
    prefixes = b'|'.join(sorted({stamp_at(cut - SHORT)[-9:-5] for cut in cuts}))
    sliced = b''.join(row[0] for row in re.finditer(
        rb'(?m)^[0-9]{8} (?:' + prefixes + rb')5[89][0-9]{3},[^\r\n]+\r?\n', data))
    if marks(sliced, cuts) != full:
        raise ValueError("quote truncation changed a cross-rate mark")
    return full


def choose(before, current):
    cadjpy, usdcad, usdjpy = (current[symbol] for symbol in (DIRECT, *PAIRS))
    cad_bid, cad_ask = cadjpy[1:]
    usd_cad_bid, usd_cad_ask = usdcad[1:]
    usd_jpy_bid, usd_jpy_ask = usdjpy[1:]
    markets = {'USDJPY': (cad_bid * usd_cad_bid, cad_ask * usd_cad_ask),
               'USDCAD': (usd_jpy_bid / cad_ask, usd_jpy_ask / cad_bid)}
    accepted, separations = [], []
    for symbol, (indirect_bid, indirect_ask) in markets.items():
        _, bid, ask = current[symbol]
        mid = (bid + ask) / 2
        old = sum(before[symbol][1:]) / 2
        buy = (indirect_bid - ask) / mid
        sell = (bid - indirect_ask) / mid
        separation = max(buy, sell)
        separations.append(separation)
        if separation >= THRESHOLD:
            accepted.append((abs(mid / old - 1), (ask - bid) / mid, symbol,
                             'buy' if buy >= sell else 'sell', bid, ask))
    chosen = min(accepted)[2:] if accepted else None
    return chosen, max(separations)


def candidates(archives):
    days = calendar(DEV)
    plans = []
    scheduled = fresh = 0
    strongest = None
    for month in DEV:
        cuts = clocks(day for day in days if day.strftime('%Y%m') == month)
        earlier = {cut - timedelta(minutes=2) for cut in cuts}
        observations = {symbol: audit_marks(archives.read(symbol, month), {*cuts, *earlier})
                        for symbol in (*PAIRS, DIRECT)}
        for cut in cuts:
            scheduled += 1
            prev = cut - timedelta(minutes=2)
            if not all(cut in values and prev in values for values in observations.values()):
                continue
            fresh += 1
            order, separation = choose({symbol: values[prev] for symbol, values in observations.items()},
                                       {symbol: values[cut] for symbol, values in observations.items()})
            strongest = separation if strongest is None else max(strongest, separation)
            if order:
                plans.append((NAME, cut, cut + timedelta(minutes=45), *order))
    return days, plans, dict(scheduled_decisions=scheduled, synchronized_decisions=fresh,
                             raw_qualifying_decisions=len(plans), largest_separation_fraction=strongest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    args = parser.parse_args()
    config = json.loads((args.work / 'five-year/base.json').read_bytes())
    archives = Archives(args.work)
    for path in (args.work / 'triangle').glob('histdata-cadjpy-*.zip'):
        archives.paths[path.name] = path
    days, plans, observations = candidates(archives)
    report = replay_plans(archives, config, DEV, {NAME: (NAME,)}, days, plans, screen=True,
                          stop_fractions={NAME: D('.004')}, priority=(NAME,), pairs=PAIRS)
    report = attribute(report, config)
    ledger = report['runs'][NAME]['stress']
    ledger['pass_screen'] = ledger['closed_trades'] >= 12 and ledger['measured_net_per_week'] >= D('7.94')
    report['coverage'] = observations
    report['source'] = 'HistData cadence and modeled stressed account costs, not FundedNext'
    print(json.dumps(report, default=json_value, indent=2))
