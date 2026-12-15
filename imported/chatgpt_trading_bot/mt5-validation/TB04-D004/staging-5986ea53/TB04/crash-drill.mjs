import assert from 'node:assert/strict';
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { spawnSync } from 'node:child_process';
import { recovery, admitAndReserve } from './corrections.mjs';
import { order, time } from './fixture.mjs';

const moduleURL=new URL('./corrections.mjs',import.meta.url).href;
const fixtureURL=new URL('./fixture.mjs',import.meta.url).href;
const script=`
import { recovery } from ${JSON.stringify(moduleURL)};
import { order, time } from ${JSON.stringify(fixtureURL)};
import { writeFileSync } from 'node:fs';
const [,state,receipt,point]=process.argv;
const store=recovery(state);
store.initialize();
store.reconcile({connected:true,complete:true,throughMs:time,records:[]});
store.reserve(order);
store.markUncertain(order.id);
if(point==='after')writeFileSync(receipt,JSON.stringify([{...order,status:'open',pendingUntilMs:null}]),{flush:true,flag:'wx'});
process.exit(71);
`;
const report=[];
for(const waitPoint of ['before','after']){
  const folder=mkdtempSync(join(tmpdir(),'tb04-crash-'));
  const state=join(folder,'reservation.json'),receipt=join(folder,'venue-receipt.json');
  const child=spawnSync(process.execPath,['--input-type=module','-e',script,state,receipt,waitPoint],{encoding:'utf8'});
  assert.equal(child.status,71,'Fault child did not exit at the injected checkpoint');
  const restarted=recovery(state);
  assert.equal(restarted.inspect().intents[0].phase,'uncertain');
  const ctx={nowMs:time+5000,connected:true,reconciled:true,forcedLiquidation:false,
    tick:{timeMs:time+5000,bid:110000,ask:110004},barCloseMs:time,maxAgeMs:1000,pipPoints:10,conversion:1,tester:true};
  for(const path of ['signal','keepalive'])assert.throws(()=>admitAndReserve(restarted,path,ctx,order),/Reconciliation required/);
  const snap={throughMs:time+5000,complete:true,connected:true};
  if(waitPoint==='before'){
    assert.throws(()=>restarted.reconcile({...snap,records:[{...order,status:'never-seen'}]}),/Uncertain/);
    restarted.reconcile({...snap,records:[{...order,status:'final'}]});
  }else{
    restarted.reconcile({...snap,records:JSON.parse(readFileSync(receipt,'utf8'))});
  }
  for(const path of ['signal','keepalive']){
    assert.throws(()=>admitAndReserve(restarted,path,{...ctx,forcedLiquidation:true},{...order,id:'new'}),/Admission blocked/);
    assert.throws(()=>admitAndReserve(restarted,path,{...ctx,connected:false},{...order,id:'new'}),/Admission blocked/);
    if(path==='keepalive')restarted.reconcile({...snap,records:waitPoint==='before'?[]:JSON.parse(readFileSync(receipt,'utf8'))});
    assert.throws(()=>admitAndReserve(restarted,path,ctx,order),/Duplicate/);
  }
  report.push({processExit:child.status,checkpoint:'crash '+waitPoint+' simulated fill',
    reconciledPhase:restarted.inspect().intents[0].phase,entryPathsFenced:['signal','keepalive'],duplicateRejected:true});
}
console.log(JSON.stringify({test:'supplemental actual process exits',runs:report},null,2));
