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
for receipt in sorted(stage.rglob('*verified-installed.json')):
    manifest = receipt.with_name(receipt.name.replace('-installed',''))
    records = json.loads(manifest.read_text())
    checksums = json.loads(receipt.read_text())
    assert len(checksums)==len(records)
    stats = Counter()
    for path, record in sorted(records.items()):
        package = path.split('.')[0]
        rel = package.removeprefix('/Game/')+'.uasset'
        file = root/'Content'/rel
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
            dims = record.get('dimensions_cm',record.get('size_cm'))
            slots = record['materials']
            rows.append([package,kind,*[round(d,2) for d in dims],record.get('triangles',''),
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
