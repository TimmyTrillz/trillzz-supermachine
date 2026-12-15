export const z = (text) => Date.parse(text.endsWith('Z') ? text : text + 'Z');
export const time = z('2025-03-29T12:00:00');
const fromMs = z('2025-03-27T00:00:00');
export const utc = { fromMs, untilMs: z('2025-11-01T00:00:00'), offsets: [{ fromMs, minutes: 0 }] };
export const server = { ...utc, offsets: [
  { fromMs, minutes: 120 },
  { fromMs: z('2025-03-30T01:00:00'), minutes: 180 },
  { fromMs: z('2025-10-26T01:00:00'), minutes: 120 },
] };
export const instruments = {
  EURUSD: { digits: 5, pipPoints: 10, unitsPerLot: 100000, pointValueNumerator: 1, pointValueDenominator: 1 },
  USDJPY: { digits: 3, pipPoints: 10, unitsPerLot: 100000, pointValueNumerator: 67, pointValueDenominator: 100 },
};
export const defaults = {
  clock: utc, initialBalanceCents: 500000, commissionPerUnitCents: 5, slippagePoints: 2,
  maxSpreadPoints: 25, maxQuoteAgeMs: 1000, dailyLossCents: 20000,
  maximumLossCents: 40000, swapPerUnitCents: { buy: 0, sell: 0 },
};
export const quote = (delay, bid, ask) => ({ timeMs: time + delay, bid, ask, origin: 'generated' });
export const action = (delay, type, other = {}) => ({ timeMs: time + delay, type, ...other });
export const cases = [
  { symbol: 'EURUSD', side: 'buy', stop: 109975, expected: [110006, 109908], grossCents: -98,
    ticks: [quote(0,110000,110004), quote(5000,109910,109930), quote(20000,110020,110024)],
    commands: [action(0,'open',{id:'long',side:'buy',units:1,stop:109975}), action(20000,'close',{id:'long'})] },
  { symbol: 'USDJPY', side: 'sell', stop: 150025, expected: [149998, 150092], grossCents: -63,
    ticks: [quote(0,150000,150004), quote(5000,150080,150090), quote(20000,149980,149984)],
    commands: [action(0,'open',{id:'short',side:'sell',units:1,stop:150025}), action(20000,'close',{id:'short'})] },
];
export const order = {
  id:'intent-a', symbol:'EURUSD', side:'buy', lotsMicros:10000, stop:109975, pendingUntilMs:time+60000, riskCents:1000,
};
export const cycle = [
  { id:'quick', openedMs:time, closedMs:time+10000, profitCents:4000 },
  ...[1,2,3,4].map((i) => ({ id:'slow-'+i, openedMs:time+i*1000, closedMs:time+i*1000+90000, profitCents:1500 })),
];
