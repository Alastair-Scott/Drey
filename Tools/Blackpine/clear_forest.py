"""Check decorative meshes, which visibility and capsule sweeps intentionally ignore."""
import json
import math
from pathlib import Path

root=Path(__file__).resolve().parents[2]
out=root/'Saved/Blackpine/Phase6'
plan=json.loads((root/'Docs/Blackpine/encounters.json').read_text())
radii={'Spruce':.50,'Column':.55,'Shrub':1.,'Fern':.72,'Grass':.45,'Log':1.56,
       'Fungi':.57,'Root':1.92,'Slash':1.04,'Snag':1.15}
escapes=plan['hollow']['pairs']


def segment(x,y,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]
    t=max(0,min(1,((x-a[0])*dx+(y-a[1])*dy)/(dx*dx+dy*dy)))
    return math.hypot(x-a[0]-dx*t,y-a[1]-dy*t)


def corridors(branch):
    end=branch['subject']
    a=math.radians(branch['yaw'])
    u,w=math.cos(a),math.sin(a)
    for lane in (-1.5,0,1.5):
        start=(branch['gate'][0]-w*lane,branch['gate'][1]+u*lane)
        # Pawn and shoulder view when approaching to 4 m. Keep the final segment open across lanes.
        for advance in (0,7,12,22,24):
            x,y=start[0]+u*advance,start[1]+w*advance
            for p in ((x,y),(x-u*2.6-w*.6,y-w*2.6+u*.6)):
                yield p,end


rays={name:list(corridors(b)) for name,b in plan['turn']['branches'].items()}


def gaps(key,row):
    x,y,z,yaw,pitch,roll,sx,sy,sz=row
    group=key.rstrip('ABC123')
    radius=radii[group]*max(sx,sy)
    if group in ('Spruce','Column') and sz<.56:
        radius=3.5*sx
    if group in ('Spruce','Column','Log','Snag','Slash','Root'):
        for i,(a,b) in enumerate(escapes):
            if x<20:
                yield 'Flee'+str(i),segment(x,y,a,b)-radius
    if x<16:
        # Four starting eyes and their short squirrel lanes.
        for i,(a,b) in enumerate(escapes):
            for eye in ((0,-7.5+i*5),(-2.6,-6.9+i*5)):
                if group not in ('Grass','Slash','Fungi') or sz>.32:
                    yield 'Hollow',segment(x,y,eye,a)-radius
    for name,lines in rays.items():
        if math.dist([x,y],lines[0][1][:2])<38:
            gap=min(segment(x,y,p,end) for p,end in lines)
            yield name,gap-radius


def clear(stands,prune=False):
    margins={}
    for key,rows in stands.items():
        keep=[]
        for row in rows:
            checks=list(gaps(key,row))
            if any(gap<.55 for name,gap in checks):
                assert prune,(key,row,checks)
                continue
            for name,gap in checks:
                margins[name]=min(margins.get(name,999),gap)
            keep.append(row)
        if prune:
            stands[key]=keep
    assert len(margins)==7,margins
    return dict(marginMetres={key:round(d,3) for key,d in sorted(margins.items())},
                counts={key:len(rows) for key,rows in stands.items()})


if __name__=='__main__':
    report=clear(json.loads((out/'stands.json').read_text()))
    print(report)
    (out/'clearance.json').write_text(json.dumps(report,indent=2))
