"""Build the compact V18 reproducibility ZIP (excludes raw HistData zips and derived price bars; hashes only)."""
import hashlib, zipfile, csv, io, glob
from pathlib import Path
R = Path(__file__).resolve().parents[1]; WS = R.parent
OP = Path(r'C:/Users/joshp/Downloads/TRILLZZ_TRUE_OPUS_CLEAN_START_20261120/TRILLZZ_TRUE_OPUS_100/src/fxlab')
files = []
for pat in ['00_V18_FINAL_REPORT.md', '00_V18_EVIDENCE.md', 'SAMPLE_PLAN.md', 'X3_FROZEN_SPEC.md', 'X3_IMPLEMENTATION_NOTE.md', 'X3_lock.json',
            'REGISTER_ADDENDUM_V18.csv', 'registry/*', 'tools/*.py', 'x3/*.py', 'x3/*.json', 'x3/X3_trades_*.csv', 'closure/*.py', 'closure/*.md',
            'closure/*.json', 'closure/*.log', 'closure/ledger_verification_per_trade.csv', 'closure/dropped_signal_bars.csv', 'closure/replay_*_fills.csv',
            'closure/replay_*_equity_daily.csv', 'outputs/*.csv', 'outputs/*.json', 'outputs/*.log', 'outputs/quality/*', 'raw/HISTDATA_V18_MANIFEST.jsonl']:
    files += [(Path(p), Path(p).relative_to(R).as_posix()) for p in sorted(glob.glob(str(R / pat))) if Path(p).is_file()]
deps = [(OP / 'data.py', 'deps/opus_fxlab/data.py'), (OP / 'engine.py', 'deps/opus_fxlab/engine.py'), (OP / 'engine_v2.py', 'deps/opus_fxlab/engine_v2.py'),
        (OP / 'engine_v4.py', 'deps/opus_fxlab/engine_v4.py'), (OP / 'indicators.py', 'deps/opus_fxlab/indicators.py'), (OP / '__init__.py', 'deps/opus_fxlab/__init__.py'),
        (OP / 'strategies/common.py', 'deps/opus_fxlab/strategies/common.py'), (OP / 'strategies/s009_home_hours_segmentation.py', 'deps/opus_fxlab/strategies/s009_home_hours_segmentation.py'),
        (OP / 'strategies/__init__.py', 'deps/opus_fxlab/strategies/__init__.py'),
        (WS / 'trillzz_v16/execution/execspec.py', 'deps/v16_execution/execspec.py'), (WS / 'trillzz_v16/execution/accountsim.py', 'deps/v16_execution/accountsim.py'),
        (WS / 'trillzz_v16/execution/test_execution.py', 'deps/v16_execution/test_execution.py')]
files += [(s, d) for s, d in deps if s.exists()]
sha = lambda b: hashlib.sha256(b).hexdigest()
rows = [(arc, sha(src.read_bytes()), src.stat().st_size) for src, arc in files]
bars = [(f'data/bars/{p.name} (EXCLUDED: derived HistData prices, no redistribution licence)', sha(p.read_bytes()), p.stat().st_size) for p in sorted((R / 'data/bars').glob('*.gz'))]
buf = io.StringIO(); w = csv.writer(buf); w.writerow(['path', 'sha256', 'bytes']); w.writerows(rows + bars)
readme = ('TRILLZZ V18 - X3 CLOSED (REJECTED). Start with 00_V18_FINAL_REPORT.md.\n'
          'Excluded: raw HistData tick zips (raw/histdata/) and derived M15 bars (data/bars/) - no redistribution licence. Their hashes are in\n'
          'raw/HISTDATA_V18_MANIFEST.jsonl and PACKAGE_MANIFEST.csv. Re-download with tools/histdata_audnzd.py --all (AUDUSD/NZDUSD 2010-2017 only),\n'
          'rebuild bars with tools/build_dataset.py --bars-only, then run x3/run_x3.py, closure/verify_ledger.py, closure/account_replay.py.\n'
          'deps/ holds byte-copies of the Opus fxlab modules and v16 execution modules imported read-only (place deps/opus_fxlab as src/fxlab).\n'
          'No 2018-2022 or 2025+ data is contained or referenced.\n')
out = R / 'TRILLZZ_V18_X3_CLOSED.zip'
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for src, arc in files: z.write(src, 'TRILLZZ_V18/' + arc)
    z.writestr('TRILLZZ_V18/PACKAGE_MANIFEST.csv', buf.getvalue()); z.writestr('TRILLZZ_V18/README.txt', readme)
h = sha(out.read_bytes()); (R / 'TRILLZZ_V18_X3_CLOSED.zip.sha256').write_text(f'{h}  TRILLZZ_V18_X3_CLOSED.zip\n')
with zipfile.ZipFile(out) as z:
    bad = z.testzip(); man = list(csv.DictReader(io.StringIO(z.read('TRILLZZ_V18/PACKAGE_MANIFEST.csv').decode())))
    mism = [m['path'] for m in man if not m['path'].startswith('data/bars') and sha(z.read('TRILLZZ_V18/' + m['path'])) != m['sha256']]
    leak = [n for n in z.namelist() if '/raw/histdata/' in n or '/data/bars/' in n]
print('files', len(files), 'zip bytes', out.stat().st_size, 'sha256', h, '| testzip', bad, '| hash mismatches', len(mism), '| excluded-data leaks', len(leak))
