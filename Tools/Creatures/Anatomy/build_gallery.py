from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
P=ROOT/'Assets/Creatures/NibblerAnatomy/Previews'
R=ROOT/'Assets/ConceptReferences/SquirrelMutationStudy'
old=Path('C:/Users/Alastair Scott/.t3/userdata/attachments/bb3d9167-c995-484e-9067-a9e4c7f4bd1a-4a39f255-705b-42b0-86f7-ba400d255f85.png')
def figure(path,label):
    return f'<figure><img src="{path.as_posix()}" alt="{label}"><figcaption>{label}</figcaption></figure>'
html='''<!doctype html><html><head><meta charset="utf-8"><style>
*{box-sizing:border-box}body{margin:0;color:var(--foreground);font-family:var(--font-sans)}
figure{margin:0}img{display:block;width:100%;height:auto}figcaption{font-size:13px;padding:7px 0 14px;font-weight:600}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:12px}.pair img{aspect-ratio:4/3;object-fit:contain;background:#000}
p{font-size:13px;line-height:1.5;margin:0 0 14px}details{margin-top:10px}summary{cursor:pointer;font-size:14px;margin-bottom:10px}
@media(max-width:480px){.pair{gap:8px}figcaption{font-size:11px}}
</style></head><body>'''
html+='<p>Actual Blender clay renders. The tail volume marks the intended fur silhouette.</p>'
html+=figure(P/'side.png','Tail sweeping up and away from the body')
html+='<div class="pair">'+figure(old,'Previous: rectangular cheek connector')+figure(P/'head-side.png','Rebuilt: tapered muzzle and continuous jaw')+'</div>'
html+='<div class="pair">'+figure(R/'04-mutated.png','Target reference')+figure(P/'threequarter.png','Current clay anatomy')+'</div>'
html+='<details><summary>Front and head inspection</summary><div class="pair">'+figure(P/'front.png','Front view')+figure(P/'head-threequarter.png','Head three quarter')+'</div></details>'
html+='<p>Shape study only. Textures, fur and animation have not been transferred to this rebuild.</p></body></html>'
(P/'AnatomyReview.html').write_text(html,encoding='utf-8')
print(P/'AnatomyReview.html')
