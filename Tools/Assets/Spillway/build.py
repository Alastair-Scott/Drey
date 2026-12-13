"""Blender 5.2. Original geometry and periodic flow fields, in metres relative to the middle lip."""
from math import pi,tau,sin,cos,sqrt
from pathlib import Path
import random,json,struct
import numpy as np
import bpy

work=Path(__file__).resolve().parents[3]/'Saved/PackImport/Spillway'
work.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
rng=random.Random(4162)
rand=rng.uniform
sizes={}
verts,faces,uv,mask=[],[],[],[]
def sat(t):
    return min(1,max(0,t))


def field():
    # Three independent tileable fields for turbulent flow, billows and cellular froth.
    size=1024
    y,x=np.mgrid[:size,:size]/size
    r=np.random.default_rng(516)
    def noise(u,v,n):
        p=r.normal(size=(n,n))
        i,j=np.floor(u*n).astype(int),np.floor(v*n).astype(int)
        a,b=u*n-i,v*n-j
        a,b=a*a*(3-2*a),b*b*(3-2*b)
        return ((1-b)*((1-a)*p[j%n,i%n]+a*p[j%n,(i+1)%n])+
                b*((1-a)*p[(j+1)%n,i%n]+a*p[(j+1)%n,(i+1)%n]))
    def fbm(u,v,n):
        return sum(noise(u,v,n<<i)*.61**i for i in range(6))
    u=x+fbm(x,y,4)*.026
    v=y+fbm(y,x,5)*.029
    flow=fbm(u,v,12)
    mist=fbm(v,u,6)
    p=r.uniform(.08,.92,(29,29,2))
    u*=29
    v*=29
    d1=d2=np.full(x.shape,10.)
    for i in (-1,0,1):
        for j in (-1,0,1):
            a=np.floor(u).astype(int)+i
            b=np.floor(v).astype(int)+j
            dx,dy=p[a%29,b%29].transpose(2,0,1)
            d=(a+dx-u)**2+(b+dy-v)**2
            d2=np.minimum(d2,np.maximum(d1,d))
            d1=np.minimum(d1,d)
    cells=np.exp(-10*(np.sqrt(d2)-np.sqrt(d1)))
    pixels=np.stack([cells,.5+mist*.20,.5+flow*.21],axis=-1)
    header=struct.pack('<BBBHHBHHHHBB',0,0,2,0,0,0,0,0,size,size,24,32)
    (work/'T_SpillFlow.tga').write_bytes(header+(pixels.clip(0,1)*255).astype('u1').tobytes())


def grid(cols,rows,point):
    for i in range(rows+1):
        for j in range(cols+1):
            p,coord,m=point(j/cols,i/rows)
            k=len(verts)
            verts.append((p[0],-p[1],p[2]))
            uv.append((coord[0],1-coord[1]))
            mask.append((*map(sat,m),1.))
            if i and j:
                faces.append((k-cols-2,k-1,k,k-cols-1))


def export(name):
    key='SM_'+name
    data=bpy.data.meshes.new(key)
    data.from_pydata(verts,[],faces)
    data.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
    color=data.color_attributes.new(name='Flow',type='BYTE_COLOR',domain='POINT')
    color.data.foreach_set('color',np.asarray(mask,dtype=np.float32).ravel())
    layer=data.uv_layers.new()
    idx=np.empty(len(data.loops),np.int32)
    data.loops.foreach_get('vertex_index',idx)
    layer.data.foreach_set('uv',np.asarray(uv,np.float32)[idx].ravel())
    data.update()
    obj=bpy.data.objects.new(key,data)
    bpy.context.collection.objects.link(obj)
    obj.select_set(True)
    bpy.ops.export_scene.fbx(filepath=str(work/(key+'.fbx')),use_selection=True,axis_forward='-Y',
        axis_up='Z',bake_anim=False,mesh_smooth_type='FACE',colors_type='LINEAR')
    sizes[name]=dict(triangles=len(faces)*2,cm=(100*np.ptp(np.array(verts),axis=0)).round(2).tolist())
    print(name,sizes[name],flush=True)
    bpy.data.objects.remove(obj,do_unlink=True)
    bpy.data.meshes.remove(data)
    for a in (verts,faces,uv,mask):
        a.clear()


gates=[(-12,1.74,.88),(-6,1.23,.62),(0,2.19,1.),(6,1.45,.74),(12,1.96,.94)]
def block(x,y,z,w,d,h,k):
    for a,b in [(0,1),(0,-1),(1,1),(1,-1),(2,1),(2,-1)]:
        def pt(u,v):
            p=[x,y,z]
            for axis,t in [(a,b),((a+1)%3,2*u-1),((a+2)%3,(2*v-1)*b)]:
                p[axis]+=(w,d,h)[axis]*t*.5
            return p,(u*(w,d,h)[(a+1)%3]/2,v*(w,d,h)[(a+2)%3]/2),(k,.5,.5)
        grid(1,1,pt)


def weirs():
    # Seal the headrace. Deep shadow behind gaps in each flow, with wet metal courses and edge plates.
    block(0,-13.77,2.5,30.5,.8,13.2,.33)
    for x,speed,volume in gates:
        block(x,-7.05,1.74,4.32,13.3,12.38,.23)
        block(x,-.44,7.72,4.34,.77,.44,.54)
        for side in (-1,1):
            block(x+side*2.04,-.21,1.8,.20,.4,12.16,.74)
            for i in range(9):
                block(x+side*2.04,.01,7.34-1.33*i,.125,.086,.125,.92)
        for i in range(8):
            block(x,-.3,7.25-1.53*i,4.1,.24,.11,.51)
    export('Weirs')


def chutes(lace):
    for g,(x,speed,volume) in enumerate(gates):
        # Travel-time UVs stretch velocity naturally as water accelerates away from each sill.
        phase=g*3.91
        for strand in range(19 if lace else 1):
            if lace:
                start=rand(-2.06,2.06)
                width=rand(.065,.39) if strand>5 else rand(.37,.88)
                if strand in [0,1]:
                    start=(-1 if strand==0 else 1)*1.91
                drift=rand(-.73,.73)
                jet=rand(.12,.71)
                offset=rand(0,tau)
                end=rand(.54,1.19) if strand>7 else 1.08
            else:
                start=drift=jet=offset=0
                width=4.34
                end=1.04
            def sheet(u,v):
                top=.07 if lace else .21
                q=(v-top)/(1-top)
                t=max(0,q)*end
                f=t*1.6
                feed=min(v-top,0)/top*(1.25 if lace else 13.61)
                rise=sat(1+feed*1.65)
                lateral=start+width*(u-.5)
                loss=(1-volume)*.55+.055
                wave=sin(2.8*lateral+phase+3*t)+.52*sin(8*lateral-5*t+phase)
                curl=.038*wave+.024*sin(14*lateral+8*t+phase)
                arc=sin(t*5+offset+phase)
                bend=drift*t*t+.14*t*sin(t*7+offset)
                s=lateral*(1-loss*sat(4*t)+.07*t*arc)+bend+.075*wave*t
                if lace:
                    s+=.075*sin(14*t+offset)*t
                depth=.11*wave+.065*sin(lateral*11+7*t+phase)+.042*sin(23*lateral+t*21)
                y=-.18+feed+(speed+jet+depth)*f+.10*rise
                z=7.99+.22*volume+curl*(.85+t*1.3)-4.905*f*f
                if lace:
                    z+=rise*(.025+.065*jet)
                    y+=.075*rise
                edge=sat(min(u,1-u)*(4.8 if lace else 12))
                if lace:
                    edge*=sat((1-v)*9)*sat(v*20)
                else:
                    edge=1-(1-edge)*sat(9*t)
                return (x+s,y,z),((x+lateral)*.24+offset,(f+feed/speed)*.52+phase),(edge,t,volume if not lace else .42+jet*.72)
            grid(5 if lace else 68,43 if lace else 86,sheet)
    export('Lace' if lace else 'Chutes')


def boil():
    for g,(x,speed,vol) in enumerate(gates):
        hit=1.58*speed
        for i in range(7):
            cx=x+(0 if i==0 else rand(-1.65,1.65))
            cy=hit+(.95 if i==0 else rand(-.3,2.8))
            rx,ry=(3.45,4.25) if not i else (rand(.54,1.95),rand(.72,2.1))
            phase=rand(0,tau)
            def patch(u,v):
                a=u*tau
                r=(.006+.994*v)*(1+.11*sin(5*a+phase)+.065*cos(11*a))
                w=rx*r*cos(a)
                d=ry*r*sin(a)
                collar=.60*vol*max(0,1-abs(d+cy-hit)*.76)*sat(1-v)
                z=-4.10+collar*(.67+.27*sin(a*6+phase+v*15))+.07*i/7+.055*sin(4*w+phase)*v
                return (cx+w,cy+d,z),(u*2+phase,r*.77),(sat((1-v)*1.9),sat(collar*2.5),1 if not i else .68)
            grid(54 if not i else 29,14 if not i else 7,patch)
    export('Boil')


def clouds():
    for g,(x,speed,vol) in enumerate(gates):
        for i in range(21):
            hit=1.58*speed
            h=rand(.85,2.8)*vol
            a=rand(-1.24,1.24)
            cx,cy,z=x+rand(-2.1,2.1),hit+rand(.2,2.6),-4.02+rand(0,.92)
            if i>16:
                # Finer spray peeled from the flanks higher up the drop.
                z=rand(-1,6)
                cx=x+(-1 if i%2 else 1)*rand(1.62,2.)
                cy=speed*sqrt((8-z)/4.905)+rand(.16,.67)
                h*=.62
            phase=rand(0,1)
            def cloud(u,v):
                w=(u-.5)*h*2.75
                return (cx+cos(a)*w,cy+sin(a)*w,z+(v-.5)*h*2.13),(u,v),(phase,vol,.32 if i>16 else 1.)
            grid(2,2,cloud)
    export('Spindrift')


def spray():
    for x,speed,vol in gates:
        for i in range(265):
            size=rand(.011,.042)
            a=rand(-pi,pi)
            cx=x+rand(-2.,2.)
            cy=speed*1.58+rand(-.5,.88)
            params=(rand(0,1),rand(0,1),rand(.24,1.)*vol)
            def drop(u,v):
                w=(u-.5)*size
                return (cx+cos(a)*w,cy+sin(a)*w,-4.14+(v-.5)*size*2.4),(u,v),params
            grid(1,1,drop)
    export('Droplets')


field()
weirs()
chutes(False)
chutes(True)
boil()
clouds()
spray()
(work/'geometry.json').write_text(json.dumps(sizes,indent=2))
