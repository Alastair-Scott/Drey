from pathlib import Path
from base64 import b64encode
from html import escape
import zipfile,struct
base=Path(__file__).resolve().parent
web=True
def pic(key,alt):
    src='data:image/jpeg;base64,'+b64encode((base/'Web'/(key+'.jpg')).read_bytes()).decode() if web else 'Art/'+key+'.png'
    return f'<img src="{src}" width="1672" height="941" alt="{escape(alt)}">'
def frame(key,alt,overlay=''):
    return f'<div class="frame">{pic(key,alt)}<svg viewBox="0 0 1600 900" aria-hidden="true">{overlay}</svg></div>'
def t(x,y,s,size=24,col='#fff',weight=650,anchor='start',space=1,mono=False):
    fam='monospace' if mono else 'Arial, sans-serif'
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="{fam}" font-size="{size}" font-weight="{weight}" letter-spacing="{space}" fill="{col}">{escape(s)}</text>'
def rect(x,y,w,h,c):return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}"/>'
def line(x,y,X,Y,c='#ffffff70',width=2):return f'<path d="M{x} {y} L{X} {Y}" fill="none" stroke="{c}" stroke-width="{width}"/>'
a='#ffb747'
ice='#a3eff5'
white='#fff'
def fade(name,side=False):
    orient='x2="1" y2="0"' if side else 'x2="0" y2="1"'
    stops=[(0,'.97'),(.22,'.8'),(.52,'0'),(.79,'0'),(1,'.5')] if side else [(0,'.94'),(.23,'0'),(.65,'0'),(.89,'.75'),(1,'.98')]
    return '<defs><linearGradient id="'+name+'" '+orient+'>'+''.join(f'<stop offset="{i}" stop-color="#000" stop-opacity="{op}"/>' for i,op in stops)+'</linearGradient></defs>'+rect(0,0,1600,900,f'url(#{name})')
def logo(x=56,y=52):
    return f'<g transform="translate({x},{y})"><path fill="{a}" d="M0 40L15 0H28L13 40ZM20 40L35 0H48L33 40Z"/></g>'+t(x+61,y+40,'DREY',54,white,950,space=4)
def target(x,y):
    return f'<g transform="translate({x},{y})" stroke="{a}" fill="none"><circle r="29" stroke-width="2"/><path stroke-width="4" d="M-44 0H-19M19 0H44M0 -44V-19M0 19V44"/><circle r="6" fill="{a}"/></g>'
def cta(x,y,label,w=290):
    return f'<path d="M{x} {y}h{w}v52l-18 18h-{w-18}z" fill="{a}"/>'+t(x+23,y+45,label,27,'#111',800)+t(x+w-28,y+45,'››',33,'#111',800,'end')
def team(x,y,wide):
    rows=[('ASH','HOST'),('FINCH','READY'),('ROOK','READY'),('+  INVITE FRIEND','STEAM')]
    return t(x,y,'CREW   03 / 04',23,ice,700,mono=True)+''.join(line(x,y+20+i*56,x+wide,y+20+i*56)+t(x,y+58+i*56,n,24,white,700)+t(x+wide,y+58+i*56,r,20,a if i==3 else ice,600,'end',1,True) for i,(n,r) in enumerate(rows))
def lobby(k):
    if k=='bridge':
        s=fade('bridge')+logo()+t(1540,85,'FRIENDS ONLY    /    STEAM',23,white,600,'end',1,True)
        s+=rect(0,250,424,410,'#000000b8')+rect(0,251,6,409,a)+t(50,309,'01    /    RECOVERY',21,a,700,mono=True)+t(48,375,'BLACKPINE',58,white,900,space=-2)+t(50,419,'Station 09 has gone silent.',25,white,500,space=0)+t(50,455,'Retrieve the archive core.',25,white,500,space=0)+line(50,494,376,494)
        s+=t(50,542,'FOREST MOON',22,ice,700,mono=True)+t(50,581,'Heavy fog   /   12–15 min',24,white,500,space=0)+t(50,621,'Threat    II  /  III',22,white,600,space=1)
        s+=target(1032,408)+line(1052,386,1130,303,a,3)+line(1130,303,1345,303,a,3)+t(1132,287,'BLACKPINE',27,white,850,space=2)
        s+=rect(1190,426,410,300,'#000000ce')+team(1220,472,323)+t(55,833,'[ L ]   LOADOUT       [ M ]   MISSION BRIEF',23,white,600,mono=True)+cta(1250,784,'LAUNCH')
        return frame(k,'A holographic spiral galaxy aboard the bridge. Blackpine selected. Three players ready, one Steam invite slot.',s)
    if k=='orbit':
        s=fade('orb1')+fade('orb2',True)+logo()+t(1540,85,'PRIVATE ORBIT    /    03 OF 04',23,white,600,'end',1,True)
        s+=t(60,229,'RECOVERY    /    01',23,a,mono=True)+t(53,316,'BLACKPINE',83,white,900,space=-3)+t(59,373,'Recover the Station 09 archive.',27,white,500,space=0)+t(59,421,'12–15 MIN     /     DENSE FOG',21,ice,600,mono=True)
        s+=team(60,520,368)+target(850,380)+line(873,361,1010,248,a,3)+line(1010,248,1264,248,a,3)+rect(1010,190,254,56,'#000000e6')+t(1030,228,'STATION 09',26,white,800,space=3)+cta(58,788,'DEPLOY',370)+t(1538,833,'[ L ]  LOADOUT      [ M ]  VALLEY MAP',22,white,600,'end',1,True)
        return frame(k,'Orbital briefing with a surface target, mission summary, deployment control and Steam invite.',s)
    s=fade('bay')+logo()+t(800,63,'BLACKPINE',39,white,900,'middle',3)+t(800,101,'STATION 09    /    RECOVERY',20,a,650,'middle',2,True)+t(1540,78,'SQUAD FULL   04 / 04',23,ice,650,'end',1,True)
    for x,n,r in [(351,'ASH','HOST'),(629,'FINCH','READY'),(997,'ROOK','READY'),(1307,'PIP','READY')]:
        s+=rect(x-99,707,198,72,'#000000cb')+t(x,737,n,26,white,800,'middle',2)+t(x,766,r,19,ice,600,'middle',2,True)
    s+=t(56,847,'[ M ]  MISSION     [ L ]  LOADOUT     [ F ]  FRIENDS',22,white,600,mono=True)+cta(1207,805,'LAUNCH PODS',335)
    return frame('bay','Four suited friends stand in front of their drop pods with ready states, loadout and launch controls.',s)
def route():
    main='M142 560 Q165 450 213 430 L327 379 Q366 306 449 301 L527 298 Q590 287 603 370 L662 471 L665 505 L871 500 Q922 503 947 420 Q955 365 1014 360 L1082 300 Q1140 292 1165 251 L1226 234 Q1270 221 1268 270 L1316 355 L1326 480 Q1392 520 1383 619 L1383 696'
    alt='M142 560 Q218 570 318 636 Q381 679 469 654 L573 631 Q620 625 665 505'
    s=rect(0,0,1600,900,'#03080d40')
    for d,c,dash in [(main,a,'none'),(alt,ice,'15 10')]:
        s+=f'<path d="{d}" fill="none" stroke="#000a" stroke-width="13"/><path d="{d}" fill="none" stroke="{c}" stroke-width="6" stroke-dasharray="{dash}" stroke-linejoin="round"/>'
    for x,y,idx,lab,w in [(142,560,'1','POD HOLLOW',228),(747,503,'2','SPILLWAY MILL',267),(1192,239,'3','STATION 09',211),(1383,694,'4','FREIGHT PAD',238)]:
        s+=f'<circle cx="{x}" cy="{y}" r="30" fill="{a}" stroke="#0a0a0a" stroke-width="5"/>'+t(x,y+11,idx,32,'#000',900,'middle')+rect(x-w//2,y-93,w,54,'#050709ee')+t(x,y-56,lab,26,white,800,'middle')
    s+=rect(290,203,286,54,'#000d')+t(433,240,'RIDGE   /   CACHE',24,a,750,'middle',1,True)+rect(270,709,292,54,'#000d')+t(416,745,'CREEK   /   FOG',24,ice,750,'middle',1,True)
    s+=t(1520,83,'N',27,white,800,'middle')+'<path d="M1520 95l-17 57 17-12 17 12z" fill="white"/>'
    return frame('terrain','Aerial route from the western clearing. Ridge and creek meet at the central mill. Cross the river, climb northeast to the lab and descend south to extraction.',s)
lobbies=[('A','Galaxy table','bridge','Pick the mission at the chart table. Invite a friend while the host briefs the crew.'),('B','Orbital survey','orbit','The host picks a landing site from orbit. Everyone sees the objective and conditions before committing.'),('C','Drop bay','bay','See each suit and ready state beside its pod. Launch takes the crew straight into the descent.')]
beats=[('descent','Descent','Four pods. One clearing.','The camera follows your pod through cloud. The radio cuts out just before impact.'),('hollow','01   Pod Hollow','Reach the mill','Follow the sound of running water. The first squirrel stays still until a player gets close. Its chitter gives the squad a second to react.'),('mill','02   Spillway Mill','Restart the turbine','Reset the yard breaker and the spillway relay in either order. Springheels jump from the log stacks. The restored lights reveal the route uphill.'),('vault','03   Station 09','Recover the archive core','A Bulwark blocks the clean room. Open the archive, then carry the core through the service exit. Taking it trips the alarm and wakes the nest.'),('pad','04   Freight Pad','Extract with the core','Dock the core at the beacon. Hold for 90 seconds as the Matriarch breaks through the trees. Board when the shuttle lands, even if she is still alive.')]
roles=[('Ash','Lead','Marks a rally point in the fog.'),('Finch','Scout','Spots movement in the canopy.'),('Rook','Heavy','Covers exposed crossings.'),('Pip','Medic','Gets downed friends back up.')]
css="""*{box-sizing:border-box}body{margin:0;background:#000;color:#fff;font:16px/1.45 system-ui,sans-serif}main{max-width:1020px;margin:auto;padding:32px 3.5% 60px}h1,h2,h3,p,figure{margin:0}h1{font-size:clamp(40px,7vw,80px);letter-spacing:-.06em;line-height:1.1}header{margin-bottom:32px}nav{display:flex;gap:18px;flex-wrap:wrap;margin:18px 0}a{color:inherit;text-underline-offset:5px}h2{font-size:clamp(25px,4vw,34px);letter-spacing:-.03em;line-height:1.2;margin-bottom:15px}h3{font-size:20px;line-height:1.25;margin:0 0 12px}strong,.num{color:#ffb747}p{max-width:74ch;font-size:15px;margin-top:8px}article{margin-bottom:28px}section{margin:30px 0;border-top:1px solid #383838;padding-top:24px}.frame{position:relative;width:100%;overflow:hidden;background:#000}.frame img,.frame svg{display:block;width:100%;height:auto}.frame svg{position:absolute;inset:0}.roles,.pair,.grid{display:grid;grid-template-columns:1fr 1fr;gap:20px 16px}.roles{grid-template-columns:repeat(4,1fr)}.roles b,.pair b{display:block}.roles p,.pair p{font-size:14px}.grid figure:first-child{grid-column:1/-1}.grid figcaption{margin:12px 0 8px}figcaption b{font-size:19px}figcaption strong{display:block;font:700 13px monospace;letter-spacing:.06em;text-transform:uppercase;margin:2px 0 4px}footer{border-top:1px solid #383838;padding-top:16px;font-size:13px}button{font:inherit;border:none;background:none;color:inherit;padding:6px 0;cursor:pointer;border-bottom:2px solid transparent}button[aria-pressed=true]{border-color:currentColor;font-weight:700}[hidden]{display:none!important}@media(max-width:620px){main{padding:18px 12px}.grid,.pair{grid-template-columns:1fr;gap:8px}.roles{grid-template-columns:1fr 1fr;gap:4px 12px}p{font-size:14px}nav{gap:13px;font-size:13px}}"""
def page(inline=False):
    extra='html,body{background:transparent;color:var(--foreground);font-family:var(--font-sans)}main{max-width:none;padding:0}nav{margin:0 0 12px;font-size:14px;gap:4px 14px}@media(max-width:610px){nav{font-size:13px;gap:2px 12px}}article{margin:0}strong,.num{color:var(--foreground)}.grid{display:block}' if inline else ''
    h='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Drey / Blackpine</title><style>'+css+extra+'</style></head><body><main>'
    players=frame('crew','Orange lead, green scout, ochre heavy and white medic in matching industrial pressure suits.')+'<div class="roles">'+''.join(f'<p><b>{n} / {r}</b>{d}</p>' for n,r,d in roles)+'</div><p>Each suit suggests a role. Anyone can restart the mill, carry the core or call the shuttle.</p>'
    valley=route()+'<div class="pair"><p><b>Ridge road</b>Longer sightlines and a supply cache. Gallnuts spit from the rocks above the trail.</p><p><b>Creek shortcut</b>Follow the water through dense fog. Listen for Nibblers in the ferns. Both paths meet at the mill.</p></div>'
    scenes=[]
    for i,(k,n,obj,desc) in enumerate(beats):
        overlay=''
        if i:
            overlay=fade('f'+k)+rect(49,49,5,76,a)+t(73,76,n.upper(),21,a,700,mono=True)+t(72,118,obj.upper(),32,white,750)
            if i>1:overlay+=t(1545,97,['','','RELAYS   1 / 2','CORE   0 / 1','ARRIVAL   00:47'][i],25,white,700,'end',1,True)
        scenes.append('<figure>'+frame(k,desc,overlay)+f'<figcaption><strong>{n}</strong><b>{obj}</b><p>{desc}</p></figcaption></figure>')
    if inline:
        parts=[(l+' / '+n,lobby(k)+'<p>'+d+'</p>') for l,n,k,d in lobbies]+[('Crew',players),('Map',valley)]+[(('Drop','Hollow','Mill','Lab','Boss')[i],s) for i,s in enumerate(scenes)]
        h+='<nav aria-label="Concept views">'+''.join(f'<button aria-pressed="{str(i==0).lower()}">{n}</button>' for i,(n,_) in enumerate(parts))+'</nav>'+''.join('<article'+(' hidden' if i else '')+'>'+s+'</article>' for i,(_,s) in enumerate(parts))+"""<script>const tabs=document.querySelectorAll('button');tabs.forEach((b,i)=>b.onclick=()=>{tabs.forEach(t=>t.setAttribute('aria-pressed',String(t===b)));document.querySelectorAll('article').forEach((a,j)=>a.hidden=i!==j)})</script>"""
    else:
        h+='<header><h1>Drey / Blackpine</h1><p>Station 09 stopped transmitting at first light. Recover the archive core and bring it back to orbit.</p><nav><a href="#lobby">Lobby</a><a href="#crew">Crew</a><a href="#map">Route</a><a href="#mission">Mission</a></nav></header><section id="lobby"><h2>Orbital lobby</h2>'
        for l,n,k,d in lobbies:h+=f'<article><h3><span class="num">{l}</span> / {n}</h3>'+lobby(k)+'<p>'+d+'</p></article>'
        h+='</section><section id="crew"><h2>Recovery crew</h2>'+players+'</section><section id="map"><h2>Blackpine Valley</h2>'+valley+'</section><section id="mission"><h2>One drop / 12–15 minutes</h2><div class="grid">'+''.join(scenes)+'</div></section><footer>Static concept study. Built-in imagegen artwork with proposed interface and map overlays. Timing and abilities are design targets.</footer>'
    return h+'</main></body></html>'
(base/'Blackpine.html').write_text(page(),encoding='utf8')
(base/'Inline.html').write_text(page(True),encoding='utf8')
print('Board bytes', (base/'Blackpine.html').stat().st_size)
assert (base/'Blackpine.html').stat().st_size<=524288
web=False
(base/'Studio.html').write_text(page(),encoding='utf8')
(base/'Prompts.md').write_text('# Drey / Blackpine\n\nBuilt-in imagegen. The HUDs and route are separate vector overlays.\n\n'+'\n'.join('## '+p.stem+'\n\n'+p.read_text(encoding='utf-8-sig')+'\n' for p in sorted((base/'Prompts').glob('*.txt'))),encoding='utf8')
art=list((base/'Art').glob('*.png'))
assert len(art)==10 and all((base/'Prompts'/(p.stem+'.txt')).exists() for p in art)
for p in art:print(p.name,struct.unpack('>II',p.read_bytes()[16:24]))
with zipfile.ZipFile(base.with_suffix('.zip'),'w',compression=zipfile.ZIP_DEFLATED) as z:
    for p in art+[base/'Studio.html',base/'Prompts.md']:z.write(p,p.relative_to(base).as_posix())
with zipfile.ZipFile(base.with_suffix('.zip')) as z:assert z.testzip() is None

