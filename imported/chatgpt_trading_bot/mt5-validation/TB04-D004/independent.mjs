import { readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import assert from 'node:assert/strict';
import { action,cases,cycle,defaults,instruments,quote,time } from '../TB04/fixture.mjs';
import { admission, digest, quickStrike,runTape } from '../TB04/corrections.mjs';

const folder=process.argv[2];
const write=(name,value)=>writeFileSync(join(folder,name),JSON.stringify(value,null,2)+'\n',{flag:'wx'});
const gapCases=cases.map(c=>({...c,commands:[c.commands[0],action(2000,'close',{id:c.commands[0].id}),c.commands[1]]}));
const disconnect={...gapCases[0],ticks:[quote(0,110000,110004),quote(5000,109910,109930),quote(5500,0,0),
  quote(6000,109905,109920),quote(6500,110020,110024)],commands:[gapCases[0].commands[0],action(1000,'disconnect'),action(5200,'connect')]};
const expected=gapCases.map(c=>{
  const r=runTape(c);
  const start=c.ticks[0];
  const fill=r.fills[0];
  const scale=instruments[c.symbol];
  const points=(c.side==='buy'?start.bid-fill.pricePoints:fill.pricePoints-start.ask);
  const mark=Math.sign(points)*Math.floor(Math.abs(points)*scale.pointValueNumerator/scale.pointValueDenominator+0.5);
  return {symbol:c.symbol,side:c.side,entry:{...fill,equityCents:fill.balanceCents+mark},protective:r.fills[1],
    final:r.final,discretionary:r.journal.find(x=>x.reason==='discretionary-hold')};
});
const timestamps=[29999,30000,30001].map(ms=>{
  const q={...cycle[0],closedMs:cycle[0].openedMs+ms},deals=[q,...cycle.slice(1)];
  return {openedMs:q.openedMs,closedMs:q.closedMs,openedUtc:new Date(q.openedMs).toISOString(),
    closedUtc:new Date(q.closedMs).toISOString(),elapsedMs:ms,strictProfitPercent:ms<30000?40:0,
    inclusiveProfitPercent:ms<=30000?40:0,independent:quickStrike(deals)};
});
const valid={nowMs:time,tick:{timeMs:time,bid:110000,ask:110004},barCloseMs:time,maxAgeMs:1000,pipPoints:10,
  conversion:1,connected:true,reconciled:true,forcedLiquidation:false,tester:true};
const admissions=['signal','keepalive'].map(path=>({
  path,offline:admission(path,{...valid,connected:false}).allowed,
  stale:admission(path,{...valid,tick:{...valid.tick,timeMs:time-301000}}).allowed,
  future:admission(path,{...valid,tick:{...valid.tick,timeMs:time+1}}).allowed,
}));
const dc=runTape(disconnect);
assert.equal(dc.fills[1].timeMs,time+6000);
const quickLoss={id:'quick-loss',openedMs:time,closedMs:time+5000,profitCents:-10000};
const first=quickStrike(cycle);
assert.equal(first.percent,40);
write('frozen-scenarios.json',{fixtureSha256:digest(readFileSync(new URL('../TB04/fixture.mjs',import.meta.url))),
  config:{initialBalanceCents:500000,feesPerSideCents:5,slippagePoints:2,latencyMs:0,minHoldMs:60000,lotSize:0.01},
  instruments,gapCases,disconnect,cycle,quickLoss,rawBoundary:timestamps.map(({openedMs,closedMs,elapsedMs})=>({openedMs,closedMs,elapsedMs})),time});
write('independent-results.json',{source:'Node directly executed the TB04 independent overlay',
  expected,disconnect:{fills:dc.fills,invalidQuote:dc.journal.find(x=>x.event==='invalid-quote')},admissions,
  quickStrike:first,withQuickLoss:quickStrike([...cycle,quickLoss]),timestamps,initialBalanceCents:defaults.initialBalanceCents});
