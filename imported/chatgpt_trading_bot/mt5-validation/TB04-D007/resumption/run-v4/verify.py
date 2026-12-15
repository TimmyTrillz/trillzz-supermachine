"""One-command offline replay. Python 3.12. Use a clean extracted directory."""
import sys,subprocess,hashlib
from pathlib import Path
p=Path(__file__).resolve().parent
if not __debug__:raise RuntimeError('Assertions required')
for line in (p/'SHA256SUMS').read_text().splitlines():
    h,name=line.split()
    assert Path(name).name==name and hashlib.sha256((p/name).read_bytes()).hexdigest()==h,name
print('PASS package hashes',flush=True)
for cmd,name in [('red.py TB04-SENTINEL-005.zip SENTINEL-Search-D-v014.zip','red.log'),('test.py','old.log'),('reference.py lock.json','lock_trace.json'),('legacy.py','legacy.log'),('paper4.py','trace.json'),('challenge4.py','v4.log')]:
    v=subprocess.run([sys.executable,'-B',*cmd.split()],cwd=p,stdout=subprocess.PIPE,check=True,timeout=120).stdout
    expected=(p/name).read_bytes()
    assert v.replace(b'\r\n',b'\n')==expected,name
    print('MATCH',name,'exact bytes' if v==expected else 'line endings normalised',flush=True)
print('HOLD. Reproduced failure controls are intentional. Inspect legacy.log and v4.log.')
