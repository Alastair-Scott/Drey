"""Original fence kit, centimetres. Actual woven strands share one opaque material with the posts."""
from math import cos,sin,tau,pi
from mathutils import Vector as V
from pathlib import Path
import bpy,json,random

stage=Path(__file__).resolve().parents[3]/'Saved/PackImport/Remnants'
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
mat=bpy.data.materials.new('Oxidised')
if not mat.node_tree:
    mat.use_nodes=True
nodes=mat.node_tree.nodes
tex=nodes.new('ShaderNodeTexImage')
tex.image=bpy.data.images.load(str(stage/'Color.jpg'))
mat.node_tree.links.new(tex.outputs[0],nodes['Principled BSDF'].inputs['Base Color'])
objects=[]
stats={}


def face(points,uv,smooth=False):
    faces.append(tuple(points))
    uvs.extend(uv)
    shading.append(smooth)


def tube(points,r,n=8,closed=True):
    points=list(map(V,points))
    ref=V((0,1,0))
    first=len(verts)
    start=rng.random()
    end=0
    for i,p in enumerate(points):
        axis=(points[min(i+1,len(points)-1)]-points[max(i-1,0)]).normalized()
        if abs(ref.dot(axis))>.98:
            ref=V((1,0,0))
        side=axis.cross(ref).normalized()
        ref=side.cross(axis)
        base=len(verts)
        for k in range(n):
            a=k*tau/n
            verts.append(p+r*(cos(a)*ref+sin(a)*side))
        if i:
            v=end
            end+= (p-points[i-1]).length/74
            for k in range(n):
                a=base+k
                b=base+(k+1)%n
                u=start+k*tau*r/(74*n)
                w=u+tau*r/(74*n)
                face([a-n,b-n,b,a],[(u,v),(w,v),(w,end),(u,end)],True)
    if closed:
        for idx,order in [(first,reversed(range(n))),(base,range(n))]:
            keys=list(order)
            face([idx+k for k in keys],[(.5+r*cos(k*tau/n)/74,.5+r*sin(k*tau/n)/74) for k in keys])


def plate():
    # Backplate, bands and fasteners. The front face lies exactly 7 cm out from the pole axis.
    rim=[(-9,-17),(9,-17),(11,-15),(11,15),(9,17),(-9,17),(-11,15),(-11,-15)]
    j=len(verts)
    for y in (4,7):
        verts.extend(V((x,y,z+175)) for x,z in rim)
    for layer,keys in [(0,range(8)),(8,reversed(range(8)))]:
        keys=list(keys)
        face([j+layer+k for k in keys],[(rim[k][0]/74+.4,rim[k][1]/74+.4) for k in keys])
    for k in range(8):
        a,b=j+k,j+(k+1)%8
        face([a,a+8,b+8,b],[(0,0),(.04,0),(.04,.15),(0,.15)])
    for x in [-8.6,8.6]:
        for z in [161.5,188.5]:
            tube([(x,6.9,z),(x,7.85,z)],.78,6)
    for z in [163,187]:
        tube([(0,0,z-1.5),(0,0,z+1.5)],5.55,12)
    tube([(0,5,158),(0,5,153)],1.7)
    tube([(0,5,153),(0,5.7,144),(1,5.4,115),(.2,5.4,78),(.5,5.3,20),(0,6,-9)],.72,6)


def build(kind):
    global verts,faces,uvs,shading,rng
    verts,faces,uvs,shading=[],[],[],[]
    rng=random.Random(kind)
    torn=kind=='Torn'
    single=kind=='Post'
    def post(x,z):
        f=max(z,0)/210
        if x==0:
            return V((0,0,z))
        return V((300+(26 if torn else 9)*f*f,(56 if torn else -18)*f*f,z*(.89 if torn else 1)))
    for x in ([0] if single else [0,300]):
        def bar(a,b,r):
            tube([post(x,a),post(x,b)],r,12)
        tube([post(x,z) for z in [-22,0,45,100,160,207]],5,14)
        bar(206,209,5.65)
        bar(209,210,4.7)
        bar(4,12,5.65)
        for z in [19,100,193]:
            bar(z-1.6,z+1.6,5.48)
            if not single:
                p=post(x,z)
                tube([p+V((0,-6.2,0)),p+V((0,6.2,0))],1.1,6)
    if single:
        plate()
    else:
        def wire(u,h):
            z=12+181*h
            p=post(0,z).lerp(post(300,z),u)
            sag=sin(pi*u)
            p.y+=sag*(8+10*sin(u*7+h*4)+4*sin(h*11-u*3))
            p.z-=sag*(4+15*h+4*sin(u*6+h))
            if torn:
                fold=max(0,1-abs(u-.62)*2.35)**1.5
                p.z-=fold*(4+106*h)
                p.y+=fold*(18+22*h)
                p.x+=fold*12*h
            return p
        # Twisted opposing strands. Loose tails turn outward on the broken edge.
        for direction in [-1,1]:
            for k in range(-16,68):
                run=[]
                for j in range(33):
                    x=2*k+direction*j
                    u=x/50
                    h=j/32
                    if 0<=x<=50 and not (torn and .47+.035*sin(j*1.6)<u<.72+.03*cos(j*1.3) and j>2):
                        p=wire(u,h)
                        p.y+=direction*.31*(-1)**j
                        if torn and .41<u<.78 and j>3:
                            p+=V((rng.uniform(-1,1),rng.uniform(-2,2),rng.uniform(-1,1)))
                        run.append(p)
                    elif run:
                        if len(run)>1:
                            tube(run,.345,4,False)
                        run=[]
                if len(run)>1:
                    tube(run,.345,4,False)
        for start,stop in ([(0,22),(35,50)] if torn else [(0,50)]):
            for h in [0,1]:
                tube([wire(i/50,h) for i in range(start,stop+1)],.65 if h else .45,5)
        for start,stop in ([(0,21),(36,50)] if torn else [(0,50)]):
            points=[]
            for i in range(start,stop+1,2):
                u=i/50
                p=post(0,193).lerp(post(300,193),u)
                p.z-=4*sin(pi*u)
                if torn:
                    p.z-=(u*2)**3*72 if u<.5 else ((1-u)*3)**2*47
                    p.y+=sin(pi*u)*22
                points.append(p)
            tube(points,2.35,10)
        for i in ([6,12,18,38,44] if torn else [6,14,22,30,38,44]):
            p=wire(i/50,1)
            q=post(0,193).lerp(post(300,193),i/50)
            q.z-=4*sin(pi*i/50)
            if torn:
                q.z-=(i/25)**3*72 if i<25 else ((50-i)*.06)**2*47
                q.y+=sin(pi*i/50)*22
            tube([p,q+V((0,2.45,0)),q+V((0,0,2.6)),q+V((0,-2.45,0)),p+V((1,0,-1))],.32,4,False)
    name='SM_Fence_'+kind
    geo=bpy.data.meshes.new(name)
    # The UE FBX reader reflects Blender Y. Preserve the +Y lamp mount and outward winding.
    geo.from_pydata([(v.x*.01,-v.y*.01,v.z*.01) for v in verts],[],faces)
    geo.uv_layers.new().data.foreach_set('uv',[value for uv in uvs for value in uv])
    geo.polygons.foreach_set('use_smooth',shading)
    for polygon in geo.polygons:
        polygon.flip()
    geo.materials.append(mat)
    geo.update()
    obj=bpy.data.objects.new(name,geo)
    scene.collection.objects.link(obj)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj
    bpy.ops.export_scene.fbx(filepath=str(stage/(name+'.fbx')),use_selection=True,object_types={'MESH'},
        bake_anim=False,mesh_smooth_type='FACE',use_mesh_modifiers=False,axis_forward='-Y',axis_up='Z',apply_unit_scale=True)
    objects.append(obj)
    stats[name]=dict(min=[round(min(a),3) for a in zip(*verts)],max=[round(max(a),3) for a in zip(*verts)],
                     triangles=sum(len(f)-2 for f in faces))
    print(name,stats[name],flush=True)


for kind in ['Sag','Torn','Post']:
    build(kind)
(stage/'source.json').write_text(json.dumps(stats,indent=2))
objects[1].location.x=3.75
objects[2].location.x=7.6
scene.render.engine='CYCLES'
scene.cycles.samples=6
scene.render.resolution_x=1500
scene.render.resolution_y=535
scene.world=bpy.data.worlds.new('Studio')
scene.world.color=(.19,.215,.235)
bpy.ops.object.camera_add(location=(5,-12,3))
cam=scene.camera=bpy.context.object
cam.data.type='ORTHO'
cam.data.ortho_scale=8.55
cam.rotation_euler=(cam.location-V((3.85,0,.98))).to_track_quat('Z','Y').to_euler()
for pos,power in [((1,4,6),1300),((7,-2,4),950)]:
    bpy.ops.object.light_add(type='AREA',location=pos)
    lamp=bpy.context.object
    lamp.rotation_euler=(lamp.location-V((3.8,0,1))).to_track_quat('Z','Y').to_euler()
    lamp.data.energy=power
    lamp.data.size=4
scene.render.filepath=str(stage/'review.png')
bpy.ops.render.render(write_still=True)
