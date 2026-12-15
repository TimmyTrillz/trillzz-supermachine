import { isDeepStrictEqual } from 'node:util';
import { replay } from './replay-core.mjs';
import { defaults, instruments } from './fixture.mjs';
export { digest, recovery } from './recovery.mjs';

export function runTape(scenario,{minHoldMs=60000,latencyMs=0}={}) {
  if(latencyMs!==0) throw Error('Prepared protection fixture requires zero configured latency');
  const instrument=instruments[scenario.symbol];
  if(!instrument)throw Error('Unknown symbol');
  return replay({ticks:scenario.ticks,commands:scenario.commands,config:{...defaults,...instrument,minHoldMs}});
}

export function admission(path, context) {
  const t=context.tick;
  const validPrice=Number.isSafeInteger(t?.bid)&&Number.isSafeInteger(t?.ask)&&t.bid>0&&t.ask>=t.bid;
  const validTime=Number.isSafeInteger(context.nowMs)&&Number.isSafeInteger(t?.timeMs)&&
    Number.isSafeInteger(context.maxAgeMs)&&context.maxAgeMs>=0&&
    t.timeMs<=context.nowMs&&context.nowMs-t.timeMs<=context.maxAgeMs&&
    Number.isSafeInteger(context.barCloseMs)&&context.barCloseMs<=context.nowMs;
  return {allowed:['signal','keepalive'].includes(path)&&context.connected===true&&context.reconciled===true&&
    context.forcedLiquidation===false&&validPrice&&validTime&&Number.isSafeInteger(context.pipPoints)&&context.pipPoints>0&&
    Number.isFinite(context.conversion)&&context.conversion>0};
}

export function admitAndReserve(store,path,context,item) {
  if(!admission(path,context).allowed) throw Error('Admission blocked');
  return store.reserve(item,{path,nowMs:context.nowMs,maxAgeMs:context.maxAgeMs});
}

export function testerUtc(serverEncodedMs,mapping) {
  if(!mapping||typeof mapping.utcFromWallMs!=='function') throw Error('Explicit broker wall mapping required');
  return mapping.utcFromWallMs(serverEncodedMs);
}

export function quickStrike(deals,{cycleFromMs=-Infinity,cycleUntilMs=Infinity}={}) {
  if(!(cycleFromMs<cycleUntilMs))throw Error('Invalid cycle');
  const used=new Map();
  let numerator=0,denominator=0,boundary=0;
  for(const {id,openedMs,closedMs,profitCents} of deals){
    if(typeof id!=='string'||!id||![openedMs,closedMs,profitCents].every(Number.isSafeInteger)||closedMs<openedMs)
      throw Error('Malformed cycle deal');
    const signature=JSON.stringify([openedMs,closedMs,profitCents]);
    if(used.has(id)){if(used.get(id)!==signature)throw Error('Conflicting deal');continue;}
    used.set(id,signature);
    if(closedMs<cycleFromMs||closedMs>=cycleUntilMs||profitCents<=0)continue;
    denominator+=profitCents;
    const duration=closedMs-openedMs;
    if(duration<30000)numerator+=profitCents;
    if(duration===30000)boundary+=profitCents;
  }
  if(![numerator,denominator,boundary].every(Number.isSafeInteger))throw Error('Unsafe cycle totals');
  if(!denominator)return {status:'no-positive-profit',percent:null};
  const lower=100*numerator/denominator,upper=100*(numerator+boundary)/denominator;
  if(boundary)return {status:'unresolved',percent:null,percentRange:[lower,upper]};
  const scaled=100n*BigInt(numerator), total=BigInt(denominator);
  return {status:scaled>=30n*total?'threshold':scaled>=20n*total?'warning':'below-warning',percent:lower,
    positiveRecordedCents:denominator,quickPositiveCents:numerator};
}

export function comparePaper(expected,actual) {
  for(const field of ['plan','quoteSha'])if(!/^[a-f0-9]{64}$/.test(expected[field])||expected[field]!==actual[field])
    return {matched:false,firstMismatch:field};
  if(!expected.fills?.length||!Array.isArray(actual.fills))return {matched:false,firstMismatch:'missing-fills'};
  for(let i=0;i<Math.max(expected.fills.length,actual.fills.length);i++)
    if(!isDeepStrictEqual(expected.fills[i],actual.fills[i]))return {matched:false,firstMismatch:'fill-'+i};
  return {matched:true,firstMismatch:null};
}
