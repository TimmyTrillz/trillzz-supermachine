import test from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, mkdtempSync, readFileSync, writeFileSync, unlinkSync, rmdirSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { brokerClock, reconstructDay } from './account.mjs';
import { Reservations } from './reservations.mjs';
import { auditTicks, auditMt5Journal } from './quality.mjs';
import { replay } from './replay.mjs';
import { stellarLite } from './fundednext.mjs';
import { parseMt5Deals, compareLedgers } from './parity.mjs';

const ms = (value) => Date.parse(value + 'Z');
const start = ms('2025-03-27T00:00:00');
const until = ms('2025-04-03T00:00:00');
const utc = { fromMs: start, untilMs: until, offsets: [{ fromMs: start, minutes: 0 }] };
const clock = brokerClock(utc);
const day0 = ms('2025-03-29T00:00:00');
const reset = day0 + 86400000;
const t = day0 + 1000;
const dst = { ...utc, offsets: [{ fromMs: start, minutes: 120 }, { fromMs: reset + 3600000, minutes: 180 }] };
const deal = (id, timeMs, fields) => ({ id, timeMs, kind: 'trade', ...fields });
const snapshot = { timeMs: reset + 1000, balanceCents: 500250, floatingCents: -600, equityCents: 499650 };
const history = { completeFromMs: reset - 5000, completeThroughMs: snapshot.timeMs, asOfMs: snapshot.timeMs, deals: [
  deal('yesterday', reset - 1, { profitCents: 700 }),
  deal('midnight', reset, { profitCents: -700, commissionCents: -25, swapCents: -100, feeCents: -5 }),
  { id: 'cash', kind: 'cash', timeMs: reset + 1, cashCents: 80 },
  deal('gain', reset + 2, { profitCents: 1000 }),
], checkpoint: { fromMs: reset - 5000, balanceBeforeCents: 499300 } };

test('broker day includes DST spring transition and configurable reset offset', () => {
  const interval = brokerClock(dst).dayAt(reset + 7200000);
  assert.equal(interval.key, '2025-03-30');
  assert.equal(interval.fromMs, reset - 7200000);
  assert.equal(interval.untilMs - interval.fromMs, 23 * 3600000);
  const midday = brokerClock({ ...utc, resetMinute: 720 });
  assert.equal(midday.dayAt(day0 + 1000).key, '2025-03-28');
});

test('broker day is 25 hours on autumn transition and wall-time ambiguity is rejected', () => {
  const fromMs = ms('2025-10-24T00:00:00');
  const transition = ms('2025-10-26T01:00:00');
  const c = brokerClock({ fromMs, untilMs: ms('2025-10-30T00:00:00'),
    offsets: [{ fromMs, minutes: 180 }, { fromMs: transition, minutes: 120 }] });
  const d = c.dayAt(transition);
  assert.equal(d.untilMs - d.fromMs, 25 * 3600000);
  assert.throws(() => c.utcFromWallMs(ms('2025-10-26T03:30:00')), /Ambiguous/);
  assert.equal(c.utcFromWallMs(ms('2025-10-26T04:30:00')), ms('2025-10-26T02:30:00'));
});

test('history reconstructs opening balance, fees, cash and floating equity at midnight', () => {
  const d = reconstructDay(clock, snapshot, history);
  assert.equal(d.openingBalanceCents, 500000);
  assert.equal(d.realizedCents, 170);
  assert.equal(d.cashCents, 80);
  assert.equal(d.dailyNetCents, -430);
  assert.equal(d.equityCents, 499650);
});

test('duplicate deals deduplicate and conflicting snapshots fail closed', () => {
  assert.deepEqual(reconstructDay(clock, snapshot, { ...history, deals: [...history.deals, history.deals[1]] }),
    reconstructDay(clock, snapshot, history));
  const conflict = { ...history.deals[1], commissionCents: -30 };
  assert.throws(() => reconstructDay(clock, snapshot, { ...history, deals: [...history.deals, conflict] }), /Conflicting/);
  assert.throws(() => reconstructDay(clock, snapshot, { ...history, completeFromMs: reset + 1 }), /does not cover/);
  assert.throws(() => reconstructDay(clock, { ...snapshot, equityCents: 1 }, history), /equity/);
  assert.throws(() => reconstructDay(clock, snapshot, { ...history, checkpoint: { ...history.checkpoint, balanceBeforeCents: 0 } }), /checkpoint/);
  assert.throws(() => clock.dayAt(start + 50), /complete broker day/);
});

function fixtureStore(context) {
  const dir = mkdtempSync(join(tmpdir(), 'tj-risk-test-'));
  const file = join(dir, 'ledger.json');
  context.after(() => {
    for (const p of [file, file + '.lock']) if (existsSync(p)) unlinkSync(p);
    rmdirSync(dir);
  });
  const store = new Reservations(file, 'test-01');
  store.initializeEmpty();
  return { file, store };
}

const reconcile = (store, at = 1000, records = []) =>
  store.reconcile({ account: 'test-01', connected: true, complete: true, throughMs: at, records });
const reserve = (store, id = 'intent-1', overrides = {}) => store.reserve({ id, group: 'USD',
  riskCents: 400, nowMs: 1100, portfolioCapCents: 900, groupCapCents: 700, headroomCents: 1000,
  maxSnapshotAgeMs: 500, ...overrides });

test('restart fences admission and blocks duplicates even after final release', (context) => {
  const { file, store } = fixtureStore(context);
  reconcile(store);
  reserve(store);
  store.markSubmissionUncertain('intent-1', 1150, 500);
  const restart = new Reservations(file, 'test-01');
  assert.equal(restart.inspect().intents[0].phase, 'uncertain');
  assert.throws(() => reserve(restart, 'new'), /Reconciliation/);
  assert.throws(() => reconcile(restart, 1160, [{ id: 'intent-1', status: 'never-seen' }]), /uncertain/);
  reconcile(restart, 1170, [{ id: 'intent-1', status: 'active', riskCents: 500 }]);
  assert.equal(restart.inspect().intents[0].riskCents, 500);
  reconcile(restart, 1180, [{ id: 'intent-1', status: 'final' }]);
  assert.equal(restart.inspect().intents[0].phase, 'released');
  assert.throws(() => reserve(restart, 'intent-1', { nowMs: 1190 }), /Duplicate/);
});

test('a separate process leaves a durable uncertain reservation for restart recovery', (context) => {
  const { file, store } = fixtureStore(context);
  const module = new URL('./reservations.mjs', import.meta.url).href;
  const child = spawnSync(process.execPath, ['--input-type=module', '-e', `
    import { Reservations } from ${JSON.stringify(module)};
    const ledger = new Reservations(process.argv[1], 'test-01');
    ledger.reconcile({ account: 'test-01', connected: true, complete: true, throughMs: 1000, records: [] });
    ledger.reserve({ id: 'child', group: 'USD', riskCents: 400, nowMs: 1100, portfolioCapCents: 900,
      groupCapCents: 700, headroomCents: 1000, maxSnapshotAgeMs: 500 });
    ledger.markSubmissionUncertain('child', 1150, 500);
  `, file], { encoding: 'utf8' });
  assert.equal(child.status, 0, child.stderr);
  assert.equal(store.inspect().intents[0].phase, 'uncertain');
  assert.throws(() => reserve(store), /Reconciliation/);
  reconcile(store, 1200, [{ id: 'child', status: 'active', riskCents: 600 }]);
  assert.equal(store.inspect().intents[0].riskCents, 600);
});

test('correlated and total caps, unknown exposure and stale snapshots fail closed', (context) => {
  const { store } = fixtureStore(context);
  reconcile(store);
  reserve(store);
  assert.throws(() => reserve(store, 'correlated'), /budget/);
  reconcile(store, 1200, [{ id: 'intent-1', status: 'active', riskCents: 600 }]);
  assert.throws(() => reserve(store, 'other', { nowMs: 1200, group: 'EUR' }), /budget/);
  assert.throws(() => reconcile(store, 1300, [
    { id: 'intent-1', status: 'active', riskCents: 600 }, { id: 'unknown', status: 'active', riskCents: 20 },
  ]), /Unmapped/);
  reconcile(store, 1400, [{ id: 'intent-1', status: 'active', riskCents: 600 }]);
  assert.throws(() => reserve(store, 'late', { nowMs: 2000 }), /Reconciliation/);
  reconcile(store, 2100, [{ id: 'intent-1', status: 'active', riskCents: 600 }]);
  store.disconnect();
  assert.throws(() => reserve(store, 'offline', { nowMs: 2200 }), /Reconciliation/);
});

test('corruption, stale lock, wrong account, and competing revisions fail closed', (context) => {
  const { file, store } = fixtureStore(context);
  reconcile(store);
  const other = new Reservations(file, 'test-01');
  reconcile(other);
  assert.throws(() => reserve(store), /Reconciliation/);
  assert.throws(() => new Reservations(file, 'wrong').inspect(), /mismatch/);
  writeFileSync(file + '.lock', 'stale', { flag: 'wx' });
  assert.throws(() => other.inspect(), /EEXIST/);
  assert.equal(readFileSync(file + '.lock', 'utf8'), 'stale');
  unlinkSync(file + '.lock');
  const prior = JSON.parse(readFileSync(file, 'utf8'));
  writeFileSync(file, JSON.stringify({ ...prior, payload: prior.payload.replace('test-01', 'test-02') }));
  assert.throws(() => other.inspect(), /checksum/);
  assert.throws(() => other.initializeEmpty(), /checksum/);
  writeFileSync(file, '{"payload":');
  assert.throws(() => other.inspect(), SyntaxError);
});

test('only a positively absent unsent reservation may be released without a broker final record', (context) => {
  const { store } = fixtureStore(context);
  reconcile(store);
  reserve(store);
  assert.throws(() => reconcile(store, 1050, [{ id: 'intent-1', status: 'never-seen' }]), /Unresolved/);
  reconcile(store, 1200, [{ id: 'intent-1', status: 'never-seen' }]);
  assert.equal(store.inspect().intents[0].phase, 'released');
});

const q = (timeMs, bid, ask, origin = 'observed') => ({ timeMs, bid, ask, origin });
const basics = { clock: utc, initialBalanceCents: 500000, pointValueNumerator: 1, pointValueDenominator: 1,
  commissionPerUnitCents: 5, slippagePoints: 2, maxSpreadPoints: 25, maxQuoteAgeMs: 1000,
  dailyLossCents: 20000, maximumLossCents: 40000, swapPerUnitCents: { buy: -3, sell: 1 } };
const order = (type, timeMs, id, props = {}) => ({ type, timeMs, id, ...props });
const open = (timeMs, id, side, stop) => order('open', timeMs, id, { side, stop, units: 1 });

test('long and short use opposite liquidation sides and pay spread, slippage and both commissions', () => {
  const ticks = [q(t, 1000, 1004), q(t + 1000, 1020, 1025), q(t + 1800, 990, 994)];
  const commands = [open(t, 'long', 'buy', 950), order('close', t + 1000, 'long'),
    open(t + 1000, 'short', 'sell', 1050), order('close', t + 1800, 'short')];
  const r = replay({ ticks, commands, config: basics, provenanceVerified: true });
  assert.deepEqual(r.fills.map((fill) => fill.pricePoints), [1006, 1018, 1018, 996]);
  assert.deepEqual(r.fills.map((fill) => fill.profitCents), [0, 12, 0, 22]);
  assert.equal(r.final.balanceCents, 500014);
  assert.equal(r.peakEquityCents, 500021);
  assert.equal(r.maxDrawdownCents, 19);
  assert.equal(r.openPositions, 0);
});

test('a stop gaps through its price and fills on the first executable quote', () => {
  const ticks = [q(t, 1000, 1004), q(t + 1000, 910, 930)];
  const r = replay({ ticks, commands: [open(t, 'gap', 'buy', 975)], config: basics });
  assert.equal(r.fills[1].pricePoints, 908);
  assert.equal(r.fills[1].reason, 'stop');
  assert.equal(r.final.balanceCents, 499892);
  assert.equal(r.maxDrawdownCents, 108);
});

test('stale orders are rejected without using the next quote', () => {
  const ticks = [q(t, 1000, 1004), q(t + 5000, 1020, 1025)];
  const r = replay({ ticks, commands: [open(t + 1001, 'future', 'buy', 950)], config: basics });
  assert.equal(r.fills.length, 0);
  assert.equal(r.journal[0].reason, 'quote-unavailable');
});

test('disconnect fences fills and marks until a fresh quote arrives after reconnect', () => {
  const ticks = [q(t, 1000, 1004), q(t + 1000, 800, 810), q(t + 4000, 890, 905)];
  const commands = [open(t, 'recovery', 'buy', 950), order('disconnect', t + 500),
    order('connect', t + 2000), order('close', t + 2100, 'recovery')];
  const r = replay({ ticks, commands, config: basics });
  assert.equal(r.fills[1].timeMs, t + 4000);
  assert.equal(r.fills[1].pricePoints, 888);
  assert.equal(r.journal[2].reason, 'quote-unavailable');
  assert.ok(r.unpricedEvents >= 3);
});

test('rollover carries floating losses across midnight and accrues triple swap', () => {
  const ticks = [q(reset - 1000, 1000, 1004), q(reset, 987, 990), q(reset + 1000, 988, 991)];
  const commands = [open(reset - 1000, 'overnight', 'buy', 900), { type: 'rollover', timeMs: reset, multiplier: 3 }];
  const r = replay({ ticks, commands, config: basics });
  assert.equal(r.days.length, 2);
  assert.equal(r.days[1].openingCents, 499995);
  assert.equal(r.days[1].minimumNetCents, -28);
  assert.equal(r.final.floatingCents, -27);
  assert.equal(r.final.equityCents, 499968);
  assert.equal(r.final.dailyNetCents, -27);
  assert.equal(r.journal[0].swapCents, -9);
});

test('accrued swap is booked on exit and posted swap is not charged twice', () => {
  const ticks = [q(reset - 1000, 1000, 1004), q(reset, 987, 990), q(reset + 1000, 988, 991)];
  const commands = [open(reset - 1000, 'overnight', 'buy', 900), { type: 'rollover', timeMs: reset, multiplier: 3 },
    order('close', reset + 1000, 'overnight')];
  const accrued = replay({ ticks, commands, config: basics });
  const posted = replay({ ticks, commands, config: { ...basics, swapBooking: 'posted' } });
  assert.equal(accrued.fills[1].swapCents, -9);
  assert.equal(posted.fills[1].swapCents, 0);
  assert.equal(accrued.final.balanceCents, 499961);
  assert.equal(accrued.final.balanceCents, posted.final.balanceCents);
});

test('large gap breaches the daily loss and prevents another entry', () => {
  const ticks = [q(t, 100000, 100005), q(t + 900, 70000, 70010)];
  const commands = [open(t, 'first', 'buy', 95000), open(t + 900, 'second', 'buy', 69000)];
  const r = replay({ ticks, commands, config: basics });
  assert.equal(r.breached, true);
  assert.equal(r.fills.length, 2);
  assert.equal(r.journal.at(-1).reason, 'entry-guard');
});

test('raw quote audit detects origin, duplicate timestamps, spread, gaps and crossed quotes', () => {
  const ticks = [q(t, 1000, 1004), q(t, 1000, 1004, 'generated'), q(t + 5000, 1000, 1005)];
  const audit = auditTicks(ticks, { maxGapMs: 1000, provenanceVerified: true });
  assert.equal(audit.kind, 'mixed');
  assert.equal(audit.equalTimestamps, 1);
  assert.equal(audit.unchangedQuotes, 1);
  assert.equal(audit.gaps, 1);
  assert.equal(audit.spreadPoints.max, 5);
  assert.equal(auditTicks(ticks).kind, 'unverified');
  assert.throws(() => auditTicks([q(t, 100, 99)]), /ask/);
  assert.throws(() => auditTicks([q(t + 1, 100, 106), q(t, 100, 106)]), /Unsorted/);
});

test('MT5 real-tick audit needs actual native evidence and flags generated fallback', () => {
  const confirmed = 'EURUSD: testing based on real ticks\nEURUSD: real ticks begin from 2025.03.29 00:00:00\ntest finished';
  assert.equal(auditMt5Journal({ model: 4, journal: confirmed, promisedStartMs: day0 }).kind, 'observed-mode-reported');
  assert.equal(auditMt5Journal({ model: 4, journal: confirmed, promisedStartMs: day0 - 1 }).kind, 'coverage-starts-late');
  assert.equal(auditMt5Journal({ model: 4, journal: confirmed + '\n100 bars with real ticks absent' }).kind, 'fallback-reported');
  assert.equal(auditMt5Journal({ model: 4, journal: 'test finished' }).kind, 'unverified');
  assert.equal(auditMt5Journal({ model: 0, journal: confirmed }).kind, 'generated');
  assert.equal(auditMt5Journal({ model: 3, journal: confirmed }).kind, 'no-ticks');
});

const official = { purchaseOrResetDate: '2026-10-12', phase: 'phase1', initialBalanceCents: 500000,
  eaEntitlement: true, maxLossAddOn: false, payoutOption: 'standard', clockSchedule: dst };
test('Stellar Lite adapter distinguishes cohorts, entitlements, profiles and payout options', () => {
  const account = stellarLite(official);
  assert.equal(account.dailyLossCents, 20000);
  assert.equal(account.absoluteFloorCents, 460000);
  assert.equal(account.phaseTargetCents, 40000);
  assert.equal(account.tradingDays, 2);
  assert.equal(account.payout.unit, 'business-days');
  const legacy = stellarLite({ ...official, purchaseOrResetDate: '2026-10-11', phase: 'phase2', eaEntitlement: false, maxLossAddOn: true });
  assert.equal(legacy.phaseTargetCents, 20000);
  assert.equal(legacy.tradingDays, 5);
  assert.equal(legacy.absoluteFloorCents, 450000);
  assert.equal(legacy.payout.firstCycle, 21);
  assert.equal(legacy.eaEligible, false);
  assert.equal(stellarLite({ ...official, phase: 'funded', payoutOption: 'onDemand' }).fundedMaximumRiskCents, 15000);
  assert.equal(stellarLite({ ...official, payoutOption: 'profitableDays' }).payout.minimumDayCents, 5000);
  assert.throws(() => stellarLite({ ...official, clockSchedule: utc }), /offsets/);
});

test('Stellar Lite uses realized plus floating, at-limit safety and cash-flow review', () => {
  const account = stellarLite(official);
  const x = { balanceCents: 500000, equityCents: 480000, dailyNetCents: -20000, cashCents: 0 };
  assert.equal(account.lossStatus(x).status, 'blocked-at-limit');
  assert.equal(account.lossStatus({ ...x, dailyNetCents: -20001 }).status, 'breached');
  assert.equal(account.lossStatus({ ...x, cashCents: 10 }).status, 'manual-review');
  assert.equal(account.lossStatus({ ...x, cashEvents: 2 }).status, 'manual-review');
  assert.equal(account.lossStatus({ ...x, balanceCents: 459999, dailyNetCents: 0 }).status, 'breached');
});

test('Stellar Lite evaluates the phase gates and funded reward options separately', () => {
  const phase = stellarLite(official);
  const progress = { closedProfitCents: 40000, verifiedTradingDays: 2, recordedProfitCents: 50000, quickStrikeProfitCents: 14999 };
  assert.deepEqual(phase.phaseProgress(progress), { targetMet: true, tradingDaysMet: true, quickStrikeWithinLimit: true });
  assert.equal(phase.phaseProgress({ ...progress, quickStrikeProfitCents: 15000 }).quickStrikeWithinLimit, false);
  const standard = stellarLite({ ...official, phase: 'funded' });
  const cycle = { cycleProfitCents: 1, elapsedDays: 10, elapsedUnit: 'business-days', firstCycle: true };
  assert.equal(standard.rewardProgress(cycle), true);
  assert.throws(() => standard.rewardProgress({ ...cycle, elapsedUnit: 'calendar-days' }), /elapsed unit/);
  assert.equal(stellarLite({ ...official, phase: 'funded', payoutOption: 'profitableDays' })
    .rewardProgress({ cycleProfitCents: 15000, verifiedDayProfitsCents: [5000, 4999, 5100, 5000] }), true);
  const demand = stellarLite({ ...official, phase: 'funded', payoutOption: 'onDemand' });
  assert.equal(demand.rewardProgress({ cycleProfitCents: 10000, bestDayCents: 4000 }), true);
  assert.equal(demand.rewardProgress({ cycleProfitCents: 10000, bestDayCents: 4001 }), false);
});

const table = (rows) => '<table>' + rows.map((row) => '<tr>' + row.map((c) => `<td>${c}</td>`).join('') + '</tr>').join('') + '</table>';
const columns = ['Time', 'Deal', 'Symbol', 'Type', 'Direction', 'Volume', 'Price', 'Order', 'Commission', 'Fee', 'Swap', 'Profit', 'Balance'];
const mt5In = ['2025.03.29 00:00:01', '2', 'XAUUSD', 'buy', 'in', '0.01', '10.06', '1', '-0.05', '', '', '0', '4 999.95'];
const mt5Out = ['2025.03.29 00:00:02', '3', 'XAUUSD', 'sell', 'out', '0.01', '10.18', '2', '-0.05', '', '', '0.12', '5 000.02'];
const mt5Deposit = ['2025.03.29 00:00:00', '1', '', 'balance', '', '', '', '', '0', '0', '0', '5 000.00', '5 000.00'];
const importer = { clock, symbol: 'XAUUSD', priceDigits: 2, volumeDigits: 2 };
test('parity importer normalizes native-shaped HTML and exposes price and cost mismatches', () => {
  const logical = replay({ ticks: [q(t, 1000, 1004), q(t + 1000, 1020, 1025)],
    commands: [open(t, 'design', 'buy', 950), order('close', t + 1000, 'design')], config: basics });
  const native = parseMt5Deals(table([columns, mt5Deposit, mt5In, mt5Out]), importer);
  assert.equal(compareLedgers(logical, native).matched, true);
  const broken = { ...native, fills: native.fills.map((f, index) => index ? { ...f, pricePoints: 1019, commissionCents: -6 } : f) };
  const result = compareLedgers(logical, broken);
  assert.equal(result.matched, false);
  assert.deepEqual(result.differences.map(({ field }) => field), ['pricePoints', 'commissionCents']);
});

test('empty, malformed, ambiguous and unsupported native deal evidence fails', () => {
  assert.throws(() => parseMt5Deals('<p>Not a report</p>', importer), /Deals table/);
  assert.throws(() => parseMt5Deals(table([columns, mt5In, mt5In]), importer), /Duplicate/);
  const unsupported = [...mt5In];
  unsupported[4] = 'in/out';
  assert.throws(() => parseMt5Deals(table([columns, unsupported]), importer), /deal effect/);
  assert.equal(compareLedgers({ fills: [], initialBalanceCents: 500000 },
    parseMt5Deals(table([columns, mt5Deposit]), importer)).matched, false);
});

test('parity CLI accepts a matching UTF-16 MT5-shaped fixture and writes hashed evidence', (context) => {
  const base = mkdtempSync(join(tmpdir(), 'tj-parity-test-'));
  const [cfg, logical, native, output] = ['cfg.json', 'replay.json', 'report.htm', 'parity.json'].map((name) => join(base, name));
  context.after(() => {
    for (const path of [cfg, logical, native, output]) if (existsSync(path)) unlinkSync(path);
    rmdirSync(base);
  });
  const ledger = replay({ ticks: [q(t, 1000, 1004), q(t + 1000, 1020, 1025)],
    commands: [open(t, 'design', 'buy', 950), order('close', t + 1000, 'design')], config: basics });
  writeFileSync(cfg, JSON.stringify({ clock: utc, instrument: { symbol: 'XAUUSD', priceDigits: 2, volumeDigits: 2 } }));
  writeFileSync(logical, JSON.stringify(ledger));
  writeFileSync(native, '\uFEFF' + table([columns, mt5Deposit, mt5In, mt5Out]), 'utf16le');
  const cli = fileURLToPath(new URL('./run.mjs', import.meta.url));
  const result = spawnSync(process.execPath, [cli, 'compare', cfg, logical, native, output], { encoding: 'utf8' });
  assert.equal(result.status, 0, result.stderr);
  const record = JSON.parse(readFileSync(output, 'utf8'));
  assert.equal(record.matched, true);
  assert.equal(record.compared, 2);
  assert.match(record.reportSha256, /^[a-f0-9]{64}$/);
});
