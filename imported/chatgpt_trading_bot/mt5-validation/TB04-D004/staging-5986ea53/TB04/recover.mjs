import assert from 'node:assert/strict';
import { mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { spawnSync } from 'node:child_process';
import { isDeepStrictEqual } from 'node:util';
import { sha256 } from '../independent/quality.mjs';
import { parseMt5Deals } from '../independent/parity.mjs';
import { brokerClock } from '../independent/account.mjs';

const [root,out,reportA,reportB]=process.argv.slice(2);
const path=(...parts)=>resolve(root,...parts);
const json=(file)=>JSON.parse(readFileSync(file,'utf8').replace(/^\uFEFF/,''));
const write=(file,result)=>writeFileSync(file,JSON.stringify(result,null,2)+'\n',{flag:'wx'});
const hex=(file)=>sha256(readFileSync(file));
const decode=(bytes)=>bytes[0]===255&&bytes[1]===254?bytes.subarray(2).toString('utf16le'):bytes.toString('utf8');
const pin=(name,file,expected)=>{
  const found=hex(file);
  if(expected&&found!==expected.toLowerCase())throw Error(name+' SHA-256 mismatch');
  return {name,sha256:found,verification:expected?'prior pin matched':'observed digest; no prior independent pin'};
};
const buildRoot=path('evidence');
const original=path('independent');
const baselineLedger=join(original,'evidence','xauusd-observed-2017-12-07-13Z-8712ee3d.json');
const tickFile=join(original,'data','XAUUSD-2017-12-07-13Z.json');
const raw=join(original,'data','XAUUSD-2017-12-07.bi5');
const planFile=join(original,'data','xauusd-smoke-plan.json');
const artifact=[];
let step='setup';
const result={firstMismatch:null,artifacts:artifact,runs:[],reports:[]};

// An independent observer derives the whole mark trajectory from the quote
// tape and scripted intent times. The original ledger stores only summary marks.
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

function ledgerCompare(expected, actual) {
  for(const key of Object.keys(expected))if(!isDeepStrictEqual(expected[key],actual[key]))throw Error('First ledger mismatch: '+key);
}
try {
  mkdirSync(out,{recursive:true});
  const plan=json(planFile);
  const expected=json(baselineLedger);
  const expectedLedgerHash='71d0821757091844d1539c627d6dd867a85d1c8deb213bde5892872dfeae81a3';
  step='original historical pins';
  artifact.push(pin('archive BI5',raw,plan.data.rawSha256),pin('decoded quote tape',tickFile,plan.data.decodedSha256),
    pin('scripted replay plan',planFile,expected.planSha256),pin('scripted fill ledger',baselineLedger,expectedLedgerHash));
  step='original source and TAP';
  for(const name of ['README.md','fundednext-stellar-lite-2026-12-12.json','account.mjs','reservations.mjs','replay.mjs',
    'quality.mjs','parity.mjs','run.mjs','fundednext.mjs','decode_bi5.py','validation.test.mjs','Invoke-IsolatedTester.ps1',
    'Stage-DemoProfile.ps1','mt5-smoke-plan.json','evidence/offline-tests-20261212T140108Z.tap',
    'evidence/archived-mt5-import-check-2026-12-12.json'])artifact.push(pin(name,join(original,name)));
  const tap=readFileSync(join(original,'evidence','offline-tests-20261212T140108Z.tap'),'utf8');
  assert.match(tap,/# pass 24\s*\r?\n# fail 0/);
  step='historical compiler and native synthetic evidence';
  for(const dir of readdirSync(buildRoot).filter(s=>s.startsWith('compile-')).sort()){
    const folder=join(buildRoot,dir);
    const data=json(join(folder,'manifest.json'));
    for(const item of data.sha256)artifact.push(pin(dir+'/'+item.file,join(folder,item.file),item.hash));
    if(dir==='compile-20261212T133441368Z-03b789c1'){
      for(const item of data.sha256.filter(({file})=>/\.mq[5h]$/.test(file)))artifact.push(pin('src/'+item.file,path('src',item.file),item.hash));
    }
  }
  const nativeDir=join(buildRoot,'synthetic_mql5-20261212T133501405Z-7fdd5eba');
  const native=json(join(nativeDir,'manifest.json'));
  const compiled=json(join(buildRoot,'compile-20261212T133441368Z-03b789c1','manifest.json'));
  assert.ok(native.success && native.journal_markers.includes('TJ_RISK_SELFTEST checked=21 failed=0'));
  assert.equal(native.binary_sha256,compiled.sha256.find(x=>x.file.endsWith('.ex5')).hash);
  const nativeJournal=join(nativeDir,'Tester','logs','20261212.log');
  assert.match(decode(readFileSync(nativeJournal)),/TJ_RISK_SELFTEST checked=21 failed=0/);
  artifact.push(pin('historic native manifest',join(nativeDir,'manifest.json')),pin('historic native report',join(nativeDir,'harness.htm')),
    pin('historic native journal',nativeJournal));
  result.historicalNative={checks:21,failures:0,build:native.terminal_version,ex5Sha256:native.binary_sha256,mode:native.tester_model,
    scope:'Historical artifact only; no native run in TB04'};
  step='archived report A/B';
  const reportPins=json(join(original,'evidence','archived-mt5-import-check-2026-12-12.json'));
  const fromMs=Date.UTC(2020,0,1);
  const reportClock=brokerClock({fromMs,untilMs:Date.UTC(2030,0,1),offsets:[{fromMs,minutes:0}]});
  for(const [i,report] of [reportA,reportB].entries()){
    step='archived report '+(i+1);
    const info=pin(step,report,reportPins.reports[i].sha256);
    const n=parseMt5Deals(decode(readFileSync(report)),{clock:reportClock,symbol:'EURUSD',priceDigits:5,volumeDigits:2});
    assert.equal(n.fills.length,reportPins.reports[i].tradeDeals);
    assert.equal(n.cashEvents.length,reportPins.reports[i].nonTradeRows);
    assert.equal(n.feeColumnPresent,reportPins.reports[i].feeColumnPresent);
    result.reports.push({...info,deals:n.fills.length,cashRows:n.cashEvents.length,feeColumnPresent:n.feeColumnPresent,
      scope:'Import/schema check only; time offset and fill parity not established'});
  }
  const ticks=json(tickFile).ticks;
  const observed=observe(ticks,plan);
  assert.deepEqual(observed.fills,expected.fills);
  assert.deepEqual(observed.last,expected.final);
  assert.equal(observed.drawdown,expected.maxDrawdownCents);
  assert.equal(observed.peak,expected.peakEquityCents);
  const spreads=ticks.map(([,bid,ask])=>ask-bid);
  const duplicates=ticks.slice(1).filter((tick,i)=>tick[0]===ticks[i][0]).length;
  const repeatedQuotes=ticks.slice(1).filter((tick,i)=>tick[1]===ticks[i][1]&&tick[2]===ticks[i][2]).length;
  assert.equal(ticks.length,expected.quality.counts.observed);
  assert.equal(duplicates,expected.quality.equalTimestamps);
  assert.equal(repeatedQuotes,expected.quality.unchangedQuotes);
  assert.equal(ticks[0][0],expected.firstTimeMs);
  assert.equal(ticks.at(-1)[0],expected.lastTimeMs);
  assert.deepEqual({min:Math.min(...spreads),mean:spreads.reduce((a,b)=>a+b,0)/spreads.length,max:Math.max(...spreads)},expected.quality.spreadPoints);
  const markDigest=sha256(JSON.stringify(observed.marks));
  for(const name of ['rerun-A','rerun-B']){
    step=name;
    const dir=join(out,name);mkdirSync(dir);
    const suite=spawnSync(process.execPath,['--test','--test-reporter=tap',join(original,'validation.test.mjs')],{encoding:'utf8'});
    assert.equal(suite.status,0,'24-test suite did not pass');
    assert.match(suite.stdout,/# pass 24\s*\r?\n# fail 0/);
    writeFileSync(join(dir,'d002-tests.tap'),suite.stdout.replace(/file:\/\/\/[^\s)]+/g,'<source>'),{flag:'wx'});
    const dest=join(dir,'ledger.json');
    const p=spawnSync(process.execPath,[join(original,'run.mjs'),'replay',planFile,tickFile,raw,dest],{encoding:'utf8'});
    assert.equal(p.status,0,'Historical replay did not finish');
    const actual=json(dest);
    ledgerCompare(expected,actual);
    const hash=pin(name+' ledger',dest,expectedLedgerHash).sha256;
    const local=observe(ticks,plan);
    assert.equal(sha256(JSON.stringify(local.marks)),markDigest);
    write(join(dir,'comparison.json'),{suitePass:24,ledgerSha256:hash,perEventOracleSha256:markDigest,
      firstMismatch:null,tickCount:ticks.length,firstUtc:new Date(ticks[0][0]).toISOString(),
      lastUtc:new Date(ticks.at(-1)[0]).toISOString(),duplicates,repeatedQuotes,spreadPoints:expected.quality.spreadPoints,
      observedQuotes:ticks.length,scriptedActions:plan.commands.length,scriptedFills:actual.fills,
      totalCommissionCents:actual.fills.reduce((a,b)=>a+b.commissionCents,0),
      maximumDrawdownCents:actual.maxDrawdownCents,final:actual.final,
      oracleMarks:local.marks.length,fullOriginalMarkTapeAvailable:false});
    result.runs.push({name,suitePass:24,ledgerSha256:hash,perEventOracleSha256:markDigest});
  }
} catch(error) {
  const specific=error.code==='ENOENT'?'missing artifact':error.code==='EACCES'?'inaccessible artifact':
    String(error.message).split(/\r?\n/)[0].replace(/\b[A-Z]:[\\/].*/i,'<local-path>');
  result.firstMismatch={step,detail:specific};
  process.exitCode=1;
}
write(join(out,'recovery.json'),result);
console.log(JSON.stringify({artifacts:artifact.length,runs:result.runs.length,reports:result.reports.length,
  historicalNative:result.historicalNative?.checks,firstMismatch:result.firstMismatch}));
