import { createHash, randomUUID } from 'node:crypto';
import { closeSync, fsyncSync, openSync, readFileSync, renameSync, unlinkSync, writeFileSync } from 'node:fs';
import { isAbsolute } from 'node:path';

export const digest = (value) => createHash('sha256').update(value).digest('hex');
const isInt = (n) => Number.isSafeInteger(n) && n >= 0;
const validId = (s) => typeof s === 'string' && /^[\w.-]{1,96}$/.test(s);
const valid = (o) => validId(o.id) && ['EURUSD','USDJPY'].includes(o.symbol) && ['buy','sell'].includes(o.side) &&
  isInt(o.lotsMicros) && o.lotsMicros > 0 && isInt(o.stop) && o.stop > 0 &&
  isInt(o.riskCents) && o.riskCents > 0 && (o.pendingUntilMs === null || isInt(o.pendingUntilMs));

export function recovery(file, inject = () => {}) {
  if (!isAbsolute(file)) throw Error('Absolute isolated state file required');
  let ready=null;
  const lock=file+'.lock';
  function transact(fn) {
    try {
      const fd=openSync(lock,'wx',0o600);
      try { return fn(); } finally { closeSync(fd);unlinkSync(lock); }
    } catch(e) { ready=null;throw e; }
  }
  function read() {
    inject('read');
    const outer=JSON.parse(readFileSync(file,'utf8'));
    if(typeof outer.payload!=='string' || digest(outer.payload)!==outer.sha256) throw Error('State checksum mismatch');
    const s=JSON.parse(outer.payload);
    if(s.version!==1 || !isInt(s.revision) || !isInt(s.throughMs) || !Array.isArray(s.intents) ||
      new Set(s.intents.map(x=>x.id)).size!==s.intents.length ||
      s.intents.some(x=>!valid(x)||!['reserved','uncertain','pending','open','released'].includes(x.phase)
        ||!isInt(x.changedMs))) throw Error('State schema mismatch');
    return s;
  }
  function write(s) {
    const payload=JSON.stringify(s);
    const temporary=file+'.'+randomUUID()+'.tmp';
    const fd=openSync(temporary,'wx',0o600);
    try {
      try { inject('write');writeFileSync(fd,JSON.stringify({payload,sha256:digest(payload)}));fsyncSync(fd); }
      finally { closeSync(fd); }
      inject('rename');
      renameSync(temporary,file);
    } catch(e) { try { unlinkSync(temporary); } catch {} throw e; }
  }
  function update(s, reconcile=false) {
    s.revision++;
    write(s);
    ready=reconcile?s.revision:null;
  }
  return {
    initialize() {
      transact(()=>{
        try { read(); } catch(e) { if(e.code==='ENOENT'){write({version:1,revision:0,throughMs:0,intents:[]});return;}throw e; }
        throw Error('Existing persistent state');
      });
    },
    inspect() { return transact(read); },
    disconnect(){ ready=null; },
    reserve(item,{path='signal',nowMs,maxAgeMs=1000}={}) {
      return transact(()=>{
        const s=read();
        if(ready!==s.revision) throw Error('Reconciliation required');
        if(!['signal','keepalive'].includes(path)) throw Error('Unsupported entry path');
        if(s.intents.some(x=>x.id===item.id)) throw Error('Duplicate intent');
        if(!valid(item)) throw Error('Invalid reservation risk or identity');
        const when=nowMs??s.throughMs;
        if(!isInt(when)||!isInt(maxAgeMs)||when<s.throughMs||when-s.throughMs>maxAgeMs ||
           (item.pendingUntilMs!==null&&item.pendingUntilMs<=when)) throw Error('Reconciliation or expiry required');
        s.intents.push({...item,phase:'reserved',changedMs:when});
        update(s,true);
      });
    },
    markUncertain(id,nowMs) {
      transact(()=>{
        const s=read();
        if(ready!==s.revision) throw Error('Reconciliation required');
        const item=s.intents.find(x=>x.id===id&&x.phase==='reserved');
        if(!item) throw Error('Missing intent');
        const when=nowMs??s.throughMs;
        if(!isInt(when)||when<item.changedMs) throw Error('Invalid submit time');
        item.phase='uncertain';item.changedMs=when;update(s);
      });
    },
    reconcile(snapshot) {
      transact(()=>{
        const s=read();ready=null;
        if(snapshot.connected!==true||snapshot.complete!==true||!isInt(snapshot.throughMs)||
          snapshot.throughMs<s.throughMs||!Array.isArray(snapshot.records)) throw Error('Incomplete authoritative reconciliation');
        const records=new Map();
        for(const r of snapshot.records){
          if(!validId(r.id)||records.has(r.id)||!['active','open','pending','final','never-seen'].includes(r.status))throw Error('Invalid venue record');
          records.set(r.id,r);
        }
        for(const x of s.intents){
          const r=records.get(x.id);records.delete(x.id);
          if(x.phase==='released'){
            if(r&&!['final','never-seen'].includes(r.status))throw Error('Released intent reappeared');
            continue;
          }
          if(!r||snapshot.throughMs<x.changedMs)throw Error('Unresolved intent');
          if(r.status==='never-seen'&&x.phase!=='reserved')throw Error('Uncertain submission requires positive evidence');
          if(r.status==='never-seen'){x.phase='released';continue;}
          for(const field of ['symbol','side','lotsMicros','stop'])if(r[field]!==x[field])throw Error('Venue '+field+' mismatch');
          if(r.status==='pending'&&(r.pendingUntilMs!==x.pendingUntilMs||!isInt(r.pendingUntilMs)||
            r.pendingUntilMs<=snapshot.throughMs))throw Error('Venue expiry mismatch');
          if(r.status==='open'&&r.pendingUntilMs!==null)throw Error('Open position expiry mismatch');
          if(r.status==='active') throw Error('Venue status unresolved between pending and open');
          x.phase=r.status==='final'?'released':r.status;
          x.changedMs=snapshot.throughMs;
        }
        if(records.size)throw Error('Unknown venue intent');
        s.throughMs=snapshot.throughMs;update(s,true);
      });
    },
  };
}
