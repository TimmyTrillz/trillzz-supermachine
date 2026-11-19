"""Audit preserved scenario ledgers without retuning or rerunning signals."""
from collections import Counter
from datetime import date
from decimal import Decimal as D
from hashlib import sha256
import json
from pathlib import Path

from research.loss_accounting import LossAccount, loss_flags


LEDGERS = Path(__file__).resolve().parents[1] / 'evidence' / 'audusd-d1-results.json'
FOCUS = {'2020-03-13', '2020-03-19', '2020-06-02'}


def audit(raw):
    original = json.loads(raw)
    result = {}
    for name, scenario in original['scenarios'].items():
        equity = D(5000)
        gross_by_day = Counter()
        flags = Counter()
        first_halt = None
        later_count = 0
        focus = []
        governed = LossAccount()
        governed_rows = 0
        for row in scenario['ledger']:
            day = row['session']
            pnl, reserve = D(row['pnl_usd']), D(row['reserved_usd'])
            if not governed.halted:
                # The frozen generator already passed the notional check. The ledger
                # exposes no price, so replay consumes the maximum allowed notional.
                settlement_day = date.fromisoformat(day)
                governed.admit(settlement_day, reserve, D(1000))
                governed.settle(pnl, settlement_day)
                governed_rows += 1
            cap = min(D('12.50'), equity * D('.0025'))
            loss = max(D(0), -pnl)
            gross_by_day[day] += loss
            equity += pnl
            if equity != D(row['equity_usd']):
                raise ValueError('original ledger equity does not reconcile')
            breaches = loss_flags(loss, reserve, cap, gross_by_day[day], equity)
            if first_halt is not None:
                later_count += 1
            elif breaches:
                first_halt = day
            flags.update(breaches)
            if day in FOCUS and name.startswith('shock_fade'):
                focus.append(dict(day=day, loss=loss, reserve=reserve, cap=cap,
                                  over_reserve=max(D(0), loss-reserve), flags=breaches))
        if equity - 5000 != D(scenario['metrics']['net_usd']):
            raise ValueError('scenario P/L does not reconcile')
        result[name] = dict(first_halt=first_halt, later_historical_rows=later_count,
                            counts=dict(flags), focus=focus, governed_rows=governed_rows,
                            governed_end_equity=governed.equity, governed_halted=governed.halted)
    return dict(source_sha256=sha256(raw).hexdigest(), scenarios=result)


if __name__ == '__main__':
    print(json.dumps(audit(LEDGERS.read_bytes()), indent=2, default=str, sort_keys=True))
