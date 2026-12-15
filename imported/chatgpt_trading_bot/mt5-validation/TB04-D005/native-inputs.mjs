import { readFileSync,writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { createHash } from 'node:crypto';
import assert from 'node:assert/strict';

const [result,destination]=process.argv.slice(2);
const data=JSON.parse(readFileSync(result));
const digest=text=>createHash('sha256').update(text).digest('hex');
const expected=[];
for(const item of data.results.filter(x=>x.case==='LOCK')){
  const timeline=[
    ...item.ticks.map(q=>[q.timeMs,'quote',q.bid,q.ask,1,1,1,0]),
    ...item.commands.map(c=>[c.timeMs,c.type==='close'?'discretionary':c.type,0,0,1,1,1,c.stop??0]),
  ].sort((a,b)=>a[0]-b[0]||Number(b[1]==='quote')-Number(a[1]==='quote'));
  const tape=timeline.map(x=>x.join(',')).join('\n')+'\n';
  const rows=item.ledger.fills.map(f=>[f.timeMs,f.reason==='stop'?'stop':'open',f.pricePoints,f.commissionCents,
    f.profitCents,f.balanceCents,f.reason==='stop'?f.balanceCents:item.entryEquityCents]);
  assert.equal(rows.length,2);
  const header='time_ms,event,price_points,fee_cents,pnl_cents,balance_cents,equity_cents\n';
  const ledger=header+rows.map(x=>x.join(',')).join('\n')+'\n';
  writeFileSync(join(destination,'tb04-005-lock-'+item.side+'.csv'),tape,{flag:'wx'});
  writeFileSync(join(destination,'tb04-005-expected-'+item.side+'.csv'),ledger,{flag:'wx'});
  expected.push({side:item.side,tapeSha256:digest(tape),expectedLedgerSha256:digest(ledger),rows});
}
writeFileSync(join(destination,'manifest.json'),JSON.stringify({status:'PREPARED',engine:'single strategy-free paper scenario mirrored',
  nativeExecuted:false,events:expected,requiredFaultResults:{
    reservationFailure:'No open emitted',failedOpenCommit:'No committed open emitted; existing journal fences restart',
    failedCloseCommit:'No committed close emitted; existing journal fences restart',
    recoveredUncertainClose:'No automatic replay of close',staleBackup:'Never consulted',
    missingExecutableQuote:'No fill; queued protection until executable quote'
  }},null,2)+'\n',{flag:'wx'});
