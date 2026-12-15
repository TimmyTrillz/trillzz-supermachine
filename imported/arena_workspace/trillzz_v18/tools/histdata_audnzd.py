"""Resumable, guarded HistData free ASCII TICK downloader (bid/ask) for the V18 approval.

Authorised scope ONLY: AUDUSD and NZDUSD, months 2010-01 .. 2017-12.  Anything else is refused in code.
Public download form only (hidden fields on the page); no login, no paid service, no bypass; 3 s pause between files.
Resumable: a month whose zip exists and whose SHA-256 matches the manifest is skipped.
Usage: python -I histdata_audnzd.py PAIR YYYYMM [PAIR YYYYMM ...]      or      python -I histdata_audnzd.py --all
"""
import hashlib, json, re, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'raw' / 'histdata'
MANIFEST = ROOT / 'raw' / 'HISTDATA_V18_MANIFEST.jsonl'
PAIRS = {'AUDUSD', 'NZDUSD'}; FIRST, LAST = 201001, 201712; UA = 'research-client/1.0'

def guard(pair, ym):
    if pair not in PAIRS: raise ValueError(f'REFUSED pair {pair}')
    if not (FIRST <= ym <= LAST and 1 <= ym % 100 <= 12): raise ValueError(f'REFUSED month {ym} (allowed {FIRST}..{LAST})')

def manifest():
    m = {}
    if MANIFEST.exists():
        for l in MANIFEST.read_text().splitlines():
            r = json.loads(l); m[(r['pair'], r['month'])] = r
    return m

def done(pair, ym, man):
    r = man.get((pair, ym)); p = RAW / pair / f'{pair}_{ym}_T.zip'
    return r is not None and p.exists() and hashlib.sha256(p.read_bytes()).hexdigest() == r['sha256']

def fetch(pair, ym):
    guard(pair, ym); y, m = divmod(ym, 100)
    page = f'https://www.histdata.com/download-free-forex-historical-data/?/ascii/tick-data-quotes/{pair.lower()}/{y}/{m}'
    html = urllib.request.urlopen(urllib.request.Request(page, headers={'User-Agent': UA}), timeout=60).read().decode('utf-8', 'replace')
    form = html[html.find('id="file_down"'):]; form = form[:form.find('</form>')]
    fields = dict(re.findall(r'name="([a-z_]+)"[^>]*value="([^"]*)"', form))
    if fields.get('datemonth') != f'{ym:06d}' or fields.get('fxpair') != pair or fields.get('timeframe') != 'T':
        raise RuntimeError(f'unexpected form fields {fields}')
    req = urllib.request.Request('https://www.histdata.com/get.php', data=urllib.parse.urlencode(fields).encode(),
                                 headers={'User-Agent': UA, 'Referer': page, 'Content-Type': 'application/x-www-form-urlencoded'})
    blob = urllib.request.urlopen(req, timeout=600).read()
    if blob[:2] != b'PK': raise RuntimeError(f'not a zip ({len(blob)} bytes)')
    (RAW / pair).mkdir(parents=True, exist_ok=True); path = RAW / pair / f'{pair}_{ym}_T.zip'; path.write_bytes(blob)
    rec = dict(pair=pair, month=ym, source_page=page, post='https://www.histdata.com/get.php', platform='ASCII', timeframe='T (bid/ask)',
               retrieved_utc=datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), bytes=len(blob), sha256=hashlib.sha256(blob).hexdigest(),
               local_path=str(path.relative_to(ROOT)).replace('\\', '/'), stated_timezone='EST without DST per HistData; verified empirically in V18')
    with open(MANIFEST, 'a') as f: f.write(json.dumps(rec) + '\n')
    return rec

if __name__ == '__main__':
    a = sys.argv[1:]
    jobs = [(p, y * 100 + m) for p in sorted(PAIRS) for y in range(2010, 2018) for m in range(1, 13)] if a == ['--all'] else [(a[i], int(a[i + 1])) for i in range(0, len(a), 2)]
    man = manifest(); fails = []
    for pair, ym in jobs:
        guard(pair, ym)
        if done(pair, ym, man): continue
        for attempt in range(3):
            try:
                r = fetch(pair, ym); print(pair, ym, r['bytes'], r['sha256'][:12], flush=True); break
            except Exception as e:
                print('retry', pair, ym, type(e).__name__, str(e)[:120], flush=True); time.sleep(10 * (attempt + 1))
        else:
            fails.append((pair, ym))
        time.sleep(3)
    print('FAILED:', fails if fails else 'none')
