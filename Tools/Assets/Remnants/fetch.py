"""Fetch the pinned Poly Haven CC0 metal maps. Stage outside Content."""
from pathlib import Path
import json,hashlib,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from Forest.fetch import fetch
root=Path(__file__).resolve().parents[3]
stage=root/'Saved/PackImport/Remnants'
source=root/'Assets/ThirdParty/PolyHaven/Remnants'
source.mkdir(exist_ok=True)
stage.mkdir(parents=True,exist_ok=True)
manifest=source/'source.json'
key='rusty_metal_04'
if manifest.exists():
    record=json.loads(manifest.read_text())
else:
    table=json.loads(fetch('https://api.polyhaven.com/files/'+key))
    info=json.loads(fetch('https://api.polyhaven.com/assets?t=textures'))[key]
    record=dict(source='https://polyhaven.com/a/'+key,authors=info['authors'],license='CC0-1.0',
                terms='https://polyhaven.com/license',files={k:table[v]['1k']['jpg']
                for k,v in [('Color','Diffuse'),('Normal','nor_dx'),('ARM','arm')]})
for k,d in record['files'].items():
    assert d['url'].startswith('https://dl.polyhaven.org/')
    data=fetch(d['url'])
    assert len(data)==d['size'] and hashlib.md5(data).hexdigest()==d['md5']
    assert d.setdefault('sha256',hashlib.sha256(data).hexdigest())==hashlib.sha256(data).hexdigest()
    (stage/(k+'.jpg')).write_bytes(data)
manifest.write_text(json.dumps(record,indent=2))
