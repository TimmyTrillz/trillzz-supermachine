"""Screen the registered Tokyo settlement calendar before building a replay."""
import argparse
from datetime import UTC, date, datetime, time, timedelta
import json
from pathlib import Path

from backtest_offline import json_value
from supermachine_equity_handoff import FX, inventory_from_marks
from supermachine_intraday import calendar, stamp_at
from supermachine_oil_impulse import observed_cuts
from supermachine_portfolio import Archives


DEV = ('202204', '202205', '202206')
SETTLEMENT_DAYS = (5, 10, 15, 20, 25, 30)
HOLIDAYS = {date(2022, 4, 29), date(2022, 5, 3), date(2022, 5, 4), date(2022, 5, 5)}


def dates_for_fix(days):
    sessions = [day for day in days if day not in HOLIDAYS]
    ends = {day.strftime('%Y%m'): day for day in sessions}
    return [day for day in sessions if day.day in SETTLEMENT_DAYS or day == ends[day.strftime('%Y%m')]]


def marks(archives, months=DEV):
    days = calendar(months)
    schedule = dates_for_fix(days)
    cuts = {datetime.combine(day, time(0, 20), UTC) for day in schedule}
    chosen = {}
    for month in months:
        observed = {cut for cut in cuts if stamp_at(cut - timedelta(minutes=1))[:6].decode() == month}
        if not observed:
            continue
        quotes = observed_cuts(archives.read(FX, month), observed)
        for cut, (stamp, bid, ask) in quotes.items():
            day = cut.date()
            chosen[day] = dict(side='buy', cut=cut, end=datetime.combine(day, time(0, 56), UTC),
                               bid=bid, ask=ask, source_quote_stamp=stamp.decode())
    return days, schedule, chosen


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    args = parser.parse_args()
    cfg = json.loads((args.work / 'five-year/base.json').read_bytes())
    archive = Archives(args.work)
    days, schedule, candidates = marks(archive)
    report = inventory_from_marks(archive, cfg, DEV, days, candidates, persistent_exit=True)
    report.update(scheduled_settlement_dates=[day.isoformat() for day in schedule],
                  source='HistData USD/JPY; illustrative stressed costs and volume grid')
    print(json.dumps(report, default=json_value, indent=2))
