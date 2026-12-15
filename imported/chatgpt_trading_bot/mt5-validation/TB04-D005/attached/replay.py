"""Offline only. Read the pinned ZIP in memory and build disposable test copies."""
from pathlib import Path
import subprocess, tempfile, hashlib, csv, os, sys, zipfile, io, json
here=Path(__file__).resolve().parent
def require(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def manifest(file):
    return {x.split()[1]:x.split()[0] for x in (here/file).read_text().splitlines()}
for f in ['freeze.sha256','model.sha256']:
    for path,h in manifest(f).items():require(sha((here/path).read_bytes())==h,path)
raw=Path(sys.argv[1]).read_bytes()
require(sha(raw)=='2d615408fd7e62be0fb8241bfd9cb618d74caf2df41bba8b959891a91a656cd7','wrong Search D ZIP')
with tempfile.TemporaryDirectory() as name:
    tmp=Path(name)
    src=tmp/'original'
    src.mkdir()
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        rows=list(csv.DictReader((here/'pinned.csv').read_text().splitlines()))
        require(len(rows)==len(set(r['path'] for r in rows))==10,'manifest length')
        for r in rows:
            b=z.read(r['path'])
            n=Path(r['path']).name
            require(hashlib.sha1(b'blob %d\0'%len(b)+b).hexdigest()==r['git_blob_sha1'],n)
            require(sha(b)==manifest('inputs.sha256')['src/'+n],n)
            (src/n).write_bytes(b)
    print('Verified 10 Git objects and SHA-256 digests')
    def run(file,*args,code=0):
        r=subprocess.run([sys.executable,'-E','-s','-B',str(here/file),*args],cwd=tmp,capture_output=True,text=True,env={**os.environ,'TMPDIR':name,'TMP':name,'TEMP':name})
        require(r.returncode==code,(file,r.returncode,r.stderr))
        return r.stdout
    run('candidate.py','original','v1')
    run('build_v2.py','v1','v2')
    for version in ['original','v1','v2']:
        print('###',version)
        for f in sorted((tmp/version).glob('*.py')):print(sha(f.read_bytes()),f.name)
        log=run('check.py',version,code=int(version=='original'))
        print(log,end='')
        require("original {'PASS': 29, 'FAIL': 0, 'ERROR': 0}" in log,'baseline mismatch')
        require(("probe {'PASS': 2, 'FAIL': 17, 'ERROR': 2}" if version=='original' else "probe {'PASS': 21, 'FAIL': 0, 'ERROR': 0}") in log,'probe mismatch')
        if version!='original':print(run('verify_cycle.py',version),end='')
        print(run('probe.py',version,version),end='')
