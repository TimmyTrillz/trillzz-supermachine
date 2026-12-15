import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { comparePaper, digest } from '../TB04/corrections.mjs';

const [prepared,output]=process.argv.slice(2);
const prefix='tb04-paper-EURUSD';
const expected=JSON.parse(readFileSync(join(prepared,prefix+'-expected.json')));
const read=(label)=>readFileSync(join(output,prefix+label),'utf8').replace(/\r\n/g,'\n');
const config=read('-config.csv');
const echo=read('-echo.csv');
const fields=['timeMs','id','side','effect','units','pricePoints','commissionCents','profitCents','swapCents','feeCents','balanceCents','reason'];
const [header,...rows]=read('-fills.csv').trimEnd().split('\n');
if(header!==fields.join(','))throw Error('Bad native fixture fill heading');
const fills=rows.map(row=>{
  const values=row.split(',');
  if(values.length!==fields.length)throw Error('Bad native fixture fill row');
  return Object.fromEntries(values.map((val,i)=>[fields[i],['id','side','effect','reason'].includes(fields[i])?val:Number(val)]));
});
const result=comparePaper(expected,{plan:digest(config+echo),quoteSha:digest(echo),fills});
console.log(JSON.stringify(result));
if(!result.matched)process.exitCode=1;
