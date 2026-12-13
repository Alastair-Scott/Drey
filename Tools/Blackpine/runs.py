"""Blender, after Phase 5. Seat cable, lamps and planting on the actual render triangles in metres."""
from pathlib import Path
import json
import sys
from math import atan2, degrees, sin, cos, pi, dist, hypot
from random import Random
import bpy
from mathutils import Vector
import numpy as np

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
import valley as v
from clear_forest import segment

root=v.OUT
out=root/'Phase8'
out.mkdir(exist_ok=True)
v.OUT=out
rng=Random(301)
rand=rng.uniform
V=Vector
up=V((0,0,1))
bpy.ops.wm.fbx_import(filepath=str(root/'Phase5/SM_Watershed.fbx'))
mesh=bpy.context.selected_objects[0].data
xyz=np.empty(len(mesh.vertices)*3,np.float32)
mesh.vertices.foreach_get('co',xyz)
xyz=xyz.reshape(-1,3)
xs,ys=np.unique(xyz[:,0]),np.unique(-xyz[:,1])
heights=xyz[:,2].reshape(len(ys),len(xs))
assert np.all(xyz[:len(xs),0]==xs)
bpy.ops.wm.read_factory_settings(use_empty=True)


def floor(x,y):
    i=xs.searchsorted(x)-1
    j=ys.searchsorted(y)-1
    u=(x-xs[i])/(xs[i+1]-xs[i])
    w=(y-ys[j])/(ys[j+1]-ys[j])
    return float(heights[j,i]*(1-max(u,w))+heights[j+1,i+1]*min(u,w)
                 +heights[j,i+1]*max(u-w,0)+heights[j+1,i]*max(w-u,0))


def seat(p,dz=0):
    return V((p.x,p.y,floor(p.x,p.y)+dz))


def along(path,s):
    for a,b in zip(path,path[1:]):
        delta=V((b[0]-a[0],b[1]-a[1],0))
        if s<=delta.length:
            return seat(V(a)+delta.normalized()*s),delta.normalized()
        s-=delta.length
    raise ValueError(s)


def wire(points,r=.022,colour=(.035,.028,.022)):
    for a,b in zip(points,points[1:]):
        if (a-b).length>.002:
            v.pole(a,b,r,colour,7)


def hanging(a,b,sag):
    wire([a.lerp(b,t)-up*(4*sag*t*(1-t)) for t in (i/22 for i in range(23))])


def lead(a,b,run,inside):
    # Pulled slack coiled in the leaf litter, then trailing to a severed end.
    c=seat(b-run*.6,.023)
    wire([a.lerp(c,t)+run*(.21*sin(t*pi))-up*(a.z-c.z)*.23*sin(t*pi)
          for t in (i/15 for i in range(16))])
    lead=[c]
    for i in range(1,56):
        t=i/55
        p=c+run*(t*1.83+.54*sin(2.65*pi*t))+inside*(.44*(1-cos(2.65*pi*t)))
        lead.append(seat(p,.023+.026*sin(3*pi*t)**4))
    wire(lead)
    v.pole(lead[-2],lead[-1],.037,v.brass,8)


def angles(x,y,z):
    # UE +X in the panel direction, +Y out from the lamp, +Z up its bracket.
    return [degrees(atan2(x.z,hypot(x.x,x.y))),degrees(atan2(x.y,x.x)),degrees(atan2(-y.z,z.z))]


def vec(p):
    return [round(k,5) for k in p]


def store(collection,name,pos,rot,scale=1.):
    collection.append([name,vec(pos),vec(rot),scale])


paths={'Ridge':v.ridge,'Creek':v.creek,'Climb':v.ascent,'Freight':v.descent}
# Metres along each route, signed lateral offset, individual panels and the condition of the feed.
# T torn, S sagging, X collapsed. Lowercase light names indicate fallen hardware.
layout={
'Ridge':[(50,-3.8,'T',''),(119,3.3,'XT','dead'),(151,-3.3,'TS','fault'),
         (190,3.65,'S','Dead'),(213,-3.25,'ST','On'),(232,-3.6,'X',''),
         (263,3.1,'TSX','on'),(285,-3.45,'T','Dead'),(301,3.65,'ST',''),
         (321,-3.55,'SST','On'),(344,3.85,'XT','dead'),(352,-3.45,'ST','Fault')],
'Creek':[(46,-3.55,'X',''),(116,-3.5,'T','Dead'),(134,-3.15,'TS','on'),
         (167,2.8,'T',''),(189,-3.6,'STX','Fault'),(216,-3.45,'T','dead'),
         (244,-3.25,'ST','On'),(259,-3.1,'XT',''),(273,3.3,'SST','on'),
         (291,-3.55,'T','Dead'),(296,3.45,'TS','On')],
'Climb':[(7,-4.2,'XT','Dead'),(28,3.65,'TS','On'),(48,3.7,'S',''),
         (68,-3.6,'ST','on'),(103,3.42,'TSX','Dead'),(122,-3.5,'S','On'),
         (144,3.35,'ST','Fault'),(161,-3.8,'T',''),(177,-3.6,'X','dead'),
         (199,3.55,'ST','On'),(213,-3.3,'T','Dead'),(228,3.6,'ST','On')],
'Freight':[(12,-4.1,'ST','On'),(33,3.4,'TX','Dead'),(55,-3.4,'TS','fault'),
           (72,-3.4,'T',''),(101,3.3,'SST','On'),(127,-3.5,'XT','dead'),(146,3.8,'TS','On'),
           (160,-3.7,'X',''),(175,-3.6,'SST','Dead'),(189,4.5,'T','on'),(198,-5,'ST','On')]
}
stands=json.loads((root/'Phase6/stands.json').read_text())
trunks=[r[:2] for key,rows in stands.items() if key.startswith(('Spruce','Column')) for r in rows]
trunks.extend(r[:2] for r in json.loads((root/'scene.json').read_text())['trees'])
runs=[]
growth={}
min_gap=100
for route,items in layout.items():
    path=paths[route]
    for s,lateral,pattern,state in items:
        side=1 if lateral>0 else -1
        fallen=state.islower()
        # Keep posts on clear ground. Try a small shift along the shoulder to avoid trunks at bends.
        def placement(offset):
            centre,fwd=along(path,s+offset)
            inside=V((fwd.y,-fwd.x,0))*side
            p=centre-inside*abs(lateral)
            begin=p+fwd*(.86 if state else 0)
            last=begin+fwd*(len(pattern)*3.24)
            d=min(segment(x,y,p,last) for x,y in trunks)
            gap=min(segment(k.x,k.y,a,b) for a,b in zip(path,path[1:]) for k in (p,begin,last))
            rough=max(abs(seat(begin+fwd*i).z-seat(begin+fwd*(i+1)).z) for i in range(len(pattern)*3))
            score=min(d,1.6)+min(gap-2.55,0)*6-.04*abs(offset)-max(rough-.3,0)*4
            return score,p,fwd,inside,begin,gap
        # End before the log-stack spawn, the station entrance and the service reinforcement point.
        offsets={('Ridge',352):[-5],('Climb',228):[-6],('Freight',55):[-6]}.get(
            (route,s),[0,1,-1,2,-2,3,-3,4,-4,5,-5])
        _,p,fwd,inside,begin,gap=max((placement(t) for t in offsets),key=lambda item:item[0])
        if route=='Climb' and s==228:
            # Keep the final sightline to the open Station door entirely clear.
            p,fwd,inside=V((515.5,-166.5,36)),V((0,-1,0)),V((-1,0,0))
            begin=p+fwd*.86
            gap=4.5
        min_gap=min(min_gap,gap)
        run=dict(name=route+str(s),state=state,objects=[],origin=vec(seat(p)),gap=round(gap,2))
        runs.append(run)
        props=run['objects']
        camera=seat(p-fwd*7.5+inside*(abs(lateral)+.4),1.73)
        run['camera']=[vec(camera),vec(seat(p+fwd*1.2+inside*1.1,1.05))]
        for i,kind in enumerate(pattern):
            a=seat(begin+fwd*(i*3.24)-inside*rand(-.11,.11),-.07)
            b=seat(a+fwd*3+inside*rand(-.27,.26),-.07)
            x=(b-a).normalized()
            yaw=degrees(atan2(x.y,x.x))
            pitch=degrees(atan2(x.z,hypot(x.x,x.y)))
            roll=side*rand(51,76) if kind=='X' else rand(-8,8)
            store(props,'Sag' if kind=='S' else 'Torn',a,[pitch,yaw,roll])
            if kind!='X' and i%2==0:
                # Follow the far post's authored quadratic bow and rotate into its actual panel frame.
                r=roll*pi/180
                right=up.cross(x).normalized()
                axis=x.cross(right)
                top=axis*cos(r)+right*sin(r)
                across=right*cos(r)-axis*sin(r)
                bow=(1.6/2.1)**2
                if kind=='T':
                    stop=a+x*(3+.26*bow)+across*(.56*bow)+top*(1.6*.89)
                else:
                    stop=a+x*(3+.09*bow)-across*(.18*bow)+top*1.6
                hanging(a+top*1.74,stop,rand(.69,1.14))
                if i==0:
                    first=a+top*1.43
            for j in range(16):
                plant=a+fwd*rand(-.14,3.28)+inside*rand(-.8,.59)
                g=rng.choice(['GrassA','GrassB','FernA','FernB','ShrubA','ShrubB'] if j<7 else ['GrassA','GrassB','FernA'])
                h=rand(.65,1.23)
                growth.setdefault(g,[]).append([*vec(seat(plant,-.033)),rand(0,360),0,0,h,h,h])
        if not state:
            continue
        if fallen:
            foot=seat(p,.037)
            tip=seat(p-fwd*1.32+inside*1.12,.063)
            z=(tip-foot).normalized()
            y=(inside+up*.82)
            x=y.cross(z).normalized()
            y=z.cross(x)
        else:
            foot=seat(p,-.032)
            y=inside
            x=y.cross(up)
            z=up
        rot=angles(x,y,z)
        face=foot+z*1.75+y*.07
        store(props,'Post',foot,rot)
        store(props,'Dark' if state.lower()=='dead' else 'Live',face,rot,1.2)
        if state.lower()!='dead':
            run['light']=vec(face+y*.228)
            run['cd']=round(rand(21,31) if fallen else rand(58,92),1)
        if fallen:
            lead(foot+z*.1,foot-inside*.1+fwd*.5,fwd,inside)
        else:
            lead(foot+z*1.57+y*.065,foot+fwd*.55,fwd,inside)
        if pattern[0]!='X':
            hanging(foot+z*(.25 if fallen else 1.55),first,.19 if fallen else .32)
v.export('SM_LooseFeeds',False)
print('Shoulder gap',min_gap,'runs',len(runs))
for run in runs:
    print(run['name'],run['state'],run['gap'],run.get('light',''))
(out/'runs.json').write_text(json.dumps(dict(runs=runs,growth=growth),indent=1))
