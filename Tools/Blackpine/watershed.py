"""Generate Blackpine's visual terrain, stone and stream meshes. Run with Blender 5.2."""
from pathlib import Path
import sys
import json
import math
import random
import bisect
from math import sin, cos
import bpy
import bmesh
import numpy as np
from mathutils import noise, Vector

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import valley as v

falls = '--falls' in sys.argv
collision = '--collision' in sys.argv
out = v.OUT.parent/'Mill' if collision else v.OUT/('Phase9' if falls else 'Phase5')
out.mkdir(exist_ok=True)
rng = random.Random(9324)
rand = rng.uniform
rocks = []
placements = []
wakes = []
surface = {}
xs = sorted(list(range(-90,719))+[i+.5 for i in range(28,236)])
ys = sorted(list(range(-270,171))+[i+.5 for i in range(9,66)])


def seat(x,y):
    i,j = bisect.bisect(xs,x)-1,bisect.bisect(ys,y)-1
    a,b=xs[i:i+2]
    c,d=ys[j:j+2]
    t,u=(x-a)/(b-a),(y-c)/(d-c)
    return (surface[a,c]*(1-max(t,u))+surface[b,d]*min(t,u)
            +surface[b,c]*max(t-u,0)+surface[a,d]*max(u-t,0))


def wake(x,y,z,r):
    if 30<x<233 and r>.14:
        cy,h,w = stream(x)
        if abs(y-cy)<w+.2 and z+r>h-.12:
            wakes.append((x,y-cy,min(1.1,r)))


def emit(name, vertices, faces, colors, uv=None):
    if collision and name != 'SM_TalusCollider':
        return
    if (falls or '--water-only' in sys.argv) and name!='SM_Runs':
        return
    data = bpy.data.meshes.new(name)
    data.from_pydata([(x,-y,z) for x,y,z in vertices],[],[f[::-1] for f in faces])
    data.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
    attr = data.color_attributes.new(name='Masks',type='BYTE_COLOR',domain='POINT')
    attr.data.foreach_set('color',np.asarray(colors,dtype=np.float32).ravel())
    layer = data.uv_layers.new(name='UVMap')
    if uv is None:
        uv = [(x/8,y/8) for x,y,z in vertices] if name=='SM_Watershed' else [(x/4+z*.097,y/4+z*.123) for x,y,z in vertices]
    idx = np.empty(len(data.loops),np.int32)
    data.loops.foreach_get('vertex_index',idx)
    layer.data.foreach_set('uv',np.asarray(uv,np.float32)[idx].ravel())
    data.update()
    obj = bpy.data.objects.new(name,data)
    bpy.context.collection.objects.link(obj)
    obj.select_set(True)
    bpy.ops.export_scene.fbx(filepath=str(out/(name+'.fbx')),use_selection=True,axis_forward='-Y',
        axis_up='Z',bake_anim=False,mesh_smooth_type='FACE',colors_type='LINEAR')
    print(name,len(vertices),len(faces),flush=True)
    bpy.data.objects.remove(obj,do_unlink=True)
    bpy.data.meshes.remove(data)


def clear(*args,**kwargs):
    v.verts.clear()
    v.faces.clear()
    v.colours.clear()


# Replay the original seed, including the pine draws before the stone scatter.
def record(x,y,z,r):
    rocks.append((x,y,z,r))
    original(x,y,z,r)


if __name__ == '__main__':
    v.export = clear
    original = v.boulder
    v.boulder = record
    v.terrain()
    v.pine_tree()
    v.scatter()


def sat(x):
    return min(1,max(0,x))


def mix(a,b,t):
    return a+(b-a)*t


def stream(x):
    # Smooth the bends while retaining the grade and original low point.
    path = v.creek
    def sample(u,i):
        for a,b in zip(path,path[1:]):
            if u<=b[0]:
                return mix(a[i],b[i],(u-a[0])/(b[0]-a[0]))
        return path[-1][i]
    y = .5*sample(x,1)+.25*(sample(x-3,1)+sample(x+3,1))
    y += 5.62+.33*sin(.243*x)+.17*sin(.55*x)
    z = sample(x,2)-.092
    w = (1.85+.3*sin(.166*x)+.15*cos(x*.49))*sat(min(x-32,232-x)/6)
    return y,z,w


def rough(x,y):
    return noise.fractal((x*.37,y*.37,3.71),1.0,2.09,4,noise_basis='PERLIN_NEW')


def height(x,y):
    # Triangle interpolation matches the collision floor along the tread.
    ix,iy = 2*math.floor(x/2),2*math.floor(y/2)
    u,w = (x-ix)/2,(y-iy)/2
    z = grid[ix,iy]*(1-max(u,w))+grid[ix+2,iy+2]*min(u,w)
    return z+grid[ix+2,iy]*max(0,u-w)+grid[ix,iy+2]*max(0,w-u)


def bank(x,y,z):
    if 30<x<234 and y>0:
        center,surface,width = stream(x)
        edge = abs(y-center)-width
        bed = surface+.046+.34*min(.46,max(-1.5,edge))+.125*rough(x,y)
        z = mix(z,bed,sat(1.6-edge)*sat(min(x-30,234-x)/5))
    return z


grid = {(x,y):v.ground(x,y)[0] for x in range(-92,721,2) for y in range(-272,173,2)}
# Soften discontinuities on the high slopes, excluding roads and game floors.
for step in range(3):
    old = grid.copy()
    for (x,y),z in old.items():
        if -90<=x<=718 and -270<=y<=170 and v.field(x,y)[0]>1.2 and not 294<x<336:
            grid[x,y] = .4*z+.15*(old[x-2,y]+old[x+2,y]+old[x,y-2]+old[x,y+2])


def terrain(sample_only=False):
    verts,faces,colors = [],[],[]
    for y in ys:
        for x in xs:
            z = bank(x,y,height(x,y))
            d,base,wet = v.field(x,y)
            n = rough(x,y)
            cliff = sat((d-1.1)/5)
            verge = sat((d+3.25+1.25*n)/3)
            z += (.028+.14*verge+cliff*.88)*n
            if 30<x<234 and abs(y-stream(x)[0])<3.1:
                z = bank(x,y,z)
                verge *= .24
            # Keep the cosmetic ground below both fixed spillway aprons, including the hinge seam.
            if -33 <= y <= -23 and (292 <= x <= 296 or 334 <= x <= 338):
                z = min(z, 5.965)
            surface[x,y] = z
            if sample_only:
                continue
            # R is gravel, G moss, B exposed strata. Break up the path edges.
            gravel = 1-verge
            basalt = cliff*verge
            gain = .83+.14*n+.13*noise.noise((x*.074,y*.074,.6))
            colors.append((gravel*gain,(verge-basalt)*gain,basalt*gain,1))
            i = len(verts)
            verts.append((x,y,z))
            if x!=xs[0] and y!=ys[0]:
                j = i-len(xs)
                faces.extend([(j-1,j,i),(j-1,i,i-1)])
    if not sample_only:
        emit('SM_Watershed',verts,faces,colors)


def water():
    verts,faces,colors,uv = [],[],[],[]
    def point(i,j,stride,p,u,w,foam,speed,spray=0):
        k = len(verts)
        verts.append(p)
        uv.append((u/8,w/8))
        colors.append((foam,speed,spray,1))
        if i and j:
            faces.append((k-stride-1,k-1,k,k-stride))
    for i in range(813):
        x = 30+i*.25
        y,z,width = stream(x)
        z -= .8*sat((4-min(x-30,233-x))/4)
        nearby = [(a,b,r) for a,b,r in wakes if abs(a-x)<3.5]
        for j in range(29):
            w = (j-14)*.225
            foam = sat((abs(w)-width+.81)*1.15)
            riffle = sat(.3+.38*sin(x*.62+sin(w*4))+.48*rough(x,y+w))
            spray=0.
            for a,b,r in nearby:
                t=(x-a)*(1 if a<130 else -1)
                if -.5*r<t<1.12+2*r:
                    crest=abs(w-b)-(.74*r+.27*t)
                    spray=max(spray,sat(1-abs(crest)/(.28+.18*r))*sat(1-t/(1.12+r*2)))
            # Bury the skirt beyond the channel so wave crests cannot pierce low spots in the path.
            skirt = 1.75*sat((abs(w)-width+.055)/.56)**1.6
            point(i,j,29,(x,y+w,z-skirt+.012*sin(w*7+x*3)),x-130,w,
                  sat(.52*foam+.47*riffle),sat((130-x)/12+.5),spray)
    for i in range(441):
        for j in range(39):
            point(i,j,39,(334-j,i-272,-4.15),i,j,sat((4-abs(i-231))*.32),1)
    if not falls:
        legacy_curtains(point)
    emit('SM_Runs',verts,faces,colors,uv)


def legacy_curtains(point):
    # Only used when reproducing the pre-Phase 9 creek.
    for x in (303,309,315,321,327):
        for i in range(65):
            t=i/64
            for j in range(21):
                u=j/20
                h = 8.12-12.53*max(0,(t-.11)/.89)**1.55
                y = -53.1+11*sat(t/.11)+.94*t*t+.085*sin(30*u+2*x)*t
                point(i,j,21,(x+(u-.5)*4.35,y,h),t*9,u*4,.27+.16*sin(31*u+x)+.34*t+.08*sin(72*u),1)


def crag(seed):
    # Fracture several icospheres into slabs, then weather the cleavage planes.
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm,subdivisions=3 if seed<10 else 2,radius=1)
    bm.verts.index_update()
    faces = [tuple(p.index for p in f.verts) for f in bm.faces]
    verts = []
    planes = [(Vector((rand(-1,1),rand(-1,1),rand(-1,1))).normalized(),rand(.68,.93)) for _ in range(9)]
    for p in bm.verts:
        q = p.co.copy()
        for axis,limit in planes:
            q -= axis*max(0,q.dot(axis)-limit)
        q *= 1+.18*noise.fractal(q*2.4+Vector((12,seed,.8)),.86,2.1,4)
        q.z *= .78
        q.x += .16*q.z
        verts.append(q)
    bm.free()
    return verts,faces


shapes = [crag(i) for i in range(16)]
def geology():
    verts,faces,colors = [],[],[]
    def stone(x,y,z,r,flat=1,small=False):
        shape,tris = rng.choice(shapes[10:] if small else shapes[:10])
        base = len(verts)
        a = rand(0,6.283)
        sx,sy = rand(.84,1.21)*r,rand(.81,1.16)*r
        k = rand(.51,.96)
        # Draw the same random stream as the rendered mesh, but omit gravel from collision.
        keep = not collision or not small and r >= .42
        for u,w,h in shape:
            verts.append((x+u*sx*cos(a)-w*sy*sin(a),y+u*sx*sin(a)+w*sy*cos(a),z+h*r*flat))
            colors.append((k,sat(h+.03)*rand(.4,.86),sat(.55+h),1))
        if not keep:
            del verts[base:]
            del colors[base:]
            return
        faces.extend(tuple(i+base for i in f) for f in tris)
    for x,y,z,r in rocks:
        if 30<x<234 and abs(y-stream(x)[0])<2.2:
            r *= .64
        z = min(z,seat(x,y)+.09*r)
        wake(x,y,z,r)
        stone(x,y,z,r)
    # Group embedded spurs and scree along the four playable routes.
    for path in (v.ridge,v.creek,v.ascent,v.descent):
        for a,b in zip(path,path[1:]):
            dx,dy=b[0]-a[0],b[1]-a[1]
            length=math.hypot(dx,dy)
            for _ in range(int(length*1.1)):
                t=rand(0,1)
                side=rng.choice([-1,1])
                d=side*rand(7.5,16)
                x,y=a[0]+dx*t-d*dy/length,a[1]+dy*t+d*dx/length
                offset=v.field(x,y)[0]
                if offset>1.2:
                    r=min(rand(1.3,5.3),offset+1.3)
                    z=seat(x,y)-r*.16
                    stone(x,y,z,r,rand(.85,1.9))
                    if rng.random()<.35:
                        placements.append([x,y,z,r*.82,rand(0,360)])
            for _ in range(int(length*2.8)):
                t=rand(0,1)
                d=rng.choice([-1,1])*rand(2.4,6.8)
                x,y=a[0]+dx*t-d*dy/length,a[1]+dy*t+d*dx/length
                if v.field(x,y)[0]<-3.7:
                    continue
                for j in range(rng.randrange(1,5)):
                    u,w=x+rand(-.38,.38),y+rand(-.38,.38)
                    r=rand(.04,.22)
                    stone(u,w,seat(u,w)-r*.13,r,.76,True)
    for _ in range(750):
        x=rand(35,230)
        y,z,width=stream(x)
        d=rng.choice([-1,1])*(width+rand(-.87,.81))
        r=rand(.065,.39)
        h=seat(x,y+d)-r*.13
        wake(x,y+d,h,r)
        if rng.random()<.14:
            placements.append([x,y+d,h,r*1.6,rand(0,360)])
        else:
            stone(x,y+d,h,r,rand(.6,1.1),True)
    emit('SM_TalusCollider' if collision else 'SM_Talus',verts,faces,colors)
    print('Original boulders',len(rocks),'Starter rocks',len(placements))


if __name__ == '__main__':
    terrain()
    geology()
    if collision:
        print('TALUS_COLLIDER_OK')
        sys.exit(0)
    print("Stone wakes",len(wakes))
    water()
    (out/'wilds.json').write_text(json.dumps(dict(names=['SM_Watershed','SM_Runs','SM_Talus'],rocks=placements,wakes=len(wakes))))
