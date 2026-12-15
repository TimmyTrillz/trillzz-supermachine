import { brokerClock, integer } from '../independent/account.mjs';
import { auditTicks } from '../independent/quality.mjs';

const operations = new Set(['open', 'close', 'disconnect', 'connect', 'rollover']);
const priceSide = { buy: 'ask', sell: 'bid' };
const opposite = { buy: 'sell', sell: 'buy' };

function cash(amount, numerator, denominator) {
  const product = BigInt(amount) * BigInt(numerator);
  const sign = product < 0n ? -1n : 1n;
  const absolute = product * sign;
  return integer(Number(sign * ((absolute + BigInt(denominator) / 2n) / BigInt(denominator))), 'cash result');
}

export function replay({ ticks, commands, config, provenanceVerified = false }) {
  const clock = brokerClock(config.clock);
  const initial = integer(config.initialBalanceCents, 'initial balance', 1);
  const pointNumerator = integer(config.pointValueNumerator, 'point value numerator', 1);
  const pointDenominator = integer(config.pointValueDenominator, 'point value denominator', 1);
  const commission = integer(config.commissionPerUnitCents, 'commission per unit', 0);
  const swapBooking = config.swapBooking ?? 'accrue';
  if (!['accrue', 'posted'].includes(swapBooking)) throw new Error('Unknown swap booking');
  const slippage = integer(config.slippagePoints, 'slippage points', 0);
  const maxSpread = integer(config.maxSpreadPoints, 'spread cap', 0);
  const maxAge = integer(config.maxQuoteAgeMs, 'quote age cap', 0);
  const minHold = integer(config.minHoldMs ?? 0, 'discretionary hold', 0);
  const dailyLimit = integer(config.dailyLossCents, 'daily loss limit', 1);
  const absoluteFloor = initial - integer(config.maximumLossCents, 'maximum loss limit', 1);
  if (absoluteFloor <= 0 || dailyLimit > initial - absoluteFloor) throw new Error('Invalid replay loss limits');
  if (!ticks.length) throw new Error('Replay requires ticks');
  const executable = (tick) => Number.isSafeInteger(tick.bid) && Number.isSafeInteger(tick.ask) &&
    tick.bid > 0 && tick.ask >= tick.bid;
  for (const [i,tick] of ticks.entries()) {
    integer(tick.timeMs, 'quote time', i ? ticks[i-1].timeMs : 0);
  }
  const quality = auditTicks(ticks.filter(executable), { maxGapMs: config.qualityGapMs, provenanceVerified });
  for (const [index, command] of commands.entries()) {
    integer(command.timeMs, 'command time', ticks[0].timeMs);
    if (command.timeMs > ticks.at(-1).timeMs || (index && commands[index - 1].timeMs > command.timeMs) ||
        !operations.has(command.type)) throw new Error('Unexpected or unordered replay command');
  }

  const open = new Map();
  const usedIds = new Set();
  const fills = [];
  const journal = [];
  const days = [];
  const timeline = [
    ...ticks.map((tick) => ({ timeMs: tick.timeMs, priority: 1, tick })),
    ...commands.map((command) => ({ timeMs: command.timeMs,
      priority: ['connect', 'disconnect', 'rollover'].includes(command.type) ? 0 : 2, command })),
  ].sort((a, b) => a.timeMs - b.timeMs || a.priority - b.priority);
  let balance = initial;
  let quote;
  let connected = true;
  let day;
  let peakEquity = initial;
  let maxDrawdown = 0;
  let breached = false;
  let unpricedEvents = 0;
  let lastMark;

  function mark(timeMs) {
    const fresh = connected && quote && timeMs - quote.timeMs <= maxAge;
    const floating = fresh || open.size === 0
      ? [...open.values()].reduce((sum, position) => integer(sum + cash(
        (quote[priceSide[opposite[position.side]]] - position.price) * (position.side === 'buy' ? 1 : -1),
        pointNumerator * position.units, pointDenominator) + position.accruedSwapCents, 'floating'), 0) : null;
    const daily = balance - day.openingCents;
    const equity = floating === null ? null : integer(balance + floating, 'equity');
    if (equity !== null) {
      peakEquity = Math.max(peakEquity, equity);
      maxDrawdown = Math.max(maxDrawdown, peakEquity - equity);
      day.minimumNetCents = Math.min(day.minimumNetCents, daily + floating);
    } else {
      unpricedEvents++;
    }
    if (balance < absoluteFloor || (equity !== null && (equity < absoluteFloor || daily + floating < -dailyLimit))) {
      if (!breached) journal.push({ timeMs, event: 'loss-breach', equityCents: equity, dailyNetCents: equity === null ? null : daily + floating });
      breached = true;
    }
    lastMark = { timeMs, balanceCents: balance, floatingCents: floating, equityCents: equity,
      dailyNetCents: floating === null ? null : daily + floating };
  }

  function fill(position, effect, timeMs, reason) {
    const side = effect === 'in' ? position.side : opposite[position.side];
    const price = integer(quote[priceSide[side]] + (side === 'buy' ? slippage : -slippage), 'fill price', 1);
    const profit = effect === 'in' ? 0
      : cash((price - position.price) * (position.side === 'buy' ? 1 : -1),
        pointNumerator * position.units, pointDenominator);
    const fee = integer(-commission * position.units, 'commission');
    const swapCents = effect === 'out' ? position.accruedSwapCents : 0;
    balance = integer(balance + profit + fee + swapCents, 'balance');
    fills.push({ timeMs, id: position.id, side, effect, units: position.units, pricePoints: price,
      commissionCents: fee, profitCents: profit, swapCents, feeCents: 0, balanceCents: balance, reason });
    return price;
  }

  for (const { timeMs, tick, command } of timeline) {
    if (!day || timeMs >= day.untilMs) {
      const interval = clock.dayAt(timeMs);
      day = { ...interval, openingCents: balance, minimumNetCents: 0 };
      days.push(day);
    }
    if (tick) {
      if (!executable(tick)) {
        quote = undefined;
        journal.push({timeMs,event:'invalid-quote'});
        mark(timeMs);
      } else if (connected) {
        quote = tick;
        mark(timeMs);
        for (const position of open.values()) {
          const crossed = position.side === 'buy' ? quote.bid <= position.stop : quote.ask >= position.stop;
          if (crossed) {
            fill(position, 'out', timeMs, 'stop');
            open.delete(position.id);
            mark(timeMs);
          }
        }
      } else {
        mark(timeMs);
      }
      continue;
    }
    if (command.type === 'disconnect' || command.type === 'connect') {
      connected = command.type === 'connect';
      quote = undefined;
      journal.push({ timeMs, event: command.type });
    } else if (command.type === 'rollover') {
      const multiplier = integer(command.multiplier, 'rollover multiplier', 1);
      for (const position of open.values()) {
        const swapCents = integer(integer(config.swapPerUnitCents[position.side], 'swap rate') *
          multiplier * position.units, 'rollover swap');
        if (swapBooking === 'posted') balance = integer(balance + swapCents, 'balance after swap');
        else position.accruedSwapCents = integer(position.accruedSwapCents + swapCents, 'accrued swap');
        journal.push({ timeMs, id: position.id, event: 'swap', swapCents, booking: swapBooking, balanceCents: balance });
      }
    } else if (!connected || !quote || timeMs - quote.timeMs > maxAge) {
      journal.push({ timeMs, id: command.id, event: 'rejected', reason: 'quote-unavailable' });
    } else if (command.type === 'open') {
      if (typeof command.id !== 'string' || !command.id || !Object.hasOwn(priceSide, command.side)) throw new Error('Invalid order fixture');
      const units = integer(command.units, 'units', 1);
      integer(pointNumerator * units, 'scaled point value', 1);
      const stop = integer(command.stop, 'stop', 1);
      const validStop = command.side === 'buy' ? stop < quote.bid : stop > quote.ask;
      if (breached || usedIds.has(command.id) || !validStop || quote.ask - quote.bid > maxSpread) {
        journal.push({ timeMs, id: command.id, event: 'rejected', reason: 'entry-guard' });
      } else {
        const position = { id: command.id, side: command.side, units, stop, accruedSwapCents: 0, openedMs: timeMs };
        position.price = fill(position, 'in', timeMs, 'scheduled');
        usedIds.add(command.id);
        open.set(command.id, position);
      }
    } else if (open.has(command.id)) {
      const position = open.get(command.id);
      if (timeMs-position.openedMs < minHold) {
        journal.push({timeMs,id:command.id,event:'rejected',reason:'discretionary-hold'});
      } else {
        fill(position, 'out', timeMs, 'scheduled');
        open.delete(command.id);
      }
    } else {
      journal.push({ timeMs, id: command.id, event: 'rejected', reason: 'missing-position' });
    }
    mark(timeMs);
  }

  return { quality, fills, journal, days, initialBalanceCents: initial, final: lastMark,
    peakEquityCents: peakEquity, maxDrawdownCents: maxDrawdown,
    breached, unpricedEvents, openPositions: open.size };
}
