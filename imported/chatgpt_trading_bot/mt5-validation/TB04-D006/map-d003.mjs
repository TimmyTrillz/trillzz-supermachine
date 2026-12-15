import { readFileSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import assert from 'node:assert/strict';
import { join } from 'node:path';
import { replay } from '../TB04/replay-core.mjs';
import { defaults } from '../TB04/fixture.mjs';

const [csv,expected,out] = process.argv.slice(2);
const bytes=readFileSync(csv);
const hash=x=>createHash('sha256').update(x).digest('hex');
const saved=JSON.parse(readFileSync(expected));
assert.equal(hash(bytes),saved.plan,'frozen plan digest changed');
const [header,...rows]=bytes.toString().trimEnd().split(/\r?\n/);
assert.equal(hash(rows.join('\n')+'\n'),saved.quoteSha);
const [symbol,digits,pip,contract,valueNum,valueDen,cash,fee,slip,delay,hold,age,spread]=header.split(',');
const scale=10**Number(digits);
const ticks=[], commands=[], events=[];
for(const row of rows){
  const [stamp,kind,bid,ask,quantity,stop,id,side]=row.split(',');
  const timeMs=Number(stamp);
  if(kind==='tick'){
    const q={timeMs,bid:Number(bid),ask:Number(ask),origin:'generated'};
    ticks.push(q);
    events.push({timeMs,kind,bid:q.bid,ask:q.ask,online:true,fresh:true,executable:true});
  }else{
    const c={timeMs,type:kind,id};
    if(kind==='open')Object.assign(c,{side,units:Number(quantity),stop:Number(stop)});
    commands.push(c);events.push(c);
  }
}
const config={...defaults,pointValueNumerator:Number(valueNum),pointValueDenominator:Number(valueDen),
  initialBalanceCents:Number(cash),commissionPerUnitCents:Number(fee),slippagePoints:Number(slip),
  minHoldMs:Number(hold),maxQuoteAgeMs:Number(age),maxSpreadPoints:Number(spread)};
assert.equal(Number(delay),0);
const open=commands[0];
const units=open.units*Number(valueNum)*scale/(Number(valueDen)*100);
assert.ok(Number.isSafeInteger(units));
const entry=ticks[0].ask+Number(slip);
const stopTick=ticks.find(x=>x.timeMs>open.timeMs&&x.bid<=open.stop);
assert.ok(stopTick);
const d003={fixture:'D003-EURUSD-supported-economic-slice',symbol,units,point_scale:scale,
  entry_fee_cents:Number(fee)*open.units,exit_fee_cents:Number(fee)*open.units,exit_slip_points:Number(slip),
  cash_cents:Number(cash),key:open.id,side:1,open_ms:open.timeMs,filled_entry:entry,stop:open.stop,
  quotes:[{ms:stopTick.timeMs,bid:stopTick.bid,ask:stopTick.ask,fresh:true,online:true,executable:true}]};
const run=replay({ticks,commands,config});
assert.deepEqual(run.fills,saved.fills);
assert.deepEqual(run.final,saved.final);
const entryFloating=(ticks[0].bid-entry)*open.units*Number(valueNum)/Number(valueDen);
const entryEquity=Number(cash)-Number(fee)+entryFloating;
const audit={frozenCsvSha256:saved.plan,frozenEventSha256:saved.quoteSha,
  config:{symbol,digits:Number(digits),pointScale:scale,pipPoints:Number(pip),contractUnitsPerLot:Number(contract),
    fixtureUnits:open.units,baseUnits:units,lots:units/Number(contract),pointValueCentsPerFixtureUnit:Number(valueNum)/Number(valueDen),
    latencyMs:Number(delay),holdMs:Number(hold),quoteAgeLimitMs:Number(age),spreadLimitPoints:Number(spread),
    initialCashCents:Number(cash),feePerSideCents:Number(fee),adversePointsPerSide:Number(slip),
    rounding:'Independent nearest cent, ties away from zero; all D003 values exact. v3.1 rejects sub-cent gross.'},
  events, filledEntry:entry, openMark:ticks[0].bid,entryFloating,entryEquity,
  firstUnsupported:'Opening BBO and filled entry share a timestamp. v3.1 open consumes a prefilled price, cannot take an opening BBO mark, and enforces strictly increasing event timestamps.' ,
  otherUnsupported:['discretionary close events','quote observation after the position has closed','v3.1 does not generate or report floating equity for open fills'],
  exactSupportedMapping:d003, independent:run};
for(const [name,obj] of [['d003.json',d003],['d003-audit.json',audit]]){
  writeFileSync(join(out,name),JSON.stringify(obj,null,2)+'\n',{flag:'wx'});
}
console.log(JSON.stringify({original:hash(bytes),projected:hash(readFileSync(join(out,'d003.json'))),positionUnits:units,
  entryPoints:entry,stopExitPoints:run.fills[1].pricePoints,netCents:run.final.dailyNetCents}));
