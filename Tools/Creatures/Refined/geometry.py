"""Continuous anatomy, matched mutation geometry and fur cards for Nibbler V2."""
from pathlib import Path
from bisect import bisect_left
import math
import random
import bpy
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

V = Vector


def skeleton_definition(state):
    mutant = state == 'mutant'
    body = {
        'root': ((0, 0, 0), (0, 0, .04), None),
        'pelvis': ((0, .11, .13), (0, .04, .14), 'root'),
        'spine': ((0, .04, .14), (0, -.045, .16), 'pelvis'),
        'chest': ((0, -.045, .16), (0, -.115, .17), 'spine'),
        'neck': ((0, -.115, .17), (0, -.165, .195), 'chest'),
        'head': ((0, -.165, .195), (0, -.26, .18), 'neck'),
        'jaw': ((0, -.215, .17), (0, -.264, .16), 'head'),
    }
    if mutant:
        body.update({
            'pelvis': ((0, .35, .46), (0, .12, .5), 'root'),
            'spine': ((0, .12, .5), (0, -.16, .52), 'pelvis'),
            'chest': ((0, -.16, .52), (0, -.40, .55), 'spine'),
            'neck': ((0, -.40, .55), (0, -.55, .56), 'chest'),
            'head': ((0, -.55, .56), (0, -.84, .50), 'neck'),
            'jaw': ((0, -.66, .45), (0, -.86, .39), 'head'),
        })
    tail_base = [(0, .12, .14), (0, .18, .14), (0, .23, .18), (0, .25, .24), (0, .25, .30), (0, .22, .35), (0, .18, .37), (0, .14, .36), (0, .12, .33)]
    tail_mutant = [(0, .40, .38), (0, .60, .41), (0, .79, .55), (0, .92, .75), (0, .96, .97), (0, .90, 1.15), (0, .75, 1.27), (0, .59, 1.25), (0, .51, 1.12)]
    tail = tail_mutant if mutant else tail_base
    for i in range(8):
        body[f'tail_{i+1:02d}'] = (tail[i], tail[i+1], 'pelvis' if i == 0 else f'tail_{i:02d}')
    for sign, side in [(1, 'L'), (-1, 'R')]:
        chains = {
            'front': [(sign*.044, -.125, .17), (sign*.05, -.135, .09), (sign*.055, -.15, .028), (sign*.057, -.181, .015)],
            'hind': [(sign*.052, .07, .145), (sign*.072, .025, .075), (sign*.064, .13, .027), (sign*.060, .08, .014)],
            'aux': [(sign*.038, -.075, .18), (sign*.043, -.06, .16), (sign*.041, -.09, .15), (sign*.039, -.11, .14)],
        }
        if mutant:
            chains = {
                'front': [(sign*.13, -.29, .50), (sign*.20, -.28, .28), (sign*.19, -.35, .055), (sign*.18, -.46, .035)],
                'hind': [(sign*.16, .30, .46), (sign*.23, .18, .25), (sign*.21, .46, .065), (sign*.20, .28, .035)],
                'aux': [(sign*.13, -.26, .63), (sign*.35, -.26, .70), (sign*.43, -.55, .55), (sign*.33, -.92, .03)],
            }
        for chain, points in chains.items():
            names = ['upper', 'lower', 'blade' if chain == 'aux' else 'paw']
            for i, part in enumerate(names):
                parent = ('pelvis' if chain == 'hind' else 'chest') if i == 0 else f'{chain}_{names[i-1]}.{side}'
                body[f'{chain}_{part}.{side}'] = (points[i], points[i+1], parent)
        head = V(body['head'][0]); ear = (sign*(.065 if mutant else .027), -.53 if mutant else -.16, .60 if mutant else .214)
        tip = (ear[0] + sign*(.022 if mutant else .007), ear[1]+.008, ear[2]+(.16 if mutant else .060))
        body['ear.'+side] = (ear, tip, 'head')
    return body


def make_rig(name, definition):
    data = bpy.data.armatures.new(name + '_Skeleton')
    rig = bpy.data.objects.new('RIG_' + name, data); bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig; rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for name, (head, tail, parent) in definition.items():
        bone = data.edit_bones.new(name); bone.head = head; bone.tail = tail
        if parent: bone.parent = data.edit_bones[parent]
        bone.use_deform = name != 'root'
    bpy.ops.object.mode_set(mode='OBJECT')
    for bone in rig.pose.bones: bone.rotation_mode = 'QUATERNION'
    rig.show_in_front = True
    return rig


def ellipsoid(center, radii):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, location=center)
    obj = bpy.context.object
    obj.scale = radii
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return obj


def capsule(p0, p1, r0, r1):
    p0, p1 = V(p0), V(p1)
    length = (p1-p0).length
    obj = ellipsoid((p0+p1)*.5, (max(r0,r1), max(r0,r1), length*.5+min(r0,r1)*.65))
    obj.rotation_euler = (p1-p0).to_track_quat('Z','Y').to_euler()
    return obj


def continuous_body(rig, material):
    parts = [
        ellipsoid((0, .015, .143), (.053, .135, .058)),
        ellipsoid((0, .085, .122), (.058, .072, .065)),
        ellipsoid((0, -.085, .164), (.055, .068, .059)),
        ellipsoid((0, -.14, .185), (.036, .053, .043)),
        ellipsoid((0, -.19, .197), (.039, .056, .040)),
        ellipsoid((0, -.242, .177), (.023, .034, .018)),
    ]
    for side in ['L', 'R']:
        for chain in ['front', 'hind']:
            upper = rig.data.bones[f'{chain}_upper.{side}']
            lower = rig.data.bones[f'{chain}_lower.{side}']
            paw = rig.data.bones[f'{chain}_paw.{side}']
            radii = (.020,.014,.009) if chain == 'front' else (.031,.019,.009)
            parts.extend([capsule(upper.head_local,upper.tail_local,radii[0],radii[1]), capsule(lower.head_local,lower.tail_local,radii[1],radii[2]), capsule(paw.head_local,paw.tail_local,.010,.012), ellipsoid(paw.tail_local,(.014,.022,.008))])
    bpy.ops.object.select_all(action='DESELECT')
    for obj in parts: obj.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join()
    obj = bpy.context.object; obj.name = 'Nibbler_ContinuousAnatomy'
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    remesh = obj.modifiers.new('Unified anatomical surface','REMESH'); remesh.mode = 'VOXEL'; remesh.voxel_size = .0022
    bpy.ops.object.modifier_apply(modifier=remesh.name)
    for vertex in obj.data.vertices:
        if vertex.co.y < -.215:
            t=min(1,max(0,(-vertex.co.y-.215)/.058));vertex.co.x*=1-.22*t*t
    bpy.context.view_layer.objects.active=obj
    for sign in [-1,1]:
        cutter=ellipsoid((sign*.034,-.211,.214),(.010,.011,.010))
        bpy.context.view_layer.objects.active=obj
        boolean=obj.modifiers.new('Recessed orbital anatomy','BOOLEAN');boolean.operation='DIFFERENCE';boolean.object=cutter
        bpy.ops.object.modifier_apply(modifier=boolean.name)
        bpy.data.objects.remove(cutter,do_unlink=True)
    seal=obj.modifiers.new('Seal orbital anatomy','REMESH');seal.mode='VOXEL';seal.voxel_size=.0022
    bpy.ops.object.modifier_apply(modifier=seal.name)
    smooth = obj.modifiers.new('Anatomical transitions','SMOOTH'); smooth.factor = .65; smooth.iterations = 7
    bpy.ops.object.modifier_apply(modifier=smooth.name)
    for polygon in obj.data.polygons: polygon.use_smooth = True
    obj.data.materials.append(material)
    bpy.context.view_layer.objects.active = obj; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=1.1, island_margin=.012)
    bpy.ops.object.mode_set(mode='OBJECT')
    enabled = {}
    for bone in rig.data.bones:
        enabled[bone.name] = bone.use_deform
        bone.use_deform = bone.name in {'pelvis','spine','chest','neck','head'} or bone.name.startswith(('front_', 'hind_'))
    bpy.ops.object.select_all(action='DESELECT'); obj.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    for bone in rig.data.bones: bone.use_deform = enabled[bone.name]
    for vertex in obj.data.vertices:
        total = sum(group.weight for group in vertex.groups)
        if total < .001: raise RuntimeError(f'Unweighted continuous-body vertex {vertex.index}')
        for assignment in vertex.groups:
            if abs(total-1) > .0001: obj.vertex_groups[assignment.group].add([vertex.index], assignment.weight/total, 'REPLACE')
    obj.data.calc_loop_triangles()
    print('CONTINUOUS_BODY', len(obj.data.vertices), len(obj.data.loop_triangles), flush=True)
    return obj


def mutation_matrices(base_rig, mutant_rig):
    transforms = {}
    for bone in base_rig.data.bones:
        target = mutant_rig.data.bones[bone.name]
        base_direction = bone.tail_local-bone.head_local; target_direction=target.tail_local-target.head_local
        quaternion = base_direction.rotation_difference(target_direction) @ bone.matrix_local.to_quaternion()
        width = 2.5
        if bone.name == 'head': width = 2.0
        elif bone.name == 'neck': width = 2.25
        elif bone.name == 'jaw': width = 2.7
        elif bone.name.startswith('tail_'): width = 3.5
        elif bone.name.startswith('ear'): width = 2.2
        elif bone.name.startswith('aux'): width = 3
        matrix = Matrix.Translation(target.head_local) @ quaternion.to_matrix().to_4x4() @ Matrix.Diagonal((width,target.length/bone.length,width,1))
        transforms[bone.name] = matrix @ bone.matrix_local.inverted()
    return transforms


class MeshPair:
    def __init__(self, materials):
        self.materials = materials; self.base=[]; self.mutant=[]; self.faces=[]; self.uv=[]; self.weights=[]; self.face_material=[]; self.face_kind=[]
        self.rng=random.Random(84177)
    def add(self, base, mutant, faces, weights, material, uv=None, kind='shared'):
        start=len(self.base); self.base.extend(map(V,base)); self.mutant.extend(map(V,mutant))
        self.weights.extend([dict(w) for w in weights]); self.faces.extend([tuple(start+i for i in face) for face in faces])
        self.face_material.extend([self.materials.index(material)]*len(faces)); self.face_kind.extend([kind]*len(faces))
        self.uv.extend(uv if uv is not None else [[(0,0),(1,0),(1,1),(0,1)][:len(f)] for f in faces])
    def mapped(self, points, bone, transforms): return [transforms[bone]@V(p) for p in points]
    def sphere(self,name,center,radii,mat,bone,transforms,mutant_center=None,mutant_radii=None,segments=24,rings=14,kind='shared'):
        vertices=[]; faces=[]; uvs=[]
        for j in range(rings+1):
            t=math.pi*j/rings
            for i in range(segments):
                a=math.tau*i/segments; vertices.append(V(center)+V((radii[0]*math.sin(t)*math.cos(a),radii[1]*math.sin(t)*math.sin(a),radii[2]*math.cos(t))))
        for j in range(rings):
            for i in range(segments):
                faces.append((j*segments+i,j*segments+(i+1)%segments,(j+1)*segments+(i+1)%segments,(j+1)*segments+i))
                uvs.append([(i/segments,j/rings),((i+1)/segments,j/rings),((i+1)/segments,(j+1)/rings),(i/segments,(j+1)/rings)])
        if mutant_center is None: target=self.mapped(vertices,bone,transforms)
        else: target=[V(mutant_center)+V(((p.x-center[0])*mutant_radii[0]/radii[0],(p.y-center[1])*mutant_radii[1]/radii[1],(p.z-center[2])*mutant_radii[2]/radii[2])) for p in vertices]
        self.add(vertices,target,faces,[{bone:1}]*len(vertices),mat,uvs,kind)
    def tube(self,base_points,base_radii,mat,bones,transforms,mutant_points=None,mutant_radii=None,sides=10,flatten=1,kind='shared'):
        points=list(map(V,base_points)); base=[]; target=[]; faces=[]; uvs=[]; weights=[]
        target_points=list(map(V,mutant_points)) if mutant_points is not None else None
        for j,(p,r) in enumerate(zip(points,base_radii)):
            direction=(points[min(j+1,len(points)-1)]-points[max(0,j-1)]).normalized()
            u=direction.cross(V((1,0,0)))
            if u.length<.01:u=direction.cross(V((0,1,0)))
            u.normalize();v=direction.cross(u).normalized()
            bone=bones if isinstance(bones,str) else bones[min(j,len(bones)-1)]
            if target_points is not None:
                d=(target_points[min(j+1,len(points)-1)]-target_points[max(0,j-1)]).normalized();tu=d.cross(V((1,0,0)))
                if tu.length<.01:tu=d.cross(V((0,1,0)))
                tu.normalize();tv=d.cross(tu).normalized()
            for k in range(sides):
                a=math.tau*k/sides; bp=p+r*(math.cos(a)*u+math.sin(a)*v*flatten)
                base.append(bp);weights.append(bone if isinstance(bone,dict) else {bone:1})
                target.append((sum(((transforms[n]@bp)*w for n,w in bone.items()),V((0,0,0))) if isinstance(bone,dict) else transforms[bone]@bp) if target_points is None else target_points[j]+mutant_radii[j]*(math.cos(a)*tu+math.sin(a)*tv*flatten))
        for j in range(len(points)-1):
            for k in range(sides):
                faces.append((j*sides+k,j*sides+(k+1)%sides,(j+1)*sides+(k+1)%sides,(j+1)*sides+k));uvs.append([(k/sides,j/(len(points)-1)),((k+1)/sides,j/(len(points)-1)),((k+1)/sides,(j+1)/(len(points)-1)),(k/sides,(j+1)/(len(points)-1))])
        # Small capped triangles avoid degenerate end polygons at pointed tips.
        for end in [0,len(points)-1]:
            offset=end*sides
            for k in range(1,sides-1):
                faces.append((offset,offset+k,offset+k+1));uvs.append([(0,0),(.5,1),(1,0)])
        self.add(base,target,faces,weights,mat,uvs,kind)
    def mutant_tube(self,points,radii,mat,bone,base_anchor,sides=12,flatten=1):
        points=list(map(V,points)); anchor=V(base_anchor)
        base_points=[anchor+V((0,0,.0002*j)) for j in range(len(points))]
        self.tube(base_points,[.0003]*len(points),mat,bone,{},points,radii,sides,flatten,'mutant')
    def mesh(self,name,state,rig=None):
        points=self.base if state in {'base','transition'} else self.mutant
        indices=[]
        for face_index,kind in enumerate(self.face_kind):
            if (state=='base' and kind=='mutant') or (state=='mutant' and kind=='base'):continue
            indices.append(face_index)
        faces=[self.faces[i] for i in indices]
        used=sorted({v for f in faces for v in f});remap={old:new for new,old in enumerate(used)}
        mesh=bpy.data.meshes.new(name);mesh.from_pydata([points[i] for i in used],[],[tuple(remap[v] for v in f) for f in faces]);mesh.update()
        obj=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(obj)
        for material in self.materials:mesh.materials.append(material)
        uvlayer=mesh.uv_layers.new(name='UVMap')
        for polygon,index in zip(mesh.polygons,indices):
            polygon.material_index=self.face_material[index];polygon.use_smooth=True
            for loop,uv in zip(polygon.loop_indices,self.uv[index]):uvlayer.data[loop].uv=uv
        groups={}
        for vertex_index,old in enumerate(used):
            for bone,weight in self.weights[old].items():
                if bone not in groups:groups[bone]=obj.vertex_groups.new(name=bone)
                groups[bone].add([vertex_index],weight,'REPLACE')
        if rig:
            modifier=obj.modifiers.new('Anatomical skin','ARMATURE');modifier.object=rig;obj.parent=rig
        return obj


def add_core(pair,core,transforms,material):
    group_names={g.index:g.name for g in core.vertex_groups}
    base=[v.co.copy() for v in core.data.vertices]; weights=[];target=[]
    for vertex in core.data.vertices:
        w={group_names[g.group]:g.weight for g in vertex.groups if g.weight>.00001}
        total=sum(w.values());w={name:value/total for name,value in w.items()};weights.append(w)
        p=sum(((transforms[name]@vertex.co)*weight for name,weight in w.items()),V((0,0,0)))
        torso=sum(value for name,value in w.items() if name in {'pelvis','spine','chest'})
        p.x*=1-.26*torso
        p.z+=max(0,.48-p.z)*.45*torso
        target.append(p)
    uv=core.data.uv_layers.active
    faces=[tuple(p.vertices) for p in core.data.polygons]
    face_uv=[[(uv.data[i].uv.x,uv.data[i].uv.y) for i in p.loop_indices] for p in core.data.polygons]
    pair.add(base,target,faces,weights,material,face_uv,'shared')
    return base,target,weights


def add_fur(pair,core,core_target,core_weights,material,count=4300):
    mesh=core.data; mesh.calc_loop_triangles(); cumulative=[];total=0
    for triangle in mesh.loop_triangles:total+=triangle.area;cumulative.append(total)
    for _ in range(count):
        tri=mesh.loop_triangles[min(bisect_left(cumulative,pair.rng.random()*total),len(cumulative)-1)]
        a,b,c=[mesh.vertices[i].co for i in tri.vertices]
        r1=math.sqrt(pair.rng.random());r2=pair.rng.random();bary=[1-r1,r1*(1-r2),r1*r2]
        p=a*bary[0]+b*bary[1]+c*bary[2];normal=tri.normal.normalized()
        if p.z<.025:continue
        # Preserve the muzzle, eyelids and paw pads instead of hiding them under fur.
        if p.y<-.23 or (abs(p.x)>.027 and -.238<p.y<-.185 and p.z>.20):continue
        weight={}
        for index,fraction in zip(tri.vertices,bary):
            for bone,value in core_weights[index].items():weight[bone]=weight.get(bone,0)+value*fraction
        flow=V((0,1,.10));flow=(flow-normal*normal.dot(flow)).normalized()
        if flow.length<.1:flow=V((1,0,0))
        side=flow.cross(normal).normalized()
        length=pair.rng.uniform(.005,.009) if p.y>-.13 else pair.rng.uniform(.002,.005)
        width=length*pair.rng.uniform(.13,.22)
        column=pair.rng.choice([1,4,6] if normal.z<-.25 else [0,2,3,5,7])
        vertices=[]
        for t,w in [(0,.38),(.4,.52),(.78,.36),(1,.06)]:
            center=p+normal*(.001+length*.24*t*t)+flow*length*t
            for sign in [-1,1]:vertices.append(center+side*width*w*sign)
        # Map the short coat through the same anatomical field as the body.
        mutation=[]
        exposed=(p.y>-.15 and normal.z<.6) or (p.z<.12 and p.y<.02)
        for vertex in vertices:
            if exposed:vertex=p+(vertex-p)*.015-normal*.003
            mutation.append(sum(((transforms_global[bone]@vertex)*value for bone,value in weight.items()),V((0,0,0))))
        u0=(column+.08)/8;u1=(column+.92)/8
        uv=[[(u0,0),(u1,0),(u1,.4),(u0,.4)],[(u0,.4),(u1,.4),(u1,.78),(u0,.78)],[(u0,.78),(u1,.78),(u1,1),(u0,1)]]
        pair.add(vertices,mutation,[(0,1,3,2),(2,3,5,4),(4,5,7,6)],[weight]*8,material,uv,'shared')


# Set by the builder for barycentric fur binding; no scene or filesystem mutation.
transforms_global={}
