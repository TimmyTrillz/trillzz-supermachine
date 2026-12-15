import { createHash } from 'node:crypto';
import { integer } from './account.mjs';

export const sha256 = (bytes) => createHash('sha256').update(bytes).digest('hex');
const types = ['observed', 'generated', 'unknown'];

export function auditTicks(ticks, { maxGapMs = 60_000, provenanceVerified = false } = {}) {
  integer(maxGapMs, 'gap threshold', 1);
  const counts = { observed: 0, generated: 0, unknown: 0 };
  let prior;
  let maxActualGapMs = 0;
  let gaps = 0;
  let equalTimestamps = 0;
  let unchangedQuotes = 0;
  let minSpread = Infinity;
  let maxSpread = 0;
  let spreadSum = 0;
  for (const [index, quote] of ticks.entries()) {
    integer(quote.timeMs, 'quote timestamp', 0);
    integer(quote.bid, 'bid', 1);
    integer(quote.ask, 'ask', quote.bid);
    if (!types.includes(quote.origin)) throw new Error(`Tick ${index + 1} lacks a valid origin`);
    counts[provenanceVerified || quote.origin === 'generated' ? quote.origin : 'unknown']++;
    if (prior) {
      const gap = quote.timeMs - prior.timeMs;
      if (gap < 0) throw new Error(`Unsorted ticks at row ${index + 1}`);
      if (gap === 0) equalTimestamps++;
      if (prior.bid === quote.bid && prior.ask === quote.ask) unchangedQuotes++;
      if (gap > maxGapMs) gaps++;
      maxActualGapMs = Math.max(maxActualGapMs, gap);
    }
    const spread = quote.ask - quote.bid;
    minSpread = Math.min(minSpread, spread);
    maxSpread = Math.max(maxSpread, spread);
    spreadSum += spread;
    prior = quote;
  }
  const kind = counts.unknown || !ticks.length ? 'unverified'
    : counts.observed && counts.generated ? 'mixed'
      : counts.generated ? 'generated' : 'observed';
  return {
    kind, counts, gapThresholdMs: maxGapMs, gaps, maxActualGapMs, equalTimestamps, unchangedQuotes,
    spreadPoints: ticks.length ? { min: minSpread, mean: spreadSum / ticks.length, max: maxSpread } : null,
  };
}

export function auditMt5Journal({ model, journal, promisedStartMs }) {
  integer(model, 'tester model', 0);
  if (model > 4) throw new Error('Unknown tester model');
  if (model !== 4) return { kind: model === 3 ? 'no-ticks' : 'generated', reasons: ['Configured model does not use real ticks'] };
  const text = journal.toLowerCase();
  const negative = text.split(/\r?\n/).filter((line) =>
    /real ticks (?:are )?(?:absent|missing|not available|discarded)|generated ticks|ticks (?:were )?generated|using (?:synthetic|modeled) ticks/.test(line) &&
    !/\b0\s+(?:bars?[^,;]*|ticks?[^,;]*)?(?:real ticks|generated ticks|ticks (?:were )?generated)/.test(line));
  const mode = /based on real ticks|real ticks based|real tick(?:s)? testing/.test(text);
  const begin = [...text.matchAll(/real ticks begin from\s+(\d{4})\.(\d\d)\.(\d\d)(?:\s+(\d\d):(\d\d)(?::(\d\d))?)?/g)]
    .map((m) => Date.UTC(+m[1], +m[2] - 1, +m[3], +(m[4] ?? 0), +(m[5] ?? 0), +(m[6] ?? 0)));
  const finished = /test(?:ing)? (?:has )?(?:finished|passed|completed)|(?:final balance|ticks,.*bars generated)/.test(text);
  if (negative.length) return { kind: 'fallback-reported', reasons: negative };
  if (Number.isSafeInteger(promisedStartMs) && begin.some((time) => time > promisedStartMs)) {
    return { kind: 'coverage-starts-late', reasons: ['Real tick history begins after the requested start'] };
  }
  if (!mode || !finished || !begin.length) {
    return { kind: 'unverified', reasons: ['Missing native mode, real-tick coverage start, or completion marker'] };
  }
  return { kind: 'observed-mode-reported', reasons: ['Native journal confirms model and reports no fallback'], realTickStartWallMs: begin };
}
