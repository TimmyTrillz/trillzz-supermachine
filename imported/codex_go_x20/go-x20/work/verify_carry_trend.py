from collections import Counter
from datetime import date,datetime
from decimal import Decimal
from pathlib import Path
import json,math,statistics

from replay_carry import NEW_YORK, at, digest, weekdays
root=Path(__file__).resolve().parents[1]
out=root/'outputs'
data=json.loads((out/'daily-fx-carry-trend-results.json').read_text())
prior=json.loads((out/'daily-fx-carry-results.json').read_text())
fin=json.loads((out/'daily-fx-carry-verified-swap.json').read_text())
rates={r['date']:r for r in fin['date_requests']}
assert data['spec_sha256']==digest(out/'daily-fx-carry-trend-spec.txt')
assert data['original_results_sha256']==digest(out/'daily-fx-carry-results.json')
assert data['verified_swap_sha256']==digest(out/'daily-fx-carry-verified-swap.json')
for market in (data['2026_tick_provenance'],data['warmup_tick_provenance']):
    for rows in market.values():
        for row in rows:
            assert row['sha256']==digest(root/'work'/'quotes'/row['archive'])
proof=0
for label,filtered in data['trend']['cohorts'].items():
    original=prior['cohorts'][label]
    for d,a in zip(filtered['decisions'],original['decisions'],strict=True):
        assert d['date']==a['date'] and d['funding_date']==a['funding_date']
        assert d['carry_winner']==a['target']
        if not d.get('lookback_closes'):
            assert d['target'] is None
            continue
        last=d['lookback_closes'][-1]
        assert len(d['lookback_closes'])==50
        ds=[x[0] for x in d['lookback_closes']]
        assert ds==sorted(set(ds)) and last[0]<d['date']
        assert last[0]==d['trend_bar_date'] and last[1]==d['last_midclose']
        assert (date.fromisoformat(d['date'])-date.fromisoformat(ds[-1])).days<=4
        assert int(datetime.fromisoformat(d['trend_quote_utc']).timestamp()*1000)<at(date.fromisoformat(d['date']),8,NEW_YORK)
        independent=statistics.fmean(x[1] for x in d['lookback_closes'])
        assert math.isclose(independent,d['sma_50'],abs_tol=1e-12)
        if abs(last[1]-independent)>1e-11:
            expected=a['target'] if a['target'][1]*(last[1]-independent)>0 else None
            assert d['target']==expected
        proof+=1
    for mode, (_,_,_,apply) in data['execution_models'].items():
        trades=filtered['ledger']
        model=filtered['models'][mode]
        amount=Decimal(0)
        for trade in trades:
            leg=trade['models'][mode]
            side='long' if trade['side']>0 else 'short'
            for x in leg['swap_entries']:
                official=rates[x['date']]
                assert x['source_hash']==official['sha256']
                value=Decimal(official['pairs'][trade['symbol']][side+'Charge'])/100
                assert math.isclose(float(value),x['usd_for_position'],abs_tol=1e-12)
                if apply: amount+=value
        assert math.isclose(float(amount),model['financing_usd'],abs_tol=1e-10)
        assert math.isclose(sum(x['models'][mode]['net_usd'] for x in trades),model['net_usd'],abs_tol=1e-10)
    print(label,'filter',Counter(d['trend_filter'] for d in filtered['decisions']),'baseline/filtered swaps',original['models']['stress']['financing_usd'],filtered['models']['stress']['financing_usd'],'unfilled',filtered['missed_intents'])
print('Checked',proof,'causal SMA decisions, verified the source hashes, and reconciled all financing and trade totals.')
print('Totals',data['trend']['full'])

