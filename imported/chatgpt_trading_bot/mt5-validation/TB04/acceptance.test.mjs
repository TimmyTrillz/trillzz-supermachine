import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { brokerClock } from '../independent/account.mjs';
import { replay as oldReplay } from '../independent/replay.mjs';
import { stellarLite } from '../independent/fundednext.mjs';
import { z, time, utc, server, instruments, defaults, quote, action, cases, order, cycle } from './fixture.mjs';

const target = process.env.TB04_TARGET === 'corrected' ? await import('./corrections.mjs') : {};
const tape = target.runTape ?? ((scenario) => oldReplay({
  ticks:scenario.ticks, commands:scenario.commands, config:{...defaults,...instruments[scenario.symbol]},
}));
const fresh = () => mkdtempSync(join(tmpdir(),'tb04-fixture-'));
const state = (folder, io) => {
  assert.equal(typeof target.recovery, 'function', 'Execution-state reconciliation is absent');
  return target.recovery(join(folder,'state.json'), io);
};
const snap = (records=[]) => ({ throughMs:time+5000, connected:true, complete:true, records });
const venue = (fields={}) => ({ ...order, status:'open', pendingUntilMs:null, ...fields });
const openState = (s) => { s.initialize(); s.reconcile(snap()); };

for (const c of cases) test(c.symbol + ' protective stop precedes a 60s discretionary hold and charges both sides', () => {
  const withEarlyClose = { ...c, commands: [c.commands[0], action(2000,'close',{id:c.commands[0].id}),c.commands[1]] };
  const result = tape(withEarlyClose, { minHoldMs:60000, latencyMs:0 });
  assert.deepEqual(result.fills.map((f)=>f.pricePoints),c.expected);
  assert.equal(result.fills[1].timeMs,time+5000);
  assert.equal(result.fills[1].reason,'stop');
  assert.equal(result.fills[1].profitCents,c.grossCents);
  assert.deepEqual(result.fills.map((f)=>f.commissionCents),[-5,-5]);
  assert.equal(result.final.balanceCents,500000+c.grossCents-10);
  assert.equal(result.final.floatingCents,0);
});

test('disconnect and invalid zero quote do not fill; recovery uses first executable price', () => {
  const c={ ...cases[0], ticks:[quote(0,110000,110004),quote(5000,109910,109930),quote(5500,0,0),
    quote(6000,109905,109920),quote(6500,110020,110024)],
    commands:[cases[0].commands[0],action(1000,'disconnect'),action(5200,'connect')] };
  const r=tape(c);
  assert.equal(r.fills.length,2);
  assert.equal(r.fills[1].timeMs,time+6000);
  assert.equal(r.fills[1].pricePoints,109903);
});

test('reservation write, rename and read failures fence both entry routes',()=>{
  for(const failure of ['write','rename','read']){
    let fault;
    const s=state(fresh(),(stage)=>{if(stage===fault)throw Error('injected '+stage)});
    openState(s);
    fault=failure;
    assert.throws(()=>s.reserve(order),new RegExp('injected '+failure));
    fault=undefined;
    assert.throws(()=>s.reserve({...order,id:'another'},{path:'keepalive'}),/reconcil/i);
    s.reconcile(snap());
    assert.doesNotThrow(()=>s.reserve(order));
  }
});

test('restart before submission and after simulated fill reconciles identity and tombstones',()=>{
  const p=fresh();
  let s=state(p);
  openState(s);
  s.reserve(order);
  s=state(p);
  assert.throws(()=>s.reserve({...order,id:'another'}),/reconcil/i);
  s.reconcile(snap([{...order,status:'never-seen'}]));
  assert.throws(()=>s.reserve(order),/duplicate/i);
  s.reconcile(snap());
  const next={...order,id:'intent-b'};
  s.reserve(next);
  s.markUncertain(next.id);
  s=state(p);
  assert.throws(()=>s.reconcile(snap()),/unresolved/i);
  assert.throws(()=>s.reconcile(snap([{...next,status:'never-seen'}])),/uncertain/i);
  s.reconcile(snap([venue({id:next.id})]));
  assert.equal(s.inspect().intents.find(x=>x.id===next.id).phase,'open');
  assert.throws(()=>s.reserve(next,{path:'keepalive'}),/duplicate/i);
});

test('reconciliation checks actual side, lots, stops, pending expiries and unknown active IDs',()=>{
  const s=state(fresh());openState(s);s.reserve(order);s.markUncertain(order.id);
  for(const fields of [{side:'sell'},{lotsMicros:20000},{stop:109974},{symbol:'USDJPY'},{id:'unknown'}]){
    assert.throws(()=>s.reconcile(snap([venue(fields)])),/mismatch|unresolved|unknown/i);
  }
  assert.throws(()=>s.reconcile(snap([venue({status:'pending',pendingUntilMs:time+45000})])),/expiry/i);
  assert.throws(()=>s.reconcile(snap([venue({status:'pending',pendingUntilMs:time+1000})])),/expiry/i);
  s.reconcile(snap([venue({status:'pending',pendingUntilMs:order.pendingUntilMs})]));
  assert.equal(s.inspect().intents[0].phase,'pending');
  s.reconcile(snap([venue()]));
  assert.equal(s.inspect().intents[0].phase,'open');
});

test('wrong schema, corrupt checksum and non-finite risk cannot be silently reset',()=>{
  const p=fresh();const s=state(p);openState(s);
  assert.throws(()=>s.reserve({...order,riskCents:NaN}),/risk/i);
  const path=join(p,'state.json');
  const previous=readFileSync(path,'utf8');
  writeFileSync(path,'{"payload":');
  assert.throws(()=>state(p).inspect(),/JSON|corrupt/i);
  writeFileSync(path,previous.replace('"sha256":"','"sha256":"0'));
  assert.throws(()=>state(p).inspect(),/checksum/i);
  const content=JSON.parse(previous);
  const hash=target.digest;
  const payload=JSON.stringify({...JSON.parse(content.payload),version:999});
  writeFileSync(path,JSON.stringify({payload,sha256:hash(payload)}));
  assert.throws(()=>state(p).inspect(),/schema/i);
});

test('all admission routes reject forced liquidation, stale or future ticks, future bars and invalid valuation',()=>{
  assert.equal(typeof target.admission,'function','One shared entry gate is absent');
  const valid={ nowMs:time, connected:true, reconciled:true, forcedLiquidation:false,
    tick:{timeMs:time,bid:110000,ask:110004}, barCloseMs:time, maxAgeMs:1000,
    pipPoints:10, conversion:1, tester:true };
  const failures=[
    {connected:false},{reconciled:false},{forcedLiquidation:true},{barCloseMs:time+1},
    {tick:{...valid.tick,timeMs:time-1001}},{tick:{...valid.tick,timeMs:time+1}},
    {tick:{...valid.tick,bid:0}},{pipPoints:0},{pipPoints:NaN},{conversion:0},{conversion:NaN},
  ];
  for(const path of ['signal','keepalive']) {
    assert.equal(target.admission(path,valid).allowed,true);
    for(const patch of failures)assert.equal(target.admission(path,{...valid,...patch}).allowed,false);
  }
  assert.equal(target.admission('unrecognised',valid).allowed,false);
});

test('Quick Strike is profit-weighted, ignores losses, treats 20/30% exactly and fences exact 30s',()=>{
  assert.equal(typeof target.quickStrike,'function','Cycle-level Quick Strike ledger is absent');
  const quickLoss={id:'loss',openedMs:time,closedMs:time+3000,profitCents:-50000};
  const result=target.quickStrike([...cycle,quickLoss]);
  assert.equal(result.percent,40);assert.equal(result.status,'threshold');
  const q=cycle[0],slow=cycle[1];
  assert.equal(target.quickStrike([{...q,profitCents:2000},{...slow,profitCents:8000}]).status,'warning');
  assert.equal(target.quickStrike([{...q,profitCents:3000},{...slow,profitCents:7000}]).status,'threshold');
  const exact=target.quickStrike([{...q,closedMs:time+30000},...cycle.slice(1)]);
  assert.equal(exact.status,'unresolved');assert.deepEqual(exact.percentRange,[0,40]);
  assert.equal(target.quickStrike([quickLoss]).status,'no-positive-profit');
});

test('Quick Strike restart recreates the same cycle and reset excludes earlier profit',()=>{
  assert.equal(typeof target.quickStrike,'function','Cycle-level Quick Strike ledger is absent');
  const p=join(fresh(),'deals.json');
  writeFileSync(p,JSON.stringify(cycle));
  const restored=JSON.parse(readFileSync(p,'utf8'));
  assert.deepEqual(target.quickStrike(restored),target.quickStrike(cycle));
  assert.equal(target.quickStrike([...restored,restored[0]]).percent,40);
  assert.throws(()=>target.quickStrike([...restored,{...restored[0],profitCents:1}]),/conflict/i);
  assert.equal(target.quickStrike(restored,{cycleFromMs:time+100000,cycleUntilMs:time+200000}).status,'no-positive-profit');
});

test('cohort rules and explicit broker wall mappings survive midnight and both DST changes',()=>{
  const c=brokerClock(server);
  assert.equal(c.dayAt(z('2025-03-29T21:59:59')).key,'2025-03-29');
  assert.equal(c.dayAt(z('2025-03-29T22:00:00')).key,'2025-03-30');
  for(const [day,hours] of [['2025-03-30',23],['2025-10-26',25]]) {
    const d=c.dayAt(z(day+'T12:00:00'));assert.equal((d.untilMs-d.fromMs)/3600000,hours);
  }
  assert.equal(c.utcFromWallMs(z('2025-03-30T02:59:59')),z('2025-03-30T00:59:59'));
  assert.equal(c.utcFromWallMs(z('2025-03-30T04:00:00')),z('2025-03-30T01:00:00'));
  assert.throws(()=>c.utcFromWallMs(z('2025-03-30T03:30:00')),/Ambiguous|uncovered/);
  assert.throws(()=>c.utcFromWallMs(z('2025-10-26T03:30:00')),/Ambiguous|uncovered/);
  assert.equal(c.utcFromWallMs(z('2025-10-26T04:00:00')),z('2025-10-26T02:00:00'));
  const rule={phase:'phase1',initialBalanceCents:500000,eaEntitlement:true,maxLossAddOn:false,payoutOption:'standard'};
  assert.equal(stellarLite({...rule,purchaseOrResetDate:'2026-10-11'}).tradingDays,5);
  assert.equal(stellarLite({...rule,purchaseOrResetDate:'2026-10-12'}).tradingDays,2);
});

test('tester TimeGMT is never UTC without an explicit wall-clock mapping',()=>{
  assert.equal(typeof target.testerUtc,'function','Explicit tester time boundary is absent');
  const wall=z('2025-03-30T04:00:00');
  assert.throws(()=>target.testerUtc(wall),/mapping/i);
  assert.equal(target.testerUtc(wall,brokerClock(server)),z('2025-03-30T01:00:00'));
});

test('matched paper comparison fails on a single fill price or changed ordered tape hash',()=>{
  assert.equal(typeof target.comparePaper,'function','Paper parity evidence gate is absent');
  const fills=[{timeMs:time,side:'buy',pricePoints:110006},{timeMs:time+5000,side:'sell',pricePoints:109908}];
  const plan='a'.repeat(64),quoteSha='b'.repeat(64);
  const expected={plan,quoteSha,fills};
  assert.equal(target.comparePaper(expected,structuredClone(expected)).matched,true);
  assert.equal(target.comparePaper(expected,{...expected,fills:[fills[0],{...fills[1],pricePoints:109909}]}).matched,false);
  assert.equal(target.comparePaper(expected,{...expected,quoteSha:'c'.repeat(64)}).matched,false);
});
