import { writeFileSync } from 'node:fs';
import { replay } from '../TB04/replay-core.mjs';
import { runTape,quickStrike } from '../TB04/corrections.mjs';
import { defaults,cases,action } from '../TB04/fixture.mjs';
import assert from 'node:assert/strict';

const T=Date.parse('2030-01-08T10:00:00Z'), start=T-2*86400000;
const quote=(at,bid,ask)=>({timeMs:T+at,bid,ask,origin:'generated'});
const config={...defaults,clock:{fromMs:start,untilMs:T+3*86400000,offsets:[{fromMs:start,minutes:0}]},
  pointValueNumerator:10,pointValueDenominator:1,slippagePoints:3,commissionPerUnitCents:70,minHoldMs:60000};
const results=[];
for(const side of ['buy','sell']){
  const long=side==='buy', id=long?'lock-long':'lock-short';
  const ticks=long?[quote(0,109987,109997),quote(5000,109890,109900),quote(20000,110020,110030)]:
    [quote(0,110003,110013),quote(5000,110100,110110),quote(20000,109980,109990)];
  const commands=[{timeMs:T,type:'open',id,side,units:1,stop:long?109900:110100},{timeMs:T+2000,type:'close',id}];
  const run=replay({ticks,commands,config});
  assert.deepEqual(run.fills.map(x=>x.pricePoints),[110000,long?109887:110113]);
  assert.equal(run.fills[1].timeMs,T+5000);
  assert.equal(run.final.balanceCents,498730);
  results.push({case:'LOCK',side,ticks,commands,config,ledger:run,entryEquityCents:499800,
    entryBbo:'Synthetic augmentation: LOCK specifies filled entry and not the opening BBO'});
}
const previous={...cases[0],commands:[cases[0].commands[0],action(2000,'close',{id:'long'}),cases[0].commands[1]]};
const prior=runTape(previous);
assert.deepEqual(prior.fills.map(x=>x.pricePoints),[110006,109908]);
results.push({case:'D003 EURUSD',ledger:prior,entryEquityCents:499989,unchangedFrozenFixture:true});
const boundary=[{id:'fast',openedMs:T,closedMs:T+10000,profitCents:4000},
  {id:'exact',openedMs:T+60000,closedMs:T+90000,profitCents:1000},
  {id:'slow',openedMs:T+120000,closedMs:T+210000,profitCents:5000}];
const inherited=quickStrike(boundary);
assert.deepEqual(inherited.percentRange,[40,50]);
const lower=quickStrike(boundary.map(d=>d.id==='exact'?{...d,closedMs:d.closedMs+1}:d));
assert.equal(lower.status,'threshold');
const [strict,inclusive]=inherited.percentRange;
const definiteWarning=strict>=20, definiteThreshold=strict>=30;
assert.deepEqual([definiteWarning,definiteThreshold],[true,true]);
writeFileSync(process.argv[2],JSON.stringify({runtime:process.version,results,quickStrike:{raw:boundary,strict,inclusive,
  inherited,definiteWarning,definiteThreshold,knownLimit:'Inherited API returns unresolved status alone; the D005 adapter derives independent flags from its lower bound.'}},null,2)+'\n',{flag:'wx'});
