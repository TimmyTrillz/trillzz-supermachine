"""Claude's independent acceptance probes for Codex P0 draft PR #4.

Usage: python3 -I reviews/pr4_probe.py <checkout_dir>
Imports the reviewed modules from <checkout_dir> and prints one line per
checklist item: PASS / FAIL / PARTIAL / N/A, with the observed behaviour.
Synthetic fixtures only. Nothing here touches market data, brokers or orders.
Written independently of Codex's own tests (no Codex test code is reused).
"""
import inspect
import sys
import threading
from dataclasses import replace, fields
from datetime import UTC, datetime, time, timedelta
from decimal import Decimal as D
import hashlib
import tempfile
from pathlib import Path

root = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root))
import risk_offline as ro  # noqa: E402
import research_risk as rr  # noqa: E402
import execution_offline as ex  # noqa: E402
import tick_validation as tv  # noqa: E402

RESULTS = []
NOW = datetime(2026, 11, 19, 12, tzinfo=UTC)
SHA = hashlib.sha256(b'claude probe fixture').hexdigest()


def record(item, status, note):
    RESULTS.append((item, status, note))


def outcome(fn):
    try:
        return ('ok', fn())
    except ValueError as e:
        return ('ValueError', str(e))
    except Exception as e:  # noqa: BLE001
        return (type(e).__name__, str(e))


# ---------- legacy guard (risk_offline.evaluate_paper_proposal) ----------
A = ro.PaperAccount('x', 'MT5', 'CHALLENGE', D('5000'), D('5000'), True, True,
                    D('200'), D('0'), D('0'), D('0'))
O = ro.PaperOrder('unique-example', 'AUDUSD', D('900'), D('10'), D('1'), True, D('0.2'),
                  True, True, True)


def legacy(a=A, o=O):
    kind, val = outcome(lambda: ro.evaluate_paper_proposal(a, o))
    if kind != 'ok':
        return f'raised {kind}'
    return 'BLOCK' if not val.passes_offline_guard else 'PASS-THROUGH'


def legacy_check(item, expect_block, a=A, o=O, note=''):
    got = legacy(a, o)
    ok = (got == 'BLOCK') if expect_block else (got == 'PASS-THROUGH')
    record(item, 'PASS' if ok else 'FAIL', f'{note} -> {got}')


legacy_check('L0 baseline valid proposal passes', False)
legacy_check('L-RT1 NaN account size', True, a=replace(A, size_usd=D('NaN')))
legacy_check('L-RT2 NaN quote age', True, o=replace(O, quote_age_seconds=D('NaN')))
legacy_check('L-RT3 float stop', True, o=replace(O, stop_loss_usd=10.0))
legacy_check('L-RT4 $10k account at $9,250', True,
             a=replace(A, size_usd=D('10000'), equity_usd=D('9250'), firm_daily_remaining_usd=D('400')))
legacy_check('L-RT5a size $1', True, a=replace(A, size_usd=D('1')))
legacy_check('L-RT5b size $50,000', True, a=replace(A, size_usd=D('50000')))
F = replace(A, stage='FUNDED', active_funded_strategy_ids=('unique-example',))
legacy_check('L-RT6a trailing space ID', True, a=F, o=replace(O, strategy_id='unique-example '))
legacy_check('L-RT6b upper-case ID', True, a=F, o=replace(O, strategy_id='UNIQUE-EXAMPLE'))
legacy_check('L-RT6c full-width Unicode ID', True, a=F, o=replace(O, strategy_id='ｕｎｉｑｕｅ-ｅｘａｍｐｌｅ'))
# $5k limits unchanged: floor boundary at exactly $4,850 must behave as the original
legacy_check('L-5k floor boundary equity 4861, worst 11 (=4850) allowed', False,
             a=replace(A, equity_usd=D('4861')), o=replace(O, stop_loss_usd=D('10')))
legacy_check('L-5k floor boundary equity 4860.99 blocked', True,
             a=replace(A, equity_usd=D('4860.99')), o=replace(O, stop_loss_usd=D('10')))
legacy_check('L-cap $12.50 per trade unchanged (12.51 blocked)', True,
             o=replace(O, stop_loss_usd=D('11.51')))
legacy_check('L-cap $1,000 notional unchanged (1000.01 blocked)', True,
             o=replace(O, gross_notional_usd=D('1000.01')))
legacy_check('L-cap $50 daily unchanged (39.01 + 11 blocked)', True,
             a=replace(A, cumulative_internal_day_loss_usd=D('39.01')))

# ---------- reservation engine (research_risk.reserve) ----------
snap_fields = {f.name for f in fields(rr.Snapshot)}
HAS_SIZE = 'account_size' in snap_fields
kw = dict(account_size=D('5000'), floating_losses=D('0')) if HAS_SIZE else {}
S = rr.Snapshot(NOW, D('5000'), D('5000'), D('0'), D('200'), D('100'), True,
                NOW.replace(hour=0), **kw)
P = rr.Reservation('one', ex.Size(D('.01'), D('10'), D('500'), D('10')))
RESERVE_PARAMS = inspect.signature(rr.reserve).parameters


def res(s=S, ledger=(), p=P, **extra):
    return outcome(lambda: rr.reserve(s, ledger, p, now=NOW, server_zone='UTC',
                                      permissions_confirmed=True, **extra))


def res_check(item, expect_block, **k):
    kind, _ = res(**k)
    if expect_block:
        st = 'PASS' if kind == 'ValueError' else 'FAIL'
    else:
        st = 'PASS' if kind == 'ok' else 'FAIL'
    record(item, st, f'-> {kind}')


res_check('R0 baseline reservation accepted', False)
res_check('R-RT1 NaN equity', True, s=replace(S, equity=D('NaN')))
res_check('R-RT3 float equity', True, s=replace(S, equity=5000.0))
res_check('B3 string timestamp raises ValueError (not AttributeError)', True,
          s=replace(S, timestamp='2026-11-19T12:00:00Z'))
if HAS_SIZE:
    res_check('R-RT4 $10k account at $9,250', True,
              s=replace(S, account_size=D('10000'), day_open_equity=D('9250'), equity=D('9250'),
                        provider_remaining=D('400')))
    res_check('R-RT5a account size $1', True, s=replace(S, account_size=D('1')))
    res_check('R-RT5b account size missing', True, s=replace(S, account_size=None))
    res_check('R-floating losses missing blocks', True, s=replace(S, floating_losses=None))
else:
    record('R-RT4 $10k account at $9,250', 'FAIL', 'Snapshot has no account_size field')
    record('R-RT5 account size validation', 'FAIL', 'Snapshot has no account_size field')
res_check('R-RT6a dup ID trailing space', True, ledger=(P,), p=replace(P, proposal_id='one '))
res_check('R-RT6b dup ID upper case', True, ledger=(P,), p=replace(P, proposal_id='ONE'))
res_check('R-RT6c dup ID full-width', True, ledger=(P,), p=replace(P, proposal_id='ＯＮＥ'))
# D3: is a reset time required, or silently defaulted to server midnight?
if 'reset_local_time' in RESERVE_PARAMS:
    default = RESERVE_PARAMS['reset_local_time'].default
    if default is inspect.Parameter.empty:
        record('D3 reset time is a required sourced input (reserve API)', 'PASS', 'no default')
    else:
        record('D3 reset time is a required sourced input (reserve API)', 'PARTIAL',
               f'reserve() defaults reset_local_time={default}; only ReservationStore requires evidence hash')
else:
    record('D3 reset time is a required sourced input (reserve API)', 'FAIL',
           'hard-wired to server midnight; no parameter')

# ---------- execution ----------
contract_args = list(map(D, ['100000', '.0001', '.01', '.01', '1', '1', '1', '1', '1000']))
kind, _ = outcome(lambda: ex.Contract(*contract_args, 'synthetic'))
record('C4a contract evidence_id "synthetic" rejected', 'PASS' if kind == 'ValueError' else 'FAIL', f'-> {kind}')
kind, _ = outcome(lambda: ex.Contract(*contract_args, SHA))
record('C4b SHA-256-format evidence_id accepted (format only, not provenance)',
       'PARTIAL' if kind == 'ok' else 'FAIL', f'-> {kind}; any 64-hex string passes')
C = ex.Contract(*contract_args, SHA if kind == 'ok' else 'synthetic')
K = ex.Costs(0, D('0'), D('0'))
MP_PARAMS = inspect.signature(ex.market_price).parameters
HAS_CTX = 'context' in MP_PARAMS


def mp(q, ctx_open=True, ctx_time=None):
    if HAS_CTX:
        ctx = ex.FillContext(ctx_time or q.time, ctx_open)
        return outcome(lambda: ex.market_price(q, 'buy', C, K, context=ctx))
    return outcome(lambda: ex.market_price(q, 'buy', C, K))


q0 = ex.Quote(NOW, D('1.1000'), D('1.1000'))
kind, val = mp(q0)
record('C1a zero-spread quote not priced', 'PASS' if kind == 'ValueError' else 'FAIL', f'-> {kind} {val}')
ef_kw = {'context_for': (lambda q: ex.FillContext(q.time, True))} if HAS_CTX else {}
kind, val = outcome(lambda: ex.entry_fill([ex.Quote(NOW + timedelta(seconds=1), D('1.1'), D('1.1'))],
                                          'buy', NOW, timedelta(0), timedelta(seconds=5), C, K, **ef_kw))
record('C1b entry_fill never fills a zero-spread quote',
       'PASS' if (kind == 'ok' and val is None) or kind == 'ValueError' else 'FAIL', f'-> {kind} {val}')
kind, _ = outcome(lambda: ex.Quote(NOW, D('1.1001'), D('1.1000')))
record('C2 crossed quote rejected', 'PASS' if kind == 'ValueError' else 'FAIL', f'-> {kind}')
kind, val = mp(ex.Quote(NOW, D('1.10001'), D('1.10004')))
record('C5 off-grid quote raises', 'PASS' if kind == 'ValueError' else 'FAIL', f'-> {kind} {val}')
q = ex.Quote(NOW, D('1.1000'), D('1.1002'))
if HAS_CTX:
    kind, _ = mp(q, ctx_open=False)
    record('C7 market closed -> no price', 'PASS' if kind == 'ValueError' else 'FAIL', f'-> {kind}')
    kind, _ = mp(q, ctx_open=None)
    record('C7b session status unknown -> no price', 'PASS' if kind == 'ValueError' else 'FAIL', f'-> {kind}')
    kind, _ = mp(q, ctx_time=NOW + timedelta(seconds=3))
    record('C8 quote 3 s old at fill -> no price', 'PASS' if kind == 'ValueError' else 'FAIL', f'-> {kind}')
else:
    for item in ('C7 market closed -> no price', 'C8 stale quote at fill -> no price'):
        record(item, 'FAIL', 'no session/fill-time context in API')
# short gap-through: short stop at 1.1005, quote gaps to ask 1.1020 -> fill at ask (1.1020), not at stop
sp_kw = {'context': ex.FillContext(NOW, True)} if HAS_CTX else {}
kind, val = outcome(lambda: ex.stop_price(ex.Quote(NOW, D('1.1018'), D('1.1020')), 'sell', D('1.1005'), C, K, **sp_kw))
record('C9 short gap-through fills at gapped ask', 'PASS' if (kind, val) == ('ok', D('1.1020')) else 'FAIL',
       f'-> {kind} {val}')

# ---------- validator ----------
with tempfile.TemporaryDirectory() as d:
    p = Path(d) / 'q.csv'
    p.write_text('timestamp,bid,ask\n2026-11-19T12:00:00+00:00,1.1,1.1\n')
    r = tv.audit_ticks(p, source='synthetic', zone_name='UTC', extreme_spread=D('.01'), gap_seconds=60)
    if 'fill_eligible' in r:
        record('C3a all-zero-spread file not fill-eligible', 'PASS' if r['fill_eligible'] is False else 'FAIL',
               f"fill_eligible={r['fill_eligible']}")
    else:
        record('C3a all-zero-spread file not fill-eligible', 'FAIL', 'no fill_eligible field')
    p.write_text('timestamp,bid,ask\n2026-11-19T12:00:00+00:00,1.1,1.1\n2026-11-19T12:00:01+00:00,1.1,1.1001\n')
    r = tv.audit_ticks(p, source='synthetic', zone_name='UTC', extreme_spread=D('.01'), gap_seconds=60)
    record('C3b mostly-zero-spread file: per-row mask exposed by validator',
           'PASS' if any(k for k in r if 'mask' in k) else 'PARTIAL',
           f"file-level fill_eligible={r.get('fill_eligible')}; row filtering only in consumer"
           if 'fill_eligible' in r else 'no field')
    p.write_text('<DATE>\t<TIME>\t<BID>\t<ASK>\t<LAST>\t<VOLUME>\t<FLAGS>\n2026.10.01\t00:00:00.123\t0.68901\t0.68905\t\t\t6\n')
    kind, val = outcome(lambda: tv.audit_ticks(p, source='synthetic', zone_name='UTC',
                                               extreme_spread=D('.01'), gap_seconds=60))
    ok = kind != 'ok' or val.get('structurally_valid') is False
    record('MT5 sparse TSV export fails closed (not silently parsed)', 'PASS' if ok else 'FAIL',
           f"-> {kind} structurally_valid={val.get('structurally_valid') if kind == 'ok' else '-'}")

# ---------- atomic store (if present) ----------
try:
    import reservation_store as rs
except ImportError:
    rs = None
if rs is None:
    record('D1 atomic concurrent reservation', 'FAIL', 'no persistence layer; caller-owned tuple')
else:
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / 'ledger.db'
        rs.ReservationStore.initialize(path, 'acct')
        obs = rs.Reconciliation('acct', 0, S, (), True, True, True, SHA, time(0))
        out = []

        def worker(pid):
            store = rs.ReservationStore(path, 'acct')
            prop = rr.Reservation(pid, ex.Size(D('.01'), D('10'), D('500'), D('10')))
            out.append(outcome(lambda: store.apply(obs, now=NOW, server_zone='UTC',
                                                   permissions_confirmed=True, proposal=prop)))
        ts = [threading.Thread(target=worker, args=(f'p{i}',)) for i in range(2)]
        [t.start() for t in ts]
        [t.join() for t in ts]
        kinds = sorted(k for k, _ in out)
        record('D1 two concurrent writers on same revision: exactly one succeeds',
               'PASS' if kinds == ['ValueError', 'ok'] else 'FAIL', f'-> {kinds}')
        store = rs.ReservationStore(path, 'acct')
        stale = rs.Reconciliation('acct', 1, S, (), True, True, True, SHA, time(0))
        kind, _ = outcome(lambda: store.apply(stale, now=NOW, server_zone='UTC', permissions_confirmed=True))
        record('D2 pending reservation without reconciled outcome blocks', 'PASS' if kind == 'ValueError' else 'FAIL',
               f'-> {kind}')
        bad = rs.Reconciliation('acct', 1, S, (), True, True, True, 'not-a-hash', time(0))
        kind, _ = outcome(lambda: store.apply(bad, now=NOW, server_zone='UTC', permissions_confirmed=True))
        record('D3b store requires reset-evidence digest', 'PASS' if kind == 'ValueError' else 'FAIL', f'-> {kind}')

w = max(len(r[0]) for r in RESULTS)
for item, st, note in RESULTS:
    print(f'{st:<8} {item:<{w}}  {note}')
counts = {s: sum(1 for r in RESULTS if r[1] == s) for s in ('PASS', 'PARTIAL', 'FAIL')}
print(f'SUMMARY {counts}')
