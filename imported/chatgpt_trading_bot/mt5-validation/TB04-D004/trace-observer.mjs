import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync,writeFileSync} from 'node:fs';

function observe(ticks,plan) {
  const cfg=plan.replay;
  let balance=cfg.initialBalanceCents, peak=balance, drawdown=0, position=null, quote, last;
  let command=0;
  const fills=[],marks=[];
  const cash=(p,units)=>Math.sign(p)*Math.floor(Math.abs(p)*units*cfg.pointValueNumerator/cfg.pointValueDenominator+0.5);
  function mark(timeMs,kind) {
    const floating=position?cash(position.side==='buy' ? quote[1]-position.price : position.price-quote[2],position.units):0;
    const equity=balance+floating;
    peak=Math.max(peak,equity);drawdown=Math.max(drawdown,peak-equity);
    last={timeMs,balanceCents:balance,floatingCents:floating,equityCents:equity,dailyNetCents:equity-cfg.initialBalanceCents};
    marks.push([kind,timeMs,balance,floating,equity]);
  }
  function execute(cmd) {
    const enter=cmd.type==='open';
    assert.ok(quote && cmd.timeMs-quote[0]<=cfg.maxQuoteAgeMs);
    assert.ok(enter?!position:position?.id===cmd.id);
    if(enter)assert.ok(quote[2]-quote[1]<=cfg.maxSpreadPoints);
    const side=enter?cmd.side:(position.side==='buy'?'sell':'buy');
    const price=side==='buy'?quote[2]+cfg.slippagePoints:quote[1]-cfg.slippagePoints;
    const units=enter?cmd.units:position.units;
    const profitCents=enter?0:cash((price-position.price)*(position.side==='buy'?1:-1),units);
    const commissionCents=-units*cfg.commissionPerUnitCents;
    balance+=profitCents+commissionCents;
    fills.push({timeMs:cmd.timeMs,id:cmd.id,side,effect:enter?'in':'out',units,pricePoints:price,
      commissionCents,profitCents,swapCents:0,feeCents:0,balanceCents:balance,reason:'scheduled'});
    position=enter?{...cmd,price}:null;
    mark(cmd.timeMs,'script');
  }
  for(const tick of ticks) {
    while(command<plan.commands.length&&plan.commands[command].timeMs<tick[0])execute(plan.commands[command++]);
    quote=tick;
    if(position)assert.ok(position.side==='buy'?tick[1]>position.stop:tick[2]<position.stop,'Unexpected stop');
    mark(tick[0],'quote');
  }
  while(command<plan.commands.length)execute(plan.commands[command++]);
  return {fills,marks,last,balance,peak,drawdown};
}

const [quotes,plan,prior,output]=process.argv.slice(2);
const read=file=>JSON.parse(readFileSync(file,'utf8').replace(/^\uFEFF/,''));
const original=read(prior);
const out=observe(read(quotes).ticks,read(plan));
const hash=createHash('sha256').update(JSON.stringify(out.marks)).digest('hex');
assert.equal(hash,original.perEventOracleSha256);
assert.equal(out.marks.length,original.oracleMarks);
assert.deepEqual(out.fills,original.scriptedFills);
assert.deepEqual(out.last,original.final);
assert.equal(out.drawdown,original.maximumDrawdownCents);
const csv='event_origin,utc_ms,balance_cents,floating_cents,equity_cents\n'+out.marks.map(row=>row.join(',')).join('\n')+'\n';
writeFileSync(output,csv,{flag:'wx'});
console.log(JSON.stringify({marks:out.marks.length,hash,first:out.marks[0],last:out.marks.at(-1)}));
