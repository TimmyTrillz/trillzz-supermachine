const dayMs = 86_400_000;
const minuteMs = 60_000;

export function integer(value, label, min = Number.MIN_SAFE_INTEGER) {
  if (!Number.isSafeInteger(value) || value < min) throw new Error(`Invalid ${label}`);
  return value;
}

// The initial offset starts at fromMs. Every subsequent offset applies from
// the specified UTC instant. The schedule must cover both day boundaries.
export function brokerClock({ fromMs, untilMs, offsets, resetMinute = 0 }) {
  integer(fromMs, 'clock start', 0);
  integer(untilMs, 'clock end', fromMs + 1);
  integer(resetMinute, 'reset minute', 0);
  if (resetMinute >= 1440 || !Array.isArray(offsets) || offsets[0]?.fromMs !== fromMs) {
    throw new Error('Invalid clock schedule');
  }
  const segments = offsets.map((offset, index) => {
    const start = integer(offset.fromMs, 'offset start', index ? offsets[index - 1].fromMs + 1 : fromMs);
    const end = offsets[index + 1]?.fromMs ?? untilMs;
    integer(offset.minutes, 'UTC offset');
    if (start >= untilMs || Math.abs(offset.minutes) > 14 * 60) throw new Error('Invalid offset segment');
    return { start, end, shift: (offset.minutes - resetMinute) * minuteMs };
  });

  return {
    utcFromWallMs(wallMs) {
      integer(wallMs, 'wall time', 0);
      const matches = segments.map(({ start, end, shift }) => ({
        start, end, time: wallMs - shift - resetMinute * minuteMs,
      })).filter(({ start, end, time }) => time >= start && time < end);
      if (matches.length !== 1) throw new Error('Ambiguous or uncovered broker wall time');
      return matches[0].time;
    },
    dayAt(timeMs) {
      integer(timeMs, 'timestamp', fromMs);
      const segment = segments.find(({ start, end }) => timeMs >= start && timeMs < end);
      if (!segment) throw new Error('Clock schedule does not cover the timestamp');
      const wallStart = Math.floor((timeMs + segment.shift) / dayMs) * dayMs;
      const intervals = segments.map(({ start, end, shift }) => ({
        fromMs: Math.max(start, wallStart - shift),
        untilMs: Math.min(end, wallStart + dayMs - shift),
      })).filter((part) => part.fromMs < part.untilMs);
      const first = intervals[0].fromMs;
      const last = intervals.at(-1).untilMs;
      if (first === fromMs || last === untilMs ||
          intervals.some((part, i) => i && intervals[i - 1].untilMs !== part.fromMs)) {
        throw new Error('Clock cannot establish one complete broker day');
      }
      return { key: new Date(wallStart).toISOString().slice(0, 10), fromMs: first, untilMs: last };
    },
  };
}

export function reconstructDay(clock, snapshot, history) {
  const { asOfMs, completeFromMs, completeThroughMs } = history;
  if (asOfMs !== snapshot.timeMs) throw new Error('Snapshot and history time differ');
  const day = clock.dayAt(asOfMs);
  integer(completeFromMs, 'history start', 0);
  integer(completeThroughMs, 'history watermark', completeFromMs);
  if (completeFromMs > day.fromMs || completeThroughMs < asOfMs) {
    throw new Error('History does not cover broker day through the snapshot');
  }

  const unique = new Map();
  for (const deal of history.deals) {
    integer(deal.timeMs, 'deal time', completeFromMs);
    if (deal.timeMs > completeThroughMs || !deal.id || !['trade', 'cash'].includes(deal.kind)) {
      throw new Error('Invalid deal');
    }
    const tradeFields = ['profitCents', 'commissionCents', 'swapCents', 'feeCents'];
    const postedCents = [...tradeFields, 'cashCents']
      .reduce((sum, field) => integer(sum + integer(deal[field] ?? 0, field), 'posted amount'), 0);
    if (deal.kind === 'cash' && (deal.cashCents === undefined || tradeFields.some((field) => deal[field])) ||
        deal.kind === 'trade' && (deal.cashCents ?? 0) !== 0) throw new Error('Invalid cash posting');
    const signature = JSON.stringify([deal.timeMs, deal.kind, deal.profitCents ?? 0,
      deal.commissionCents ?? 0, deal.swapCents ?? 0, deal.feeCents ?? 0, deal.cashCents ?? 0]);
    if (unique.has(deal.id) && unique.get(deal.id).signature !== signature) throw new Error('Conflicting deal ID');
    unique.set(deal.id, { ...deal, signature, postedCents });
  }

  let cashCents = 0;
  let cashEvents = 0;
  let realizedCents = 0;
  let netSinceCheckpointCents = 0;
  for (const deal of unique.values()) {
    if (deal.timeMs > asOfMs) continue;
    if (history.checkpoint && deal.timeMs >= history.checkpoint.fromMs) {
      netSinceCheckpointCents = integer(netSinceCheckpointCents + deal.postedCents, 'checkpoint net');
    }
    if (deal.timeMs < day.fromMs) continue;
    if (deal.kind === 'cash') {
      cashEvents++;
      cashCents = integer(cashCents + deal.postedCents, 'daily cash');
    }
    else realizedCents = integer(realizedCents + deal.postedCents, 'daily realized');
  }

  const balanceCents = integer(snapshot.balanceCents, 'balance');
  const floatingCents = integer(snapshot.floatingCents, 'floating P&L');
  if (snapshot.equityCents !== integer(balanceCents + floatingCents, 'equity')) {
    throw new Error('Snapshot equity does not reconcile');
  }
  if (history.checkpoint) {
    integer(history.checkpoint.fromMs, 'checkpoint time', completeFromMs);
    if (history.checkpoint.fromMs > asOfMs ||
        integer(history.checkpoint.balanceBeforeCents, 'checkpoint balance') + netSinceCheckpointCents !== balanceCents) {
      throw new Error('Deal history does not reconcile with checkpoint');
    }
  }
  return {
    day, balanceCents, equityCents: snapshot.equityCents,
    openingBalanceCents: integer(balanceCents - cashCents - realizedCents, 'opening balance'),
    cashCents, cashEvents, realizedCents, floatingCents,
    dailyNetCents: integer(realizedCents + floatingCents, 'daily net'),
  };
}
