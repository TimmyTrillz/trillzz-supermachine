"""Polite HistData free ASCII tick downloader for USDJPY X1 Stage 0 (adapted from the Opus src/histdata_download.py).

Hard guard: only USDJPY, only 2010-01..2017-12 (2018-2022 reserved validation; 2023+ not needed; 2025+ protected).
Uses the site's normal public download form (hidden fields on the page). No login, no paid service, no bypass.
Usage: python -I histdata_usdjpy.py YYYYMM [YYYYMM ...]
"""
import hashlib, json, re, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'raw' / 'histdata_usdjpy'
MANIFEST = ROOT / 'raw' / 'HISTDATA_USDJPY_MANIFEST.jsonl'
UA = 'research-client/1.0'
FIRST, LAST = 201001, 201712

def guard(ym):
    if not (FIRST <= ym <= LAST) or not (1 <= ym % 100 <= 12):
        raise ValueError(f'REFUSED: {ym} outside the authorised development range {FIRST}..{LAST}')

def fetch(ym):
    guard(ym)
    y, m = divmod(ym, 100)
    page = f'https://www.histdata.com/download-free-forex-historical-data/?/ascii/tick-data-quotes/usdjpy/{y}/{m}'
    html = urllib.request.urlopen(urllib.request.Request(page, headers={'User-Agent': UA}), timeout=60).read().decode('utf-8', 'replace')
    form = html[html.find('id="file_down"'):]
    form = form[:form.find('</form>')]
    fields = dict(re.findall(r'name="([a-z_]+)"[^>]*value="([^"]*)"', form))
    if fields.get('datemonth') != f'{ym:06d}' or fields.get('fxpair') != 'USDJPY' or fields.get('timeframe') != 'T':
        raise RuntimeError(f'unexpected form fields {fields}')
    req = urllib.request.Request('https://www.histdata.com/get.php', data=urllib.parse.urlencode(fields).encode(),
                                 headers={'User-Agent': UA, 'Referer': page, 'Content-Type': 'application/x-www-form-urlencoded'})
    blob = urllib.request.urlopen(req, timeout=300).read()
    if blob[:2] != b'PK':
        raise RuntimeError(f'not a zip ({len(blob)} bytes)')
    RAW.mkdir(parents=True, exist_ok=True)
    path = RAW / f'USDJPY_{ym}_T.zip'
    path.write_bytes(blob)
    rec = {'pair': 'USDJPY', 'month': ym, 'source_page': page, 'post': 'https://www.histdata.com/get.php', 'platform': 'ASCII',
           'timeframe': 'T', 'retrieved_utc': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'bytes': len(blob),
           'sha256': hashlib.sha256(blob).hexdigest(), 'local_path': str(path.relative_to(ROOT)).replace('\\', '/'),
           'stated_timezone': 'EST without DST (UTC-5) per HistData; VERIFIED EMPIRICALLY in stage0 (clock test)'}
    with open(MANIFEST, 'a') as f:
        f.write(json.dumps(rec) + '\n')
    return rec

if __name__ == '__main__':
    for a in sys.argv[1:]:
        r = fetch(int(a)); print(r['month'], r['bytes'], r['sha256'][:16]); time.sleep(3)
