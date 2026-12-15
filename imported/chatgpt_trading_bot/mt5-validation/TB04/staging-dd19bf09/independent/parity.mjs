import { integer } from './account.mjs';

const entity = { amp: '&', nbsp: ' ', lt: '<', gt: '>', quot: '"', apos: "'" };
const cleanCell = (value) => value.replace(/<[^>]+>/g, '').replace(/&([a-z]+|#\d+);/gi,
  (raw, key) => key.startsWith('#') ? String.fromCodePoint(+key.slice(1)) : entity[key.toLowerCase()] ?? raw).trim();

function scaled(value, digits, label, blankZero = false) {
  if (!value && blankZero) return 0;
  const text = value.replace(/[ \u00a0\u202f]/g, '');
  const match = /^(-?)(\d+)(?:\.(\d+))?$/.exec(text);
  if (!match) throw new Error(`Unsupported MT5 numeric format in ${label}`);
  const fraction = (match[3] ?? '').padEnd(digits, '0');
  if (/[1-9]/.test(fraction.slice(digits))) throw new Error(`Precision loss in ${label}`);
  return integer(Number(BigInt(match[1] + match[2] + fraction.slice(0, digits))), label);
}

function wallTime(value) {
  const match = /^(\d{4})\.(\d\d)\.(\d\d) (\d\d):(\d\d):(\d\d)(?:\.(\d{1,3}))?$/.exec(value);
  if (!match) throw new Error('Invalid MT5 wall timestamp');
  const canonical = `${match[1]}-${match[2]}-${match[3]}T${match[4]}:${match[5]}:${match[6]}.${(match[7] ?? '').padEnd(3, '0')}Z`;
  const time = Date.parse(canonical);
  if (!Number.isFinite(time) || new Date(time).toISOString() !== canonical) throw new Error('Invalid MT5 wall timestamp');
  return time;
}

// Constrained importer for the English native MT5 report Deals table only.
// Refuses unsupported deal effects, symbols, or currency precision.
export function parseMt5Deals(html, { clock, symbol, priceDigits, volumeDigits }) {
  integer(priceDigits, 'price digits', 0);
  integer(volumeDigits, 'volume digits', 0);
  if (priceDigits > 9 || volumeDigits > 9 || !symbol) throw new Error('Invalid parity instrument');
  const rows = [...html.matchAll(/<tr\b[^>]*>([\s\S]*?)<\/tr>/gi)]
    .map((row) => [...row[1].matchAll(/<t[dh]\b[^>]*>([\s\S]*?)<\/t[dh]>/gi)].map((m) => cleanCell(m[1])));
  const needed = ['time', 'deal', 'symbol', 'type', 'direction', 'volume', 'price', 'commission', 'swap', 'profit', 'balance'];
  const header = rows.findIndex((row) => needed.every((label) => row.some((cell) => cell.toLowerCase() === label)));
  if (header === -1) throw new Error('Native MT5 Deals table not found');
  const names = rows[header].map((cell) => cell.toLowerCase());
  const fills = [];
  const cashEvents = [];
  const tickets = new Set();
  let priorTime;
  for (const row of rows.slice(header + 1)) {
    if (row.length < needed.length || row.length !== names.length) {
      if (row.length >= needed.length && /^\d{4}\./.test(row[0])) throw new Error('Malformed MT5 deal row');
      continue;
    }
    const get = (key) => row[names.indexOf(key)] ?? '';
    if (!/^\d+$/.test(get('deal'))) {
      if (/^\d{4}\./.test(get('time'))) throw new Error('Malformed MT5 deal ticket');
      continue;
    }
    const ticket = get('deal');
    const timeMs = clock.utcFromWallMs(wallTime(get('time')));
    if (tickets.has(ticket) || (priorTime !== undefined && timeMs < priorTime)) {
      throw new Error('Duplicate or out-of-order MT5 deal');
    }
    tickets.add(ticket);
    priorTime = timeMs;
    const side = get('type').toLowerCase();
    const amounts = {
      commissionCents: scaled(get('commission'), 2, 'commission', true),
      feeCents: scaled(get('fee'), 2, 'fee', true),
      swapCents: scaled(get('swap'), 2, 'swap', true),
      profitCents: scaled(get('profit'), 2, 'profit', true),
      balanceCents: scaled(get('balance'), 2, 'balance'),
    };
    if (!['buy', 'sell'].includes(side)) {
      cashEvents.push({ timeMs, ticket, type: side, ...amounts });
      continue;
    }
    const effect = get('direction').toLowerCase();
    if (get('symbol') !== symbol || !['in', 'out'].includes(effect)) throw new Error('Unexpected MT5 symbol or deal effect');
    fills.push({ ticket, timeMs, side, effect, units: scaled(get('volume'), volumeDigits, 'lots'),
      pricePoints: scaled(get('price'), priceDigits, 'price'), ...amounts });
  }
  return { fills, cashEvents, feeColumnPresent: names.includes('fee') };
}

export function compareLedgers(replayed, native, { timeToleranceMs = 999, priceTolerancePoints = 0, cashToleranceCents = 0 } = {}) {
  integer(timeToleranceMs, 'timestamp tolerance', 0);
  integer(priceTolerancePoints, 'price tolerance', 0);
  integer(cashToleranceCents, 'cash tolerance', 0);
  const differences = [];
  const nativeCash = [...native.cashEvents];
  if (nativeCash[0]?.type === 'balance' && (native.fills[0]?.timeMs ?? Infinity) >= nativeCash[0].timeMs &&
      nativeCash[0].profitCents === replayed.initialBalanceCents && nativeCash[0].balanceCents === replayed.initialBalanceCents &&
      ['feeCents', 'swapCents', 'commissionCents'].every((field) => nativeCash[0][field] === 0)) nativeCash.shift();
  if (nativeCash.length) differences.push({ field: 'nativeCashEvents', actual: nativeCash });
  if (!replayed.fills.length && !native.fills.length) differences.push({ field: 'fillEvidence', actual: 'no fills to compare' });
  if (replayed.fills.length !== native.fills.length) {
    differences.push({ field: 'count', expected: replayed.fills.length, actual: native.fills.length });
  }
  const numeric = {
    timeMs: timeToleranceMs, pricePoints: priceTolerancePoints, units: 0, commissionCents: cashToleranceCents,
    feeCents: cashToleranceCents, swapCents: cashToleranceCents, profitCents: cashToleranceCents, balanceCents: cashToleranceCents,
  };
  const compared = Math.min(replayed.fills.length, native.fills.length);
  for (let index = 0; index < compared; index++) {
    const expected = replayed.fills[index];
    const actual = native.fills[index];
    for (const field of ['side', 'effect']) {
      if (expected[field] !== actual[field]) differences.push({ index, field, expected: expected[field], actual: actual[field] });
    }
    for (const [field, tolerance] of Object.entries(numeric)) {
      if (!Number.isSafeInteger(expected[field]) || !Number.isSafeInteger(actual[field]) ||
          Math.abs(expected[field] - actual[field]) > tolerance) {
        differences.push({ index, field, expected: expected[field], actual: actual[field] });
      }
    }
  }
  return { matched: differences.length === 0, compared, feeColumnPresent: native.feeColumnPresent, differences };
}
