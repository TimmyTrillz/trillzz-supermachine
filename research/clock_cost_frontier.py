"""Clock-scheduled AUDUSD Bid/Ask cost-capacity preflight, NOT a strategy.

Research-only; it evaluates hindsight-best direction at predetermined times.
An oracle's profit cannot be traded without a predictive signal and is NOT a
mathematical upper bound on arbitrary entries/exits or discretionary stopping.
Source time is MT5 tester epoch, not independently verified UTC.
"""
import argparse
from bisect import bisect_left
import csv
from decimal import Decimal as D, InvalidOperation
from hashlib import sha256
import json
from pathlib import Path

FIELDS = ['time_ms', 'bid', 'ask', 'bid_update', 'ask_update', 'available']
PIP = D('0.0001')
UNITS = D('1000')
MAX_NOTIONAL_USD = D('1000')
FEE_RT_USD = D('0.14')  # FundedNext published Stellar Lite $7/lot/side * 0.01 * 2
HOUR_MS = 3600000
LAG_LIMIT_MS = 60000
ALLOWED_HORIZONS_MIN = (5, 15, 60)
ALLOWED_SLIP_PER_SIDE_PIPS = (D(0), D(1), D(2))
PROSPECTIVE_START_MS = 1795132800000  # 2026-11-20 00:00, presumed MT5 clock


def file_sha256(path):
    h = sha256()
    with Path(path).open('rb') as f:
        for data in iter(lambda: f.read(1048576), b''):
            h.update(data)
    return h.hexdigest()


def load_quotes(path, day_start_ms):
    """Strict single 24-hour window; retain duplicates and source order."""
    if day_start_ms < PROSPECTIVE_START_MS or day_start_ms % HOUR_MS:
        raise ValueError('start must be an authorised full server-clock hour')
    end = day_start_ms + 24*HOUR_MS
    quotes, prior = [], None
    with Path(path).open(newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f, delimiter=';')
        if reader.fieldnames != FIELDS:
            raise ValueError('unexpected tick schema')
        for line, row in enumerate(reader, 2):
            if None in row or any(v is None or not v.strip() for v in row.values()):
                raise ValueError(f'row {line}: missing or extra CSV field')
            try:
                if row['time_ms'] != str(int(row['time_ms'])):
                    raise ValueError()
                t = int(row['time_ms'])
                bid, ask = D(row['bid']), D(row['ask'])
                flags = tuple(int(row[k]) for k in FIELDS[3:])
            except (InvalidOperation, TypeError, ValueError, KeyError):
                raise ValueError(f'row {line}: malformed numeric field') from None
            if prior is not None and t < prior:
                raise ValueError(f'row {line}: time reversed')
            if t < day_start_ms or t >= end:
                raise ValueError(f'row {line}: tick outside authorised 24h window')
            if (not bid.is_finite() or not ask.is_finite() or bid <= 0 or ask <= bid
                    or any(flag not in (0,1) for flag in flags) or flags[2] != 1):
                raise ValueError(f'row {line}: unavailable, invalid or crossed quote')
            quotes.append((t, bid, ask))
            prior = t
    if not quotes:
        raise ValueError('no genuine ticks supplied')
    return quotes


def fixed_exit_direction_oracle(entry, exit_quote, side_slip_pips):
    """Hindsight direction returns for holding strictly from entry to exit.

    Long: buy at entry Ask + slip, sell at exit Bid - slip.
    Short: sell at entry Bid - slip, buy at exit Ask + slip.
    Commission is fixed USD roundtrip for one 0.01 AUD lot. No swaps.
    """
    _, ebid, eask = entry
    _, xbid, xask = exit_quote
    slip = side_slip_pips*PIP
    buy = eask+slip
    sell = ebid-slip
    long_net = (xbid-slip-buy)*UNITS-FEE_RT_USD
    short_net = (sell-(xask+slip))*UNITS-FEE_RT_USD
    best = max(long_net, short_net)
    return {'long':long_net, 'short':short_net, 'oracle':max(best,D(0))}


def run(quotes, day_start_ms, *, max_lag_ms=LAG_LIMIT_MS):
    """One scheduled entry/hour, first eligible quote at/after each time.

    No adaptive sampling, no strategy positions or stops; the oracle uses future
    exit Bid/Ask and is hindsight-only. Avoid overlapping trades within a
    specific horizon; no cross-horizon performance aggregation.
    """
    if not 0 < max_lag_ms <= 60000:
        raise ValueError('max lag must be positive and <= 60000ms')
    times = [q[0] for q in quotes]
    if any(a>b for a,b in zip(times,times[1:])):
        raise ValueError('quotes are not in source order')
    end = day_start_ms + 24*HOUR_MS
    result = {'type':'HINDSIGHT_FIXED_EXIT_COST_FRONTIER_NOT_STRATEGY',
              'day_start_server_epoch_ms':day_start_ms,
              'day_end_exclusive_server_epoch_ms':end,
              'source_rows':len(quotes),
              'fee_roundtrip_usd_at_001_lot':str(FEE_RT_USD),
              'units_aud':int(UNITS),
              'max_notional_usd':str(MAX_NOTIONAL_USD),
              'clock_offset_utc_verified':False,
              'actual_venue_costs_verified':False,
              'hindsight_oracle_is_tradeable':False,
              'no_stop_or_daily_drawdown_modeled':True,
              'results':[]}
    for horizon_min in ALLOWED_HORIZONS_MIN:
        for slip in ALLOWED_SLIP_PER_SIDE_PIPS:
            long_total=short_total=oracle_total=D(0)
            eligible=positive_oracle=0
            sample=[]
            omitted={'entry_absent':0,'exit_absent':0,'notional_over_1000':0}
            for h in range(24):
                entry_clock=day_start_ms+h*HOUR_MS
                exit_clock=entry_clock+horizon_min*60000
                if exit_clock>=end:
                    continue
                ei = bisect_left(times,entry_clock)
                xi = bisect_left(times,exit_clock)
                if ei==len(quotes) or times[ei]-entry_clock>max_lag_ms:
                    omitted['entry_absent']+=1
                    continue
                if xi==len(quotes) or times[xi]-exit_clock>max_lag_ms:
                    omitted['exit_absent']+=1
                    continue
                entry,exit_quote=quotes[ei],quotes[xi]
                # USD gross notional at entry; no fractional lot sizing permitted.
                if max(entry[1],entry[2]+slip*PIP)*UNITS>MAX_NOTIONAL_USD:
                    omitted['notional_over_1000']+=1
                    continue
                p=fixed_exit_direction_oracle(entry,exit_quote,slip)
                long_total+=p['long']
                short_total+=p['short']
                oracle_total+=p['oracle']
                eligible+=1
                positive_oracle+=int(p['oracle']>0)
                sample.append({'hour':h,'entry_ms':entry[0],
                               'exit_ms':exit_quote[0],
                               'entry_spread_pips':str((entry[2]-entry[1])/PIP),
                               'long_usd':str(p['long']),
                               'short_usd':str(p['short']),
                               'hindsight_opt_out_oracle_usd':str(p['oracle'])})
            result['results'].append({
                'hold_minutes':horizon_min,
                'slippage_per_side_pips':str(slip),
                'eligible_clock_entries':eligible,
                'omitted':omitted,
                'fixed_long_total_usd':str(long_total),
                'fixed_short_total_usd':str(short_total),
                'perfect_direction_plus_hindsight_opt_out_usd':str(oracle_total),
                'positive_hindsight_opportunities':positive_oracle,
                'events':sample})
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--callbacks', type=Path,required=True)
    p.add_argument('--server-day-start-ms',type=int,required=True)
    p.add_argument('--expected-source-sha256',required=True)
    a=p.parse_args()
    actual=file_sha256(a.callbacks)
    if actual.lower()!=a.expected_source_sha256.lower():
        raise SystemExit('SHA-256 mismatch: not approved original native tick tape')
    data=run(load_quotes(a.callbacks,a.server_day_start_ms),a.server_day_start_ms)
    data['source_sha256']=actual
    print(json.dumps(data,indent=2))


if __name__=='__main__':main()
