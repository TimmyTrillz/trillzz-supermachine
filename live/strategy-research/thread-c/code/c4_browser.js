// Thread C batch C4 (PREREG_C4_CRYPTO_FUNDING_CROWDING_20261212.md). Runs in the laptop browser pane (cloud can't reach Binance).
// Part 1: fetch (stores window.C4). Part 2: backtest -> returns compact stats + trade list.
const SYMS = ['BTCUSDT','ETHUSDT','XRPUSDT','LTCUSDT','ADAUSDT','DOGEUSDT','BNBUSDT','SOLUSDT'];
const MINU = {BTCUSDT:0.01,ETHUSDT:0.01,XRPUSDT:1,LTCUSDT:0.01,ADAUSDT:1,DOGEUSDT:1,BNBUSDT:0.01,SOLUSDT:0.01};
const START = Date.UTC(2019,8,1), END = Date.UTC(2025,0,1);
async function fetchAll() {
  const data = {};
  for (const s of SYMS) {
    let f = [], t = START;
    while (t < END) {
      const a = await fetch(`https://fapi.binance.com/fapi/v1/fundingRate?symbol=${s}&limit=1000&startTime=${t}&endTime=${END-1}`).then(r=>r.json());
      if (!a.length) break; f = f.concat(a.map(x=>[x.fundingTime, +x.fundingRate])); t = a[a.length-1].fundingTime + 1;
      if (a.length < 1000) break;
    }
    let k = [], u = START;
    while (u < END) {
      const a = await fetch(`https://api.binance.com/api/v3/klines?symbol=${s}&interval=1d&limit=1000&startTime=${u}&endTime=${END-1}`).then(r=>r.json());
      if (!a.length) break; k = k.concat(a.map(x=>[x[0], +x[1], +x[2], +x[3], +x[4]])); u = a[a.length-1][0] + 86400000;
      if (a.length < 1000) break;
    }
    data[s] = {f, k};
  }
  window.C4 = data; return Object.fromEntries(SYMS.map(s=>[s, [data[s].f.length, data[s].k.length]]));
}
function backtest(Z, T, stress) {
  const m = stress ? 2 : 1, side_cost = (0.0005 + 0.00035 + 0.0002) * m, fin = 0.0006 * m;
  const sigs = [];
  for (const s of SYMS) {
    const {f, k} = window.C4[s]; if (!k.length || !f.length) continue;
    const days = k.map(x=>x[0]);
    // f3 at each day close: mean of funding prints with time <= day_end (the last 9)
    const f3 = []; let j = 0; const buf = [];
    for (let i = 0; i < k.length; i++) {
      const dayEnd = days[i] + 86400000;
      while (j < f.length && f[j][0] < dayEnd) { buf.push(f[j][1]); j++; }
      const last = buf.slice(-9); f3.push(last.length === 9 ? last.reduce((a,b)=>a+b,0)/9 : NaN);
    }
    // ATR14 on daily bars (known at the day's close)
    const tr = k.map((x,i)=> i===0 ? x[2]-x[3] : Math.max(x[2]-x[3], Math.abs(x[2]-k[i-1][4]), Math.abs(x[3]-k[i-1][4])));
    const atr = tr.map((_,i)=> i<13 ? NaN : tr.slice(i-13,i+1).reduce((a,b)=>a+b,0)/14);
    let firstF = f[0][0];
    for (let i = 90; i < k.length - 1; i++) {
      if (days[i] < firstF + 120*86400000) continue;
      const w = f3.slice(i-90, i).filter(v=>!isNaN(v)); if (w.length < 60 || isNaN(f3[i]) || isNaN(atr[i])) continue;
      const mu = w.reduce((a,b)=>a+b,0)/w.length, sd = Math.sqrt(w.reduce((a,b)=>a+(b-mu)**2,0)/(w.length-1)); if (!(sd>0)) continue;
      const z = (f3[i]-mu)/sd; let side = 0; if (z >= Z) side = -1; else if (z <= -Z) side = 1; if (!side) continue;
      sigs.push({s, i, side, entryT: days[i+1]});
    }
  }
  sigs.sort((a,b)=>a.entryT-b.entryT || (a.s<b.s?-1:1));
  const trades = []; const busy = {};
  for (const g of sigs) {
    for (const q in busy) if (busy[q] <= g.entryT) delete busy[q];
    if (busy[g.s] !== undefined || Object.keys(busy).length >= 4) continue;
    const {k} = window.C4[g.s]; const i = g.i;
    const tr = k.map((x,ii)=> ii===0 ? x[2]-x[3] : Math.max(x[2]-x[3], Math.abs(x[2]-k[ii-1][4]), Math.abs(x[3]-k[ii-1][4])));
    const atr = tr.slice(i-13,i+1).reduce((a,b)=>a+b,0)/14, stopd = 3*atr;
    const e = k[i+1][1]; const stop = e - g.side*stopd;
    if (MINU[g.s]*stopd > 37.5) continue; // size infeasible at minimum lot
    let ex = null, xi = null;
    for (let jj = i+1; jj < k.length; jj++) {
      const [t,o,h,l,c] = k[jj];
      if (jj > i+1 && ((g.side>0 && o<=stop) || (g.side<0 && o>=stop))) { ex = o; xi = jj; break; }
      if ((g.side>0 && l<=stop) || (g.side<0 && h>=stop)) { ex = stop; xi = jj; break; }
      if (jj === i+1+T) { ex = o; xi = jj; break; }
    }
    if (ex === null) continue;
    const nights = xi - (i+1);
    const R = (g.side*(ex-e) - e*side_cost*2 - e*fin*nights) / stopd;
    busy[g.s] = k[xi][0]; trades.push([g.entryT, k[xi][0], g.s, g.side, R]);
  }
  return trades;
}
function stats(tr, lo, hi) {
  const r = tr.filter(t=>t[0]>=lo && t[0]<hi).map(t=>t[4]); const n = r.length; if (n<2) return {n};
  const mu = r.reduce((a,b)=>a+b,0)/n, sd = Math.sqrt(r.reduce((a,b)=>a+(b-mu)**2,0)/(n-1));
  const yrs = {}; tr.filter(t=>t[0]>=lo && t[0]<hi).forEach(t=>{const y=new Date(t[0]).getUTCFullYear(); yrs[y]=(yrs[y]||0)+t[4];});
  return {n, mean: +mu.toFixed(4), t: +(mu/(sd/Math.sqrt(n))).toFixed(2), posYears: Object.values(yrs).filter(v=>v>0).length, years: Object.keys(yrs).length};
}
function runAll() {
  const D0 = Date.UTC(2020,0,1), D1 = Date.UTC(2022,6,1), V1 = Date.UTC(2025,0,1); const out = [];
  for (const Z of [1.5, 2.0]) for (const T of [3, 7]) {
    const b = backtest(Z, T, false), s = backtest(Z, T, true);
    out.push({Z, T, D: stats(b, D0, D1), V: stats(b, D1, V1), Vs: stats(s, D1, V1), Ds: stats(s, D0, D1)});
  }
  return out;
}
