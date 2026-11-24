"""AUDJPY / USDJPY -> AUDUSD lead screening, prospective DEMO data only.

Cross Bid= AUDJPY Bid / USDJPY Ask; Cross Ask= AUDJPY Ask / USDJPY Bid.
Observed source tick times on one MetaQuotes-Demo server are NOT verified wall
arrival times. This tool produces a delayed-fill CAPACITY DIAGNOSTIC, no orders,
no true triangular arbitrage, and no validated trading expectancy.
"""
import argparse
from bisect import bisect_left
from dataclasses import dataclass
import csv
from decimal import Decimal as D, InvalidOperation
from hashlib import sha256
import json
from pathlib import Path

START_MS = 1795564800000  # 2026-11-25 00:00 as numeric SERVER epoch; UTC NOT verified
END_LIMIT_MS = START_MS + 24 * 3600000  # first authorized one-day pilot
COLS = ['time_ms', 'bid', 'ask', 'bid_update', 'ask_update', 'available']
PAIRS = ('AUDUSD', 'AUDJPY', 'USDJPY')
PIP = D('.0001')
UNITS = D('1000')
COMMISSION = D('.14')
EDGE_PIPS = D('2.0')
MAX_QUOTE_AGE_MS = 250
DECISION_LAG_MS = 1000
MAX_FILL_WAIT_MS = 500
RESPONSE_MS = 60000
COOLDOWN_MS = 300000
SLIP_SIDE_PIPS = (D(0), D(1), D(2))
MAX_BYTES = 250000000


@dataclass(frozen=True)
class Quote:
    time_ms: int
    bid: D
    ask: D
    bid_update: int
    ask_update: int


def digest(path):
    h = sha256()
    with Path(path).open('rb') as f:
        for c in iter(lambda: f.read(1024*1024), b''):
            h.update(c)
    return h.hexdigest()


def load(path):
    path = Path(path)
    if not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError('missing/oversized private source')
    arr = []
    previous = None
    with path.open(newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f, delimiter=';')
        if reader.fieldnames != COLS:
            raise ValueError('tick header mismatch')
        for line, row in enumerate(reader, 2):
            if None in row or any(v is None or not v.strip() for v in row.values()):
                raise ValueError(f'row {line}: malformed field count')
            try:
                if row['time_ms'] != str(int(row['time_ms'])):
                    raise ValueError()
                t = int(row['time_ms'])
                bid, ask = D(row['bid']), D(row['ask'])
                bu, au, available = (int(row[k]) for k in COLS[3:])
            except (InvalidOperation, ValueError, TypeError, KeyError):
                raise ValueError(f'row {line}: malformed numeric data') from None
            if t < START_MS or t >= END_LIMIT_MS:
                raise ValueError(f'row {line}: outside preregistered future server day')
            if previous is not None and t < previous:
                raise ValueError(f'row {line}: backward clock')
            if (not bid.is_finite() or not ask.is_finite() or bid <= 0 or ask <= bid
                    or any(v not in (0, 1) for v in (bu, au, available)) or not available):
                raise ValueError(f'row {line}: invalid/crossed/unavailable quote')
            arr.append(Quote(t, bid, ask, bu, au))
            previous = t
    if not arr:
        raise ValueError('empty original tick tape')
    return arr


def first_after(quotes, times, target):
    i = bisect_left(times, target)
    if i == len(quotes) or quotes[i].time_ms-target > MAX_FILL_WAIT_MS:
        return None
    return quotes[i]


def forward_cost(entry, exit_quote, direction, per_side_slip):
    slip = per_side_slip * PIP
    if direction == 1:
        return ((exit_quote.bid-slip) - (entry.ask+slip))*UNITS-COMMISSION
    return ((entry.bid-slip) - (exit_quote.ask+slip))*UNITS-COMMISSION


def screen(streams):
    if set(streams) != set(PAIRS) or any(not streams[k] for k in PAIRS):
        raise ValueError('all three original pair streams required')
    events = sorted((q.time_ms, pair, index, q)
                    for pair in PAIRS for index, q in enumerate(streams[pair]))
    direct = streams['AUDUSD']
    direct_times = [q.time_ms for q in direct]
    snapshots = {}
    totals = dict(groups=0, ambiguous_timestamp_groups=0,
                  cross_events=0, missing_snapshot=0, old_snapshot=0,
                  insufficient_edge=0, cooldown_skips=0, dislocations=0,
                  missing_fill=0, missing_exit=0, over_notional=0,
                  eligible_delayed_response=0)
    sample = []
    last_accepted = -COOLDOWN_MS
    cursor = 0
    while cursor < len(events):
        t = events[cursor][0]
        group = []
        while cursor < len(events) and events[cursor][0] == t:
            group.append(events[cursor])
            cursor += 1
        totals['groups'] += 1
        for _, pair, _, q in group:
            snapshots[pair] = q
        if len(group) != 1:
            totals['ambiguous_timestamp_groups'] += 1
            continue
        _, pair, _, current = group[0]
        if pair == 'AUDUSD' or not (current.bid_update or current.ask_update):
            continue
        totals['cross_events'] += 1
        if len(snapshots) != 3:
            totals['missing_snapshot'] += 1
            continue
        aj, uj, au = (snapshots[k] for k in ('AUDJPY', 'USDJPY', 'AUDUSD'))
        # Direct quote and other cross leg must strictly precede trigger.
        if not (au.time_ms < t and (uj.time_ms < t if pair == 'AUDJPY' else aj.time_ms < t)):
            totals['missing_snapshot'] += 1
            continue
        if any(t-q.time_ms > MAX_QUOTE_AGE_MS for q in (aj, uj, au)):
            totals['old_snapshot'] += 1
            continue
        implied_bid = aj.bid / uj.ask
        implied_ask = aj.ask / uj.bid
        long_edge = (implied_bid-au.ask)/PIP
        short_edge = (au.bid-implied_ask)/PIP
        if max(long_edge, short_edge) < EDGE_PIPS:
            totals['insufficient_edge'] += 1
            continue
        if t-last_accepted < COOLDOWN_MS:
            totals['cooldown_skips'] += 1
            continue
        direction = 1 if long_edge >= short_edge else -1
        totals['dislocations'] += 1
        # Only accept quote AFTER the predeclared latency, never signal-time
        # direct price. This is assumed delay, NOT measured message latency.
        entry = first_after(direct, direct_times, t+DECISION_LAG_MS)
        if entry is None:
            totals['missing_fill'] += 1
            continue
        exit_quote = first_after(direct, direct_times, entry.time_ms+RESPONSE_MS)
        if exit_quote is None:
            totals['missing_exit'] += 1
            continue
        if entry.ask*UNITS > D('1000'):
            totals['over_notional'] += 1
            continue
        last_accepted = t
        totals['eligible_delayed_response'] += 1
        sample.append({
            'trigger_ms':t, 'direction':direction,
            'quote_age_audusd_ms':t-au.time_ms,
            'quote_age_audjpy_ms':t-aj.time_ms,
            'quote_age_usdjpy_ms':t-uj.time_ms,
            'implied_bid':str(implied_bid), 'implied_ask':str(implied_ask),
            'direct_bid':str(au.bid), 'direct_ask':str(au.ask),
            'cross_edge_pips':str(max(long_edge, short_edge)),
            'delayed_entry_ms':entry.time_ms, 'exit_ms':exit_quote.time_ms,
            'net_usd_by_slippage':{
                str(slip):str(forward_cost(entry,exit_quote,direction,slip))
                for slip in SLIP_SIDE_PIPS},
            'not_actual_trading_or_risk_governed':True,
        })
    return {
        'status':'CAPACITY_ONLY_NO_ALPHA_OR_TRADE',
        'source_clock_to_utc_independently_verified':False,
        'actual_live_quote_arrival_latency_verified':False,
        'synthetic_fill_delay_ms':DECISION_LAG_MS,
        'fixed_response_from_delayed_entry_ms':RESPONSE_MS,
        'historical_stop_path_or_funded_daily_risk_simulated':False,
        'spread_and_001lot_commission_included':True,
        'max_qualifying_cross_edge_pips':str(max((D(x['cross_edge_pips']) for x in sample),default=D(0))),
        'total_candidates':totals,
        'candidate_events':sample,
        'independent_day_count':1,
        'no_positive_expectancy_inference':True,
    }


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for p in PAIRS:
        ap.add_argument('--'+p.lower(),required=True,type=Path)
        ap.add_argument('--'+p.lower()+'-sha256',required=True)
    a=ap.parse_args()
    streams={}
    hashes={}
    for pair in PAIRS:
        path=getattr(a,pair.lower())
        expected=getattr(a,pair.lower()+'_sha256').lower()
        actual=digest(path)
        if actual!=expected:
            raise SystemExit(f'{pair}: source SHA-256 differs')
        hashes[pair]=actual
        streams[pair]=load(path)
    out=screen(streams)
    out['source_sha256']=hashes
    out['original_rows']={k:len(v) for k,v in streams.items()}
    print(json.dumps(out,indent=2))


if __name__=='__main__':
    main()
