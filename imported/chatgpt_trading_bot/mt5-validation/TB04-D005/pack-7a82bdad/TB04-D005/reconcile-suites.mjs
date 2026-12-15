import {readFileSync,writeFileSync} from 'node:fs';
import assert from 'node:assert/strict';

const [audit, earlier, out]=process.argv.slice(2);
const log=readFileSync(audit,'utf8').replace(/^\uFEFF/,'').split(/\r?\n/);
const old=JSON.parse(readFileSync(earlier,'utf8').replace(/^\uFEFF/,''));
const modes={original:[],v1:[],v2:[]};
let mode;
for(const line of log){
  if(line.startsWith('### ')){mode=line.slice(4);continue;}
  if(!mode)continue;
  const row=/^(original|probe) \| (.*?) \| (PASS|FAIL|ERROR) \| (.*)$/.exec(line);
  if(row)modes[mode].push({suite:row[1],name:row[2],result:row[3],value:row[4]});
}
const specs=[
['NaN bid','reject quote','fail_closed bid=NaN'],
['NaN commission','reject commission','fail_closed commission=NaN'],
['infinite conversion','reject conversion','fail_closed conversion=+Infinity'],
['zero pip','refuse cleanly','fail_closed pip=0',[12]],
['XAUUSD','reject outside FX universe','exposure_check XAUUSD'],
['USDUSD','reject same currency pair','exposure_check USDUSD'],
['EURUSD','admit supported FX pair','exposure_check EURUSD'],
['future quote','deny entry','entry_allowed_now age=-1s',[8]],
['future bar','deny entry','entry_allowed_now bar=now+1s',[9]],
['valid time','allow current inputs','entry_allowed_now age=1s'],
['zero conversion','refuse zero','Account.can_enter conversion=0',[11]],
['freeze','restore frozen reason and deny entry','Store.save/load frozen reason'],
['version','deny unknown schema','Store.load schema=909',[18]],
['balance','deny corrupt nonfinite cash','Store.load NaN balance'],
['field','deny missing field cleanly','Store.load missing acted'],
['invalid broker volume','halt reconciliation','reconcile supplies NaN lots',[19]],
['floating kill','deny new entry while flatten due','Account.check then can_enter'],
['40pct','warn and threshold on profit','one +40 fast, four +15 slow',[20]],
['20pct','warn without threshold','one +20 fast, four +20 slow'],
['quick loss','ignore loss and do not flag','-5 fast and +5 slow',[21]],
['10pct','no warning','+10 fast and +90 slow'],
];
const oldSpecs=[
['can_close +2s EURUSD','deny early discretionary'],['can_close +5s EURUSD','allow protective even before 60s'],
['can_close +2s USDJPY','deny early discretionary'],['can_close +5s USDJPY','allow protective even before 60s'],
['entry_allowed_now offline','deny'],['entry_allowed_now age 301s','deny'],['entry_allowed_now missing age','deny'],
['entry_allowed_now negative age','deny'],['entry_allowed_now future bar','deny'],['fail_closed bid=ask=0','deny'],
['fail_closed NaN conversion','deny'],['fail_closed pip=0','deny cleanly'],
['failed fsync then load and enter same ID','deny replay'],['committed ID then load and enter','deny replay'],
['failed rename and state reload','fence'],['malformed primary with backup','fence'],
['malformed primary and backup','fence'],['Store.load schema=999','fence'],['reconcile ID/lots only versus richer state','detect missing identity fields'],
['Account quick +40 fast and four +15 slow','40% profit and threshold'],['fast negative profit','exclude quick loss'],
];
assert.equal(old.checks.length,21);
const W=old.checks.map((row,i)=>({id:'W'+String(i+1).padStart(2,'0'),input:oldSpecs[i][0],
  expect:oldSpecs[i][1],...row,relatedA:[]}));
const A=specs.map(([label,expect,input,map=[]],i)=>{
  const id='A'+String(i+1).padStart(2,'0');
  const rows=Object.fromEntries(Object.entries(modes).map(([v,all])=>[v,all.filter(r=>r.suite==='probe')[i]]));
  assert.ok(rows.original.name.includes(label));
  for(const index of map)W[index-1].relatedA.push(id);
  return {id,input,expect,relatedW:map.map(k=>W[k-1].id),scope:map.length?(i===2||i===10||i===12||i===15?'related, different inputs/interfaces':'matching behaviour; see input'):'no one-to-one match',actual:rows};
});
const suites=Object.fromEntries(Object.entries(modes).map(([version,rows])=>{
  const original=rows.filter(row=>row.suite==='original');
  const probes=rows.filter(row=>row.suite==='probe');
  assert.equal(original.length,29);assert.equal(probes.length,21);
  return [version,{original,probes,passOriginal:original.filter(r=>r.result==='PASS').length}];
}));
writeFileSync(out,JSON.stringify({W,A,suites,notes:'W01-W21 and A01-A21 are stable report-local IDs assigned in observed order. The attached check.py and earlier Windows harness did not share a suite.'},null,2)+'\n',{flag:'wx'});
