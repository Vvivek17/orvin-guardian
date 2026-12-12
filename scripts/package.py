"""Build a secret-free handoff archive, including the current production web bundle."""
from pathlib import Path
import hashlib
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DEST = Path(sys.argv[1]) if len(sys.argv)>1 else ROOT.parent/'orvin-guardian-release.zip'
SKIP = {'.git','.venv','node_modules','data','__pycache__','.pytest_cache','.cache','browser-profile','.release-check'}
files=[]
for p in sorted(ROOT.rglob('*')):
    if not p.is_file():continue
    rel=p.relative_to(ROOT)
    if any(x in SKIP for x in rel.parts):continue
    if p.name.startswith('.env') and p.name!='.env.example':continue
    if p.suffix in {'.zip','.pyc','.sqlite3','.db'} or p.name=='.session-key':continue
    if p.name=='MANIFEST.sha256':continue
    files.append((p,rel))
manifest=''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+str(r)+'\n' for p,r in files)
(ROOT/'MANIFEST.sha256').write_text(manifest)
files.append((ROOT/'MANIFEST.sha256',Path('MANIFEST.sha256')))
with zipfile.ZipFile(DEST,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for p,r in files:z.write(p,'orvin-guardian/'+str(r))
sha=hashlib.sha256(DEST.read_bytes()).hexdigest()
DEST.with_suffix('.zip.sha256').write_text(sha+'  '+DEST.name+'\n')
print(f'{DEST}: {len(files)} files, {DEST.stat().st_size:,} bytes, SHA256 {sha}')
