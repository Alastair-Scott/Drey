"""Check installed bytes against each import receipt and index the usable meshes."""
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
import shutil
import argparse

parser = argparse.ArgumentParser()
parser.add_argument('--stage',action='store_true',help='Copy the checked selection to a separate test project')
args = parser.parse_args()
root = Path(__file__).resolve().parents[2]
stage = root/'Saved/PackImport'
out = root/'Docs/Assets/Meshes.csv'
rows = []
packages = {}
total = 0
receipts = sorted(stage.rglob('*verified-installed.json'))
fences = stage/'Remnants/installed.json'
if fences.exists():
    receipts.append(fences)
for receipt in receipts:
    manifest = receipt.with_name('verified.json' if receipt == fences else receipt.name.replace('-installed',''))
    records = json.loads(manifest.read_text())
    checksums = json.loads(receipt.read_text())
    if receipt == fences:
        checksums = {'ThirdParty/PolyHaven/Remnants/'+name:value for name,value in checksums.items()}
    assert len(checksums)==len(records)
    stats = Counter()
    for path, record in sorted(records.items()):
        package = path.split('.')[0]
        rel = package.removeprefix('/Game/')+'.uasset'
        file = root/'Content'/rel
        # Import receipts include the entire sample selection, including pruned assets.
        if not file.is_file():
            continue
        assert package not in packages, package
        with file.open('rb') as f:
            assert hashlib.file_digest(f,'sha256').hexdigest()==checksums[rel], file
        total += file.stat().st_size
        kind = record['kind']
        packages[package]=kind
        stats[kind]+=1
        if args.stage:
            copy = stage/'Selection/Content'/rel
            copy.parent.mkdir(exist_ok=True, parents=True)
            if not copy.exists():
                shutil.copyfile(file,copy)
            with copy.open('rb') as f:
                assert hashlib.file_digest(f,'sha256').hexdigest()==checksums[rel],copy
        if kind in ('StaticMesh','SkeletalMesh'):
            dims = record.get('dimensions_cm') or record.get('size_cm') or record.get('cm')
            if dims is None:
                dims = [hi-lo for hi,lo in zip(record['maximum'],record['minimum'])]
            slots = record['materials'] if 'materials' in record else [record['material']]
            triangles = record.get('triangles','')
            rows.append([package,kind,*[round(d,2) for d in dims],triangles[0] if isinstance(triangles,list) else triangles,
                         len(slots),slots.count(None),record.get('skeleton','')])
    print(manifest.relative_to(stage),stats)
assert rows
with out.open('w',encoding='utf-8',newline='') as f:
    writer = csv.writer(f)
    writer.writerow(['UE package','Class','X cm','Y cm','Z cm','LOD0 triangles','Material slots','Empty slots','Skeleton'])
    writer.writerows(sorted(rows))
(stage/'selection.json').write_text(json.dumps(packages,indent=2))
print(len(packages),'packages,',total,'bytes,',len(rows),'meshes')
print('Empty slots:',[(r[0],r[7]) for r in rows if r[7]])
