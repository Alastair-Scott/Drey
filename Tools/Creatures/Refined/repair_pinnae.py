"""Reconstruct pinna grids/rims on existing topology; confine mutation tears to the outer edge."""
from pathlib import Path
import sys,math,bpy,numpy as np
from mathutils import Vector as V
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import build_nibbler as build,geometry as geo
# Read the pre-taper heights used by the versioned head pass, then reopen the working source.
bpy.ops.wm.open_mainfile(filepath=str(build.DEST/'Checkpoints/OrganicPass1.blend'))
heights={}
for form in ['Base','Mutant']:
    obj=bpy.data.objects['SK_Nibbler_'+form];rig=bpy.data.objects['RIG_Nibbler_'+form]
    for side in ['L','R']:
        group=obj.vertex_groups['ear.'+side].index;c=rig.data.bones['ear.'+side].head_local
        heights[(form,side)]=max(v.co.z-c.z for v in obj.data.vertices if any(g.group==group and g.weight>.5 for g in v.groups))
bpy.ops.wm.open_mainfile(filepath=str(build.SOURCE))
if bpy.context.scene.get('pinna_repair_revision')==1:raise RuntimeError('Pinna repair already applied')
base_rig=bpy.data.objects['RIG_Nibbler_Base'];mutant_rig=bpy.data.objects['RIG_Nibbler_Mutant']
temp=geo.make_rig('PinnaConstructionRig',geo.skeleton_definition('base'))
transforms=geo.mutation_matrices(temp,mutant_rig)
def converted(p,form,side,tear=0):
    if form=='Base':p=p*1.3;center=base_rig.data.bones['ear.'+side].head_local
    else:p=transforms['ear.'+side]@p;center=mutant_rig.data.bones['ear.'+side].head_local;p.z-=tear
    p.x=center.x+(p.x-center.x)*1.40
    t=max(0,min(1,(p.z-center.z)/heights[(form,side)]))
    p.x=center.x+(p.x-center.x)*(.77-.22*t*t);p.z=center.z+(p.z-center.z)*1.30
    return p

def components(mesh,allowed):
    neighbors={i:set() for i in allowed}
    for edge in mesh.edges:
        a,b=edge.vertices
        if a in allowed and b in allowed:neighbors[a].add(b);neighbors[b].add(a)
    remaining=set(allowed);result=[]
    while remaining:
        stack=[remaining.pop()];found=[]
        while stack:
            a=stack.pop();found.append(a)
            for b in neighbors[a]:
                if b in remaining:remaining.remove(b);stack.append(b)
        result.append(sorted(found))
    return result

for form in ['Base','Mutant']:
    obj=bpy.data.objects['SK_Nibbler_'+form];mesh=obj.data;names={g.index:g.name for g in obj.vertex_groups}
    for sign,side in [(1,'L'),(-1,'R')]:
        allowed={v.index for v in mesh.vertices if any(names[g.group]=='ear.'+side and g.weight>.5 for g in v.groups)}
        pieces=components(mesh,allowed);origin=V(geo.skeleton_definition('base')['ear.'+side][0]);replacements={}
        for ids in pieces:
            if len(ids)==624:
                for local,index in enumerate(ids):
                    ring,k=divmod(local,48);r=ring/12;a=math.tau*k/48
                    p=origin+V((.015*math.cos(a)*r+sign*.003*r,.008*r*r-.0035+.0008*math.sin(a*5+.4)*math.sin(math.pi*r)**2,(math.sin(a)+1)*.021*r))
                    edge=max(0,(ring-10)/2);tear=.0035*math.sin(a*5+.4)**8*edge*edge
                    replacements[index]=converted(p,form,side,tear)
            elif len(ids)==294:
                centers=[origin+V((.015*math.cos(math.tau*(j%48)/48)+sign*.003,.0045,(math.sin(math.tau*(j%48)/48)+1)*.021)) for j in range(49)]
                for local,index in enumerate(ids):
                    j,k=divmod(local,6);direction=(centers[min(j+1,48)]-centers[max(0,j-1)]).normalized();u=direction.cross(V((1,0,0)))
                    if u.length<.01:u=direction.cross(V((0,1,0)))
                    u.normalize();v=direction.cross(u).normalized();a=math.tau*k/6;p=centers[j]+.0012*(math.cos(a)*u+math.sin(a)*v)
                    tear=.0035*math.sin(math.tau*(j%48)/48*5+.4)**8
                    replacements[index]=converted(p,form,side,tear)
        assert len(replacements)==918,(form,side,[len(c) for c in pieces])
        for index,p in replacements.items():mesh.vertices[index].co=p
        if form=='Mutant':
            keys=bpy.data.objects['SK_Nibbler_Transform'].data.shape_keys.key_blocks
            for index,p in replacements.items():keys['Mutation'].data[index].co=p
        else:
            # The transition retains all vertices; use UV + original ear coordinates to map the base subset.
            transition=bpy.data.objects['SK_Nibbler_Transform'];keys=transition.data.shape_keys.key_blocks
            # Shared topology keeps the base vertex order up to all ear geometry, before mutant-only additions.
            for index,p in replacements.items():
                previous=keys['Basis'].data[index].co.copy();delta=keys['Convulsion'].data[index].co-previous
                keys['Basis'].data[index].co=p;keys['Convulsion'].data[index].co=p+delta;transition.data.vertices[index].co=p
        mesh.update()
bpy.data.objects.remove(temp,do_unlink=True)
bpy.context.scene['pinna_repair_revision']=1;bpy.context.scene.cycles.device='CPU'
bpy.ops.wm.save_as_mainfile(filepath=str(build.SOURCE))
print('PINNA_SURFACES_RECONSTRUCTED',flush=True)
