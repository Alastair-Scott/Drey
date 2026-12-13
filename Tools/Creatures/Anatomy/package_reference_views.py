from pathlib import Path
import json,hashlib,struct,zipfile,html
ROOT=Path('C:/Projects/Random/xy-game');P=ROOT/'Assets/ConceptReferences/NibblerMultiView-v1'
original=ROOT/'Assets/ConceptReferences/SquirrelMutationStudy'
lineage={
 'normal-left':[str(original/'01-unmutated.png'),str(original/'05-unmutated-turnaround.png')],
 'normal-right':['normal-left.png',str(original/'01-unmutated.png')],
 'normal-front':['normal-left.png',str(original/'01-unmutated.png')],
 'normal-back':['C:/Users/Alastair Scott/.codex/generated_images/01a26ae3-bc37-71d0-8f98-4bb2554abaa0/exec-523fb47b-103c-4a8a-8a5b-8d2c040ac3ae.png','normal-front.png','normal-left.png'],
 'mutant-left':['Supporting/mutant-threequarter.png'],
 'mutant-right':['mutant-left.png'],
 'mutant-front':['mutant-left.png',str(original/'06-mutated-turnaround.png')],
 'mutant-back':['mutant-left.png','mutant-front.png']}
manifest={'tool':'built-in imagegen','purpose':'Reference illustrations for image-to-3D and modelling; not Blender renders','date':'2026-12-12','view_convention':'Animal left profile faces image left; animal right profile faces image right','precision':'Approximate orthographic art references, not exact mesh projections','images':[]}
for stem,inputs in lineage.items():
 path=P/(stem+'.png');data=path.read_bytes();assert data[:8]==b'\x89PNG\r\n\x1a\n';width,height=struct.unpack('>II',data[16:24]);assert (width,height)==(1536,1024)
 assert (P/(stem+'-prompt.txt')).is_file()
 manifest['images'].append({'file':path.name,'form':stem.split('-')[0],'view':stem.split('-')[1],'width':width,'height':height,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'prompt':stem+'-prompt.txt','inputs':inputs,'visual_review':'Inspected generated output for identity, major anatomy, camera direction, tail silhouette and full framing; minor view differences remain.'})
(P/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
css='''*{box-sizing:border-box}body{margin:0;font-family:var(--font-sans);color:var(--foreground)}nav{display:flex;gap:18px;margin:0 0 12px}button{font:inherit;font-size:14px;background:none;color:var(--foreground);border:0;border-bottom:2px solid transparent;padding:6px 0;cursor:pointer}button[aria-pressed="true"]{border-color:var(--foreground);font-weight:700}.view{display:grid;grid-template-columns:1fr 1fr;gap:12px}.view[hidden]{display:none}figure{margin:0}img{display:block;width:100%;height:auto}figcaption{font-size:13px;font-weight:600;margin:7px 0}p{font-size:12px;line-height:1.45;margin:10px 0 0}'''
page='<!doctype html><html><head><meta charset="utf-8"><style>'+css+'</style></head><body><nav aria-label="Reference angle">'
for i,view in enumerate(['left','right','front','back']):page+=f'<button data-view="{view}" aria-pressed="{str(i==0).lower()}">{view.title()}</button>'
page+='</nav>'
for i,view in enumerate(['left','right','front','back']):
 page+=f'<div class="view" data-view="{view}"'+(' hidden' if i else '')+'>'
 for form,label in [('normal','Unmutated'),('mutant','Mutated')]:page+=f'<figure><img src="{(P/(form+"-"+view+".png")).as_posix()}" alt="{label}, {view} view"><figcaption>{label}</figcaption></figure>'
 page+='</div>'
page+='''<p>Eight individual PNGs. Choose a view to compare forms. Upload one form at a time using the separate files.</p><script>document.querySelectorAll('button[data-view]').forEach(b=>b.addEventListener('click',()=>{document.querySelectorAll('button[data-view]').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));document.querySelectorAll('.view').forEach(p=>p.hidden=p.dataset.view!==b.dataset.view)}));</script></body></html>'''
(P/'ReferenceReview.html').write_text(page,encoding='utf-8')
archive=P.parent/'NibblerMultiView-v1.zip'
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED) as z:
 for path in sorted(P.rglob('*')):
  if path.is_file():z.write(path,arcname='NibblerMultiView-v1/'+path.relative_to(P).as_posix())
with zipfile.ZipFile(archive) as z:assert z.testzip() is None
print(json.dumps({'final_views':len(manifest['images']),'all_dimensions':'1536x1024','zip_crc':'passed','zip_bytes':archive.stat().st_size,'archive':str(archive)},indent=2))
