"""Fetch the six CC0 sets using Poly Haven metadata. Reuse the pinned manifest on later runs."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import Request, urlopen
import hashlib, json, time

root=Path(__file__).resolve().parents[3]
stage=root/'Saved/PackImport/Forest'
source=root/'Assets/ThirdParty/PolyHaven/Forest'
sets=dict(Fern='fern_02',Grass='grass_medium_02',Shrub='shrub_02',Log='dead_tree_trunk',
          Mud='mud_forest',Litter='forest_leaves_03')

def fetch(url):
    for attempt in range(3):
        try:
            req=Request(url,headers={'User-Agent':'Drey Blackpine CC0 art preparation'})
            with urlopen(req,timeout=45) as f:
                return f.read()
        except OSError:
            if attempt==2:
                raise
            time.sleep(2)

def inventory():
    records={}
    db={}
    for kind in ('models','textures'):
        db.update(json.loads(fetch('https://api.polyhaven.com/assets?t='+kind)))
    for name,key in sets.items():
        table=json.loads(fetch('https://api.polyhaven.com/files/'+key))
        files={}
        if name not in ('Mud','Litter','Grass'):
            gltf=table['gltf']['1k']['gltf'].copy()
            deps=gltf.pop('include')
            files.update(Scene=gltf,Buffer=deps[key+'.bin'])
        for role,field in [('Color','Diffuse'),('Normal','nor_dx'),('ARM','arm'),('Alpha','Alpha')]:
            if field in table and not (name=='Grass' and role=='Alpha'):
                files[role]=table[field]['1k']['png' if field=='Alpha' else 'jpg']
        records[name]=dict(source='https://polyhaven.com/a/'+key,authors=db[key]['authors'],
            license='CC0-1.0',terms='https://polyhaven.com/license',files=files)
    return records

def download(job):
    name,role,info=job
    assert info['url'].startswith('https://dl.polyhaven.org/')
    target=stage/'raw'/name/info['url'].split('/')[-1]
    target.parent.mkdir(parents=True,exist_ok=True)
    data=target.read_bytes() if target.exists() else fetch(info['url'])
    assert len(data)==info['size'] and hashlib.md5(data).hexdigest()==info['md5'],target
    digest=hashlib.sha256(data).hexdigest()
    assert digest==info.setdefault('sha256',digest)
    if not target.exists():
        target.write_bytes(data)
    print(name,role,len(data),flush=True)

if __name__=='__main__':
    manifest=source/'source.json'
    records=json.loads(manifest.read_text()) if manifest.exists() else inventory()
    jobs=[(k,r,f) for k,rec in records.items() for r,f in rec['files'].items()]
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(download,jobs))
    if not manifest.exists():
        source.mkdir(exist_ok=True,parents=True)
        manifest.write_text(json.dumps(records,indent=2))
    print('Verified',len(jobs),'files',sum(f['size'] for k,r,f in jobs),'bytes')
