import { readFileSync, writeFileSync } from 'node:fs';
import { brokerClock } from './account.mjs';
import { auditMt5Journal, sha256 } from './quality.mjs';
import { compareLedgers, parseMt5Deals } from './parity.mjs';
import { replay } from './replay.mjs';

const [, , mode, ...args] = process.argv;
const readJson = (path) => JSON.parse(readFileSync(path, 'utf8').replace(/^\uFEFF/, ''));
const write = (path, result) => writeFileSync(path, JSON.stringify(result, null, 2) + '\n', { flag: 'wx' });
const usage = 'Use replay <config> <decoded-ticks> <raw-bi5> <output>, compare <config> <replay-output> <MT5-report> <output>, or journal <model> <journal> <output> [requested-start-in-broker-wall-time-ms].';

function readMt5(path) {
  const bytes = readFileSync(path);
  if (bytes[0] === 0xff && bytes[1] === 0xfe) return bytes.subarray(2).toString('utf16le');
  if (bytes[0] === 0xfe && bytes[1] === 0xff) return bytes.subarray(2).swap16().toString('utf16le');
  return bytes.toString('utf8').replace(/^\uFEFF/, '');
}

try {
  if (mode === 'replay' && args.length === 4) {
    const [cfg, tickFile, binary, output] = args;
    const plan = readJson(cfg);
    const tickBytes = readFileSync(tickFile);
    const decoded = JSON.parse(tickBytes);
    const rawHash = sha256(readFileSync(binary));
    const tickHash = sha256(tickBytes);
    if (decoded.schema !== 'observed-bid-ask-v1' || decoded.sourceSha256 !== rawHash ||
        plan.data.rawSha256 !== rawHash || plan.data.decodedSha256 !== tickHash ||
        plan.data.symbol !== decoded.symbol || plan.data.priceScale !== decoded.priceScale ||
        plan.data.source !== decoded.source) throw new Error('Historical source, hashes or instrument do not match the pinned plan');
    const ticks = decoded.ticks.map(([timeMs, bid, ask]) => ({ timeMs, bid, ask, origin: 'observed' }));
    const result = replay({ ticks, commands: plan.commands, config: plan.replay, provenanceVerified: true });
    write(output, {
      evidenceType: 'offline-historical-quote-replay', intentType: plan.intentType,
      planSha256: sha256(readFileSync(cfg)), source: plan.data.source, rawHash, tickHash,
      symbol: decoded.symbol, priceScale: decoded.priceScale,
      firstTimeMs: ticks[0].timeMs, lastTimeMs: ticks.at(-1).timeMs, ...result,
    });
    console.log(JSON.stringify({ ticks: result.quality.counts, fills: result.fills.length,
      maxDrawdownCents: result.maxDrawdownCents, final: result.final, output }));
  } else if (mode === 'compare' && args.length === 4) {
    const [cfg, logical, report, output] = args;
    const config = readJson(cfg);
    const native = parseMt5Deals(readMt5(report), { ...config.instrument, clock: brokerClock(config.clock) });
    const result = compareLedgers(readJson(logical), native, config.tolerances);
    write(output, { ...result, replaySha256: sha256(readFileSync(logical)), reportSha256: sha256(readFileSync(report)) });
    console.log(JSON.stringify({ matched: result.matched, compared: result.compared, differences: result.differences.length, output }));
    if (!result.matched) process.exitCode = 1;
  } else if (mode === 'journal' && [3, 4].includes(args.length)) {
    const [value, journal, output, start] = args;
    const result = auditMt5Journal({ model: Number(value), journal: readMt5(journal),
      promisedStartMs: start === undefined ? undefined : Number(start) });
    write(output, { ...result, journalSha256: sha256(readFileSync(journal)) });
    console.log(result.kind);
  } else {
    throw new Error(usage);
  }
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
