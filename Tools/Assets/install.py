"""Copy a validated selection at its existing /Game paths and verify every installed byte."""
from pathlib import Path
from hashlib import sha256
import argparse
import json
import shutil

root = Path(__file__).resolve().parents[2]
stage = root/'Saved/PackImport'
parser = argparse.ArgumentParser()
parser.add_argument('source',type=Path,help='Source Content directory')
parser.add_argument('selection',help='Name of verified JSON object keyed by /Game paths')
args = parser.parse_args()
entries = json.loads((stage/(args.selection+'.json')).read_text(encoding='utf-8-sig'))
def digest(path):
    with path.open('rb') as f:
        return sha256(f.read()).hexdigest()

files = {}
for path in entries:
    assert path.startswith('/Game/') and '..' not in path
    rel = path[6:].split('.')[0]+'.uasset'
    src = (args.source/rel).resolve()
    dst = (root/'Content'/rel).resolve()
    assert src.is_relative_to(args.source.resolve()) and dst.is_relative_to(root/'Content')
    assert src.is_file() and not any(src.with_suffix(ext).exists() for ext in ['.ubulk','.uexp','.uptnl']),src
    checksum = digest(src)
    assert not dst.exists() or digest(dst)==checksum, f'Conflict at {dst}'
    files[rel] = checksum
for rel,checksum in files.items():
    dst = root/'Content'/rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not dst.exists():
        with (args.source/rel).open('rb') as source, dst.open('xb') as out:
            shutil.copyfileobj(source,out)
    assert digest(dst)==checksum,dst
(stage/(args.selection+'-installed.json')).write_text(json.dumps(files,indent=2))
print('Verified',len(files),'packages',sum((root/'Content'/rel).stat().st_size for rel in files),'bytes')
