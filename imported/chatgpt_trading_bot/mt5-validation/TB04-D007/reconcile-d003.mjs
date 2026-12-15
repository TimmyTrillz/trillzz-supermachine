import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';
import { replay } from '../TB04/replay-core.mjs';
import { defaults } from '../TB04/fixture.mjs';

const [, , csv, expected, output] = process.argv;
const sha = (b) => createHash('sha256').update(b).digest('hex');
const bytes = readFileSync(csv);
const original = JSON.parse(readFileSync(expected));
const fixtureSha = 'ec851003406ef5c23a9e10e9ed77a38560ecdee606d0b1eeffdff663dedf603a';
const tapeSha = '2c5056d846f9a962fab5d4ddd358d1d448f3f8c92216eb1f43f36c3eae0ec043';
assert.equal(sha(bytes), fixtureSha);
assert.equal(original.plan, fixtureSha);
assert.equal(original.quoteSha, tapeSha);
const [config, ...lines] = bytes.toString('utf8').trimEnd().split(/\r?\n/);
assert.equal(sha(lines.join('\n') + '\n'), tapeSha);
const [symbol, digits, pip, contract, numerator, denominator, initial, fee, slip, latency, hold, age, spread] =
  config.split(',').map((v, i) => i === 0 ? v : Number(v));
const input = lines.map((row) => {
  const [ms, type, bid, ask, units, stop, id, side] = row.split(',');
  return type === 'tick' ? { timeMs: +ms, type, bid: +bid, ask: +ask, origin: 'generated' }
    : type === 'open' ? { timeMs: +ms, type, units: +units, stop: +stop, id, side }
      : { timeMs: +ms, type, id };
});
const ticks = input.filter((event) => event.type === 'tick');
const commands = input.filter((event) => event.type !== 'tick');
assert.equal(latency, 0);
const observed = replay({ ticks, commands, config: {
  ...defaults, initialBalanceCents: initial, pointValueNumerator: numerator, pointValueDenominator: denominator,
  commissionPerUnitCents: fee, slippagePoints: slip, minHoldMs: hold, maxQuoteAgeMs: age, maxSpreadPoints: spread,
}});
assert.deepEqual(observed.fills, original.fills);
assert.deepEqual(observed.final, original.final);
assert.deepEqual(observed.journal.map(({ reason }) => reason), ['quote-unavailable', 'missing-position']);

// Independently mark the six ordered inputs and the stop fill they derive.
// The fixture's valuation is exact in cents. A fractional result cannot pass.
let balance = initial;
let position = null;
let quote = null;
const rows = [];
const pnl = (points, units) => {
  const value = points * units * numerator / denominator;
  assert.ok(Number.isSafeInteger(value));
  return value;
};
function row(timeMs, event, details = {}) {
  const floating = position && quote ? pnl(quote.bid - position.price, position.units) : 0;
  rows.push({ timeMs, event, balance, floating, equity: balance + floating,
    openFixtureUnits: position?.units ?? 0, ...details });
}
for (const event of input) {
  if (event.type === 'tick') {
    quote = event;
    row(event.timeMs, 'quote', { bid: event.bid, ask: event.ask });
    if (position && event.bid <= position.stop) {
      const price = event.bid - slip;
      const commission = fee * position.units;
      const gross = pnl(price - position.price, position.units);
      balance += gross - commission;
      position = null;
      row(event.timeMs, 'protective sell', { price, fee: commission, gross });
    }
  } else if (event.type === 'open') {
    assert.equal(event.side, 'buy');
    assert.ok(quote && quote.timeMs === event.timeMs && quote.ask - quote.bid <= spread);
    position = { price: quote.ask + slip, units: event.units, stop: event.stop };
    const commission = fee * position.units;
    balance -= commission;
    row(event.timeMs, 'buy', { price: position.price, fee: commission });
  } else {
    const quoteAgeMs = event.timeMs - quote.timeMs;
    const reason = quoteAgeMs > age ? 'quote-unavailable' : !position ? 'missing-position' : 'unmodelled';
    assert.notEqual(reason, 'unmodelled');
    row(event.timeMs, 'discretionary close refused', { reason, quoteAgeMs,
      floatingBasis: quoteAgeMs > age ? 'last observation; live valuation unavailable' : 'flat' });
  }
}
assert.equal(rows.length, 7);
const reconstructedFills = rows.filter(({ event }) => ['buy', 'protective sell'].includes(event));
assert.deepEqual(reconstructedFills.map(({ timeMs, price, fee, balance, gross }) => [timeMs, price, -fee, balance, gross ?? 0]),
  observed.fills.map(({ timeMs, pricePoints, commissionCents, balanceCents, profitCents }) =>
    [timeMs, pricePoints, commissionCents, balanceCents, profitCents]));
assert.equal(rows.at(-1).equity, observed.final.equityCents);
writeFileSync(output, JSON.stringify({
  runtime: process.version, fixtureSha, tapeSha, comparison: 'independent engine and arithmetic reconstruction',
  v4Compared: false, inputs: input.length, events: rows.length, rows,
  settings: { symbol, digits, pointScale: 10 ** digits, pip, contract,
    baseUnits: commands[0].units * numerator * (10 ** digits) / (denominator * 100),
    fee, slip, latency, hold, age, spread, initial },
  netCents: observed.final.dailyNetCents,
}, null, 2) + '\n', { flag: 'wx' });
