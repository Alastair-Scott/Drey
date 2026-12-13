from pathlib import Path
import bpy,sys
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import build_nibbler as build,geometry as geo,details
from surface_pass import shape
bpy.ops.wm.open_mainfile(filepath=str(build.SOURCE))
mesh=bpy.data.objects['SK_Nibbler_Mutant'];head=mesh.vertex_groups['head'].index
allowed={v.index for v in mesh.data.vertices if any(g.group==head and g.weight>.99 for g in v.groups)}
chitin={i for p in mesh.data.polygons if p.material_index==2 for i in p.vertices};allowed&=chitin
neighbors={i:set() for i in allowed}
for e in mesh.data.edges:
    a,b=e.vertices
    if a in allowed and b in allowed:neighbors[a].add(b);neighbors[b].add(a)
remaining=set(allowed);pieces=[]
while remaining:
    stack=[remaining.pop()];piece=[]
    while stack:
        a=stack.pop();piece.append(a)
        for b in neighbors[a]:
            if b in remaining:remaining.remove(b);stack.append(b)
    if len(piece)==2146:pieces.append(sorted(piece))
pieces.sort(key=lambda p:p[0]);assert len(pieces)==6,len(pieces)
core=bpy.data.objects['SOURCE_ContinuousAnatomy'];target=[p.co for p in core.data.shape_keys.key_blocks['MutantAnatomy'].data]
surface=BVHTree.FromPolygons(target,[tuple(p.vertices) for p in core.data.polygons])
mutation=bpy.data.objects['SK_Nibbler_Transform'].data.shape_keys.key_blocks['Mutation'].data
for ordinal,indices in enumerate(pieces):
    sign=-1 if ordinal<3 else 1;k=ordinal%3;center=(sign*(.018+k*.019),-.65+k*.032,.64-k*.005)
    pair=geo.MeshPair([bpy.data.materials['M_Nibbler_Keratin']]);details.plate(pair,center,.020,.14,.018,pair.materials[0],'head',(0,0,0),angle=sign*(.14+k*.10))
    for index,p in zip(indices,pair.mutant):
        p=shape(p,'Mutant');rel=p.z-center[2];hit=surface.ray_cast(V((p.x,p.y,1.5)),V((0,0,-1)),1.3)
        z=max(center[2]-.025,min(center[2]+.010,hit[0].z)) if hit[0] is not None else center[2]
        p.z=z+.0015+rel*.62;mesh.data.vertices[index].co=p;mutation[index].co=p
mesh.data.update();bpy.context.scene.cycles.device='CPU';bpy.ops.wm.save_as_mainfile(filepath=str(build.SOURCE))
print('CRANIAL_SHIELD_PROJECTION_CLAMPED',flush=True)
