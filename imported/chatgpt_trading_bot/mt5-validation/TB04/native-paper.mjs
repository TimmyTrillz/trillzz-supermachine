import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { cases, defaults, instruments, action } from './fixture.mjs';
import { comparePaper, digest, runTape } from './corrections.mjs';

const [mode,folder,nativeDirectory]=process.argv.slice(2);
const file=(name)=>join(folder,name);
const write=(name,value)=>writeFileSync(file(name),value,{flag:'wx'});
const writeJson=(name,value)=>write(name,JSON.stringify(value,null,2)+'\n');
const fillHeader=['timeMs','id','side','effect','units','pricePoints','commissionCents','profitCents','swapCents','feeCents','balanceCents','reason'];
const numberFields=new Set(fillHeader.filter((key)=>!['id','side','effect','reason'].includes(key)));
const positive=[];

if(mode==='prepare'){
  mkdirSync(folder);
  for(const c of cases){
    const spec=instruments[c.symbol];
    const scenario={...c,commands:[c.commands[0],action(2000,'close',{id:c.commands[0].id}),c.commands[1]]};
    const timeline=[
      ...scenario.ticks.map((x)=>[x.timeMs,'tick',x.bid,x.ask,0,0,'-','-']),
      ...scenario.commands.map((x)=>[x.timeMs,x.type,0,0,x.units??0,x.stop??0,x.id,x.side??'-']),
    ].sort((a,b)=>a[0]-b[0]||Number(b[1]==='tick')-Number(a[1]==='tick'));
    const config=[c.symbol,spec.digits,spec.pipPoints,spec.unitsPerLot,spec.pointValueNumerator,spec.pointValueDenominator,
      defaults.initialBalanceCents,defaults.commissionPerUnitCents,defaults.slippagePoints,0,60000,
      defaults.maxQuoteAgeMs,defaults.maxSpreadPoints];
    const prefix='tb04-paper-'+c.symbol;
    const source=[config,...timeline].map(row=>row.join(',')).join('\n')+'\n';
    const echo=timeline.map(row=>row.join(',')).join('\n')+'\n';
    write(prefix+'.csv',source);
    const plan=digest(source);
    const quoteSha=digest(echo);
    const expected=runTape(scenario,{minHoldMs:60000,latencyMs:0});
    const record={symbol:c.symbol,plan,quoteSha,config,orderedEvents:timeline.length,initialBalanceCents:defaults.initialBalanceCents,
      fills:expected.fills,final:expected.final};
    writeJson(prefix+'-expected.json',record);
    const same={plan,quoteSha,fills:structuredClone(record.fills)};
    const changed=structuredClone(same);changed.fills[1].pricePoints++;
    const good=comparePaper(record,same);
    const bad=comparePaper(record,changed);
    if(!good.matched||bad.matched)throw Error('Comparator control failed');
    positive.push({symbol:c.symbol,positiveFixture:good,deliberatelyWrongExitPoint:bad});
  }
  writeJson('controls.json',{source:'Node paper-ledger controls; no native execution',comparisons:positive});
}else if(mode==='verify'){
  for(const {symbol} of cases){
    const prefix='tb04-paper-'+symbol;
    const expected=JSON.parse(readFileSync(file(prefix+'-expected.json')));
    const text=(name)=>readFileSync(join(nativeDirectory,name),'utf8').replace(/\r\n/g,'\n');
    const echo=text(prefix+'-echo.csv');
    const rows=text(prefix+'-fills.csv').trimEnd().split('\n').map(row=>row.split(','));
    if(rows.shift()?.join(',')!==fillHeader.join(',')||rows.some(row=>row.length!==fillHeader.length))throw Error('Bad paper fill format');
    const fills=rows.map(row=>Object.fromEntries(row.map((v,i)=>[fillHeader[i],numberFields.has(fillHeader[i])?Number(v):v])));
    const configRead=text(prefix+'-config.csv');
    const verdict=comparePaper(expected,{plan:digest(configRead+echo),quoteSha:digest(echo),fills});
    positive.push({symbol,...verdict});
  }
  console.log(JSON.stringify(positive));
  if(positive.some(x=>!x.matched))process.exitCode=1;
}else{
  throw Error('Use prepare <new-folder> or verify <prepared-folder> <native-file-output-folder>');
}
