"""Record prospective evidence and align observed quotes without pricing a strategy."""
import argparse
import csv
from datetime import UTC, datetime
from decimal import Decimal as D
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re


def timestamp(text):
    result = datetime.fromisoformat(text)
    if result.utcoffset() is None:
        raise ValueError('timestamp requires a UTC offset')
    return result.astimezone(UTC)


def capture(root, event, kind, raw, *, source, scheduled, unit, value, now):
    """Archive the bytes as observed locally; source authenticity is a separate review."""
    if not re.fullmatch(r'[a-zA-Z0-9_-]{1,100}', event) or kind not in ('forecast', 'actual'):
        raise ValueError('invalid event or capture kind')
    if not raw or not source.strip() or not unit.strip() or not value.is_finite():
        raise ValueError('source bytes, explicit units and finite observed value required')
    root = Path(root)
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    if scheduled.utcoffset() is None or now.utcoffset() is None:
        raise ValueError('scheduled and capture times require offsets')
    forecast = root / f'{event}-forecast.json'
    if kind == 'forecast' and now >= scheduled:
        raise ValueError('forecast capture is not before the scheduled release')
    if kind == 'actual':
        prior = read_capture(forecast)
        if (prior['kind'] != 'forecast' or prior['event'] != event
                or now < scheduled or timestamp(prior['observed_utc']) >= now
                or timestamp(prior['scheduled_utc']) != scheduled or prior['unit'] != unit):
            raise ValueError('actual is inconsistent with prior prospective capture')
    digest = sha256(raw).hexdigest()
    blob = root / f'{digest}.bin'
    try:
        with blob.open('xb') as out:
            out.write(raw)
            out.flush()
            os.fsync(out.fileno())
    except FileExistsError:
        if blob.read_bytes() != raw:
            raise ValueError('stored source bytes are corrupt') from None
    record = dict(event=event, kind=kind, source=source, unit=unit, value=str(value),
                  scheduled_utc=scheduled.astimezone(UTC).isoformat(),
                  observed_utc=now.astimezone(UTC).isoformat(), sha256=digest,
                  attestation='local receipt only; external publication and data rights unverified')
    path = root / f'{event}-{kind}.json'
    with path.open('x', encoding='utf-8') as out:
        json.dump(record, out, sort_keys=True, indent=2)
        out.write('\n')
        out.flush()
        os.fsync(out.fileno())
    return record


def read_capture(path):
    path = Path(path)
    record = json.loads(path.read_bytes())
    digest = record['sha256']
    if not re.fullmatch(r'[0-9a-f]{64}', digest):
        raise ValueError('invalid source checksum')
    if sha256((path.parent / f'{digest}.bin').read_bytes()).hexdigest() != digest:
        raise ValueError('stored source checksum mismatch')
    return record


def first_quote(rows, *, symbol, earliest, latest):
    """Find the first fresh observed quote in a bounded receipt-time window."""
    selected = None
    last = (0, 0, 0, 0)
    bid_updated = ask_updated = None
    prior_bid = prior_ask = None
    for row in rows:
        sequence, receive, monotonic = map(int, (row['sequence'], row['received_utc_s'],
                                                row['monotonic_ms']))
        source_ms = int(row['source_time_ms'])
        if (sequence != last[0] + 1 or receive <= 0 or receive < last[1]
                or monotonic < last[2] or source_ms <= 0 or source_ms < last[3]
                or (last[0] and abs((receive-last[1])*1000 - (monotonic-last[2])) > 2000)):
            raise ValueError('quote tape sequence or receipt clock invalid')
        repeated = source_ms == last[3]
        last = sequence, receive, monotonic, source_ms
        if row['symbol'] != symbol:
            raise ValueError('quote tape symbol mismatch')
        bid, ask = D(row['bid']), D(row['ask'])
        if not bid.is_finite() or not ask.is_finite() or not ask > bid > 0:
            bid_updated = ask_updated = None
            continue
        if row['bid_updated'] == '1' and (not repeated or bid != prior_bid):
            bid_updated = monotonic
        if row['ask_updated'] == '1' and (not repeated or ask != prior_ask):
            ask_updated = monotonic
        prior_bid, prior_ask = bid, ask
        fresh = (bid_updated is not None and ask_updated is not None
                 and monotonic - min(bid_updated, ask_updated) <= 2000)
        if selected is None and earliest <= receive <= latest and fresh:
            selected = dict(sequence=sequence, received_utc=datetime.fromtimestamp(
                receive, UTC).isoformat(), spread=str(ask-bid))
    return selected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    record = commands.add_parser('capture')
    for name in ('root', 'event', 'kind', 'source_file', 'source', 'scheduled', 'unit', 'value'):
        record.add_argument(name)
    inspect = commands.add_parser('inspect')
    for name in ('forecast', 'actual', 'quote_csv', 'symbol'):
        inspect.add_argument(name)
    inspect.add_argument('--delay-seconds', type=int, required=True)
    inspect.add_argument('--window-seconds', type=int, required=True)
    args = parser.parse_args()
    if args.command == 'capture':
        result = capture(args.root, args.event, args.kind, Path(args.source_file).read_bytes(),
                         source=args.source, scheduled=timestamp(args.scheduled), unit=args.unit,
                         value=D(args.value), now=datetime.now(UTC))
    else:
        a, b = read_capture(args.forecast), read_capture(args.actual)
        scheduled = timestamp(a['scheduled_utc'])
        if (a['event'] != b['event'] or a['unit'] != b['unit']
                or a['kind'] != 'forecast' or b['kind'] != 'actual'
                or timestamp(b['scheduled_utc']) != scheduled
                or not timestamp(a['observed_utc']) < scheduled <= timestamp(b['observed_utc'])
                or args.delay_seconds <= 0 or not 0 < args.window_seconds <= 3600):
            raise ValueError('invalid prospective pair or window')
        # Tick receipt is whole-second precision. Ceil the lower bound.
        start = math.ceil(timestamp(b['observed_utc']).timestamp() + args.delay_seconds)
        with Path(args.quote_csv).open(newline='', encoding='ascii') as stream:
            quote = first_quote(csv.DictReader(stream, delimiter=';'), symbol=args.symbol,
                                earliest=start, latest=start + args.window_seconds)
        result = dict(event=a['event'], quote=quote,
                      observed_difference=str(D(b['value'])-D(a['value'])),
                      classification='local receipt diagnostic only; require clock, rights and release review')
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
