"""Promote the checked selection with original UE paths and no destructive overwrites."""
from pathlib import Path
from hashlib import sha256
import json,shutil,sys

root=Path(__file__).resolve().parents[3]
stage=root/'Saved/Brood'/(sys.argv[1] if len(sys.argv)>1 else 'Nibbler')
assert stage.resolve().parent==root/'Saved/Brood'
check=stage/'Check.log'
for step in ['Materials','Check']:
    text=(stage/(step+'.log')).read_text(errors='replace')
    assert 'BROOD DONE '+step in text and 'Success - 0 error(s)' in text
    assert 'Failed to compile Material /Game/Brood' not in text
files=list((stage/'Content/Brood').rglob('*.uasset'))
if stage.name.startswith('HeavyPhase2'):
    assert {p.relative_to(stage/'Content/Brood').parts[0] for p in files}=={'Springheel','Bulwark','Gallnut','Matriarch'}
    assert len(files)==32,len(files)
else:
    assert len(files)==19,len(files)
def digest(p):
    return sha256(p.read_bytes()).hexdigest()

batch={}
for file in files:
    assert file.stat().st_mtime<=check.stat().st_mtime
    rel=file.relative_to(stage/'Content')
    target=root/'Content'/rel
    checksum=digest(file)
    assert not target.exists() or digest(target)==checksum,target
    batch[str(rel.as_posix())]=checksum
for rel,checksum in batch.items():
    target=root/'Content'/rel
    target.parent.mkdir(exist_ok=True,parents=True)
    if not target.exists():
        with (stage/'Content'/rel).open('rb') as src, target.open('xb') as dst:
            shutil.copyfileobj(src,dst)
    assert digest(target)==checksum
(stage/'installed.json').write_text(json.dumps(batch,indent=2))
print('Verified',len(batch),'packages',sum(f.stat().st_size for f in files),'bytes')
