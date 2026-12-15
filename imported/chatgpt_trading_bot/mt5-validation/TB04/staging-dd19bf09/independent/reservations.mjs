import { createHash, randomUUID } from 'node:crypto';
import { closeSync, fsyncSync, openSync, readFileSync, renameSync, unlinkSync, writeFileSync } from 'node:fs';
import { isAbsolute, join, dirname } from 'node:path';
import { integer } from './account.mjs';

const digest = (s) => createHash('sha256').update(s).digest('hex');
const phases = new Set(['reserved', 'uncertain', 'open', 'released']);
const identifier = /^[A-Za-z0-9_.:-]{1,128}$/;

function validated(state, account) {
  if (state.version !== 1 || state.account !== account || !Array.isArray(state.intents)) {
    throw new Error('Reservation format or account mismatch');
  }
  integer(state.revision, 'revision', 0);
  integer(state.watermarkMs, 'watermark', 0);
  const ids = new Set();
  for (const item of state.intents) {
    if (typeof item.id !== 'string' || !identifier.test(item.id) || ids.has(item.id) ||
        typeof item.group !== 'string' || !identifier.test(item.group) || !phases.has(item.phase)) {
      throw new Error('Invalid reservation record');
    }
    ids.add(item.id);
    integer(item.riskCents, 'reserved risk', 1);
    integer(item.changedMs, 'reservation time', 0);
  }
  return state;
}

// Single-writer, no broker I/O. An interrupted mutation can leave the lock
// behind. Keep it fenced until the owning process and state are verified.
export class Reservations {
  #file;
  #account;
  #readyRevision = null;
  #lock;

  constructor(file, account) {
    if (!isAbsolute(file) || typeof account !== 'string' || !identifier.test(account)) throw new Error('Invalid store identity');
    this.#file = file;
    this.#account = account;
    this.#lock = `${file}.lock`;
  }

  #read() {
    const wrapper = JSON.parse(readFileSync(this.#file, 'utf8'));
    if (typeof wrapper.payload !== 'string' || digest(wrapper.payload) !== wrapper.sha256) {
      throw new Error('Reservation checksum mismatch');
    }
    return validated(JSON.parse(wrapper.payload), this.#account);
  }

  #write(state) {
    const payload = JSON.stringify(validated(state, this.#account));
    const temporary = join(dirname(this.#file), `.reservations-${randomUUID()}.tmp`);
    const fd = openSync(temporary, 'wx', 0o600);
    try {
      writeFileSync(fd, JSON.stringify({ payload, sha256: digest(payload) }));
      fsyncSync(fd);
    } finally {
      closeSync(fd);
    }
    renameSync(temporary, this.#file);
    // Windows cannot fsync a directory through Node. File data is synced;
    // callers must reconcile with the authoritative ledger after any restart.
    if (process.platform !== 'win32') {
      const directory = openSync(dirname(this.#file), 'r');
      try { fsyncSync(directory); } finally { closeSync(directory); }
    }
  }

  #exclusive(action) {
    const lock = openSync(this.#lock, 'wx', 0o600);
    try {
      writeFileSync(lock, String(process.pid));
      fsyncSync(lock);
      return action();
    } catch (error) {
      this.#readyRevision = null;
      throw error;
    } finally {
      closeSync(lock);
      unlinkSync(this.#lock);
    }
  }

  initializeEmpty() {
    this.#exclusive(() => {
      const initial = { version: 1, account: this.#account, revision: 0, watermarkMs: 0, intents: [] };
      try {
        this.#read();
      } catch (error) {
        if (error.code !== 'ENOENT') throw error;
        this.#write(initial);
        return;
      }
      throw new Error('Store already exists');
    });
  }

  inspect() { return this.#exclusive(() => this.#read()); }

  disconnect() { this.#readyRevision = null; }

  reconcile(snapshot) {
    this.#exclusive(() => {
      const state = this.#read();
      this.#readyRevision = null;
      integer(snapshot.throughMs, 'authoritative watermark', state.watermarkMs);
      if (snapshot.account !== this.#account || snapshot.complete !== true || snapshot.connected !== true) {
        throw new Error('Authoritative snapshot incomplete');
      }
      const records = new Map();
      for (const row of snapshot.records) {
        if (typeof row.id !== 'string' || !identifier.test(row.id) || records.has(row.id) ||
            !['active', 'final', 'never-seen'].includes(row.status)) throw new Error('Invalid reconciliation record');
        records.set(row.id, row);
      }
      for (const item of state.intents) {
        const row = records.get(item.id);
        if (item.phase === 'released') {
          if (row?.status === 'active') throw new Error('Released intent reappeared');
          records.delete(item.id);
          continue;
        }
        if (!row || snapshot.throughMs < item.changedMs) throw new Error('Unresolved reservation');
        if (row.status === 'active') {
          item.riskCents = Math.max(item.riskCents, integer(row.riskCents, 'active risk', 1));
          item.phase = 'open';
        } else if (row.status === 'final' || (row.status === 'never-seen' && item.phase === 'reserved')) {
          item.phase = 'released';
        } else {
          throw new Error('Submission outcome uncertain');
        }
        item.changedMs = snapshot.throughMs;
        records.delete(item.id);
      }
      if ([...records.values()].some(({ status }) => status === 'active')) throw new Error('Unmapped active exposure');
      state.watermarkMs = snapshot.throughMs;
      state.revision++;
      this.#write(state);
      this.#readyRevision = state.revision;
    });
  }

  reserve({ id, group, riskCents, nowMs, portfolioCapCents, groupCapCents, headroomCents, maxSnapshotAgeMs }) {
    this.#exclusive(() => {
      const state = this.#ready(nowMs, maxSnapshotAgeMs);
      integer(riskCents, 'risk', 1);
      integer(portfolioCapCents, 'portfolio cap', 1);
      integer(groupCapCents, 'group cap', 1);
      integer(headroomCents, 'drawdown headroom', 1);
      if (state.intents.some((item) => item.id === id)) throw new Error('Duplicate intent ID');
      const active = state.intents.filter((item) => item.phase !== 'released');
      const total = active.reduce((sum, item) => integer(sum + item.riskCents, 'portfolio exposure'), riskCents);
      const correlated = active.filter((item) => item.group === group)
        .reduce((sum, item) => integer(sum + item.riskCents, 'group exposure'), riskCents);
      if (total > portfolioCapCents || correlated > groupCapCents || total >= headroomCents) {
        throw new Error('Risk budget exceeded');
      }
      state.intents.push({ id, group, riskCents, phase: 'reserved', changedMs: nowMs });
      state.revision++;
      this.#write(state);
      this.#readyRevision = state.revision;
    });
  }

  // Persist this transition before any future execution adapter submits.
  // An uncertain record can be cleared only by positive final evidence.
  markSubmissionUncertain(id, nowMs, maxSnapshotAgeMs) {
    this.#exclusive(() => {
      const state = this.#ready(nowMs, maxSnapshotAgeMs);
      const item = state.intents.find((intent) => intent.id === id);
      if (!item || item.phase !== 'reserved' || nowMs < item.changedMs) throw new Error('Intent is not submit-ready');
      item.phase = 'uncertain';
      item.changedMs = nowMs;
      state.revision++;
      this.#write(state);
      this.#readyRevision = null;
    });
  }

  #ready(nowMs, maxSnapshotAgeMs) {
    const state = this.#read();
    integer(nowMs, 'decision time', state.watermarkMs);
    integer(maxSnapshotAgeMs, 'snapshot age limit', 0);
    if (state.revision !== this.#readyRevision || nowMs - state.watermarkMs > maxSnapshotAgeMs) {
      throw new Error('Reconciliation required');
    }
    return state;
  }
}
