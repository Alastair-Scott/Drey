"""Bind exposed muscle fibres to the same skin field as the anatomical surface."""
import bpy
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree


def bind_fibres(core,mesh):
    target=[v.co.copy() for v in core.data.shape_keys.key_blocks['MutantAnatomy'].data]
    faces=[tuple(p.vertices) for p in core.data.polygons]
    bvh=BVHTree.FromPolygons(target,faces,all_triangles=False)
    names={g.index:g.name for g in core.vertex_groups}
    source=[{names[g.group]:g.weight for g in v.groups} for v in core.data.vertices]
    groups={g.name:g for g in mesh.vertex_groups}
    candidate=set()
    for p in mesh.data.polygons:
        if p.material_index in {3,4}:candidate.update(p.vertices)
    count=0
    for i in candidate:
        v=mesh.data.vertices[i]
        dominant=max(v.groups,key=lambda g:g.weight) if v.groups else None
        name=mesh.vertex_groups[dominant.group].name if dominant else ''
        if not name.startswith(('front_','hind_')) and name!='spine':continue
        p,normal,index,distance=bvh.find_nearest(v.co)
        if index is None or distance>.012:continue
        weights={}
        fractions=[1/max(.0001,(target[j]-p).length)**2 for j in faces[index]]
        total=sum(fractions)
        for j,f in zip(faces[index],fractions):
            for bone,w in source[j].items():weights[bone]=weights.get(bone,0)+w*f/total
        weights={n:w for n,w in weights.items() if w>.005};total=sum(weights.values())
        for g in list(v.groups):mesh.vertex_groups[g.group].remove([i])
        for n,w in weights.items():
            if n not in groups:groups[n]=mesh.vertex_groups.new(name=n)
            groups[n].add([i],w/total,'REPLACE')
        count+=1
    print('MUSCLE_FIBRES_SURFACE_BOUND',count,flush=True)

if __name__=='__main__':
    from pathlib import Path
    path=Path(__file__).resolve().parents[3]/'Assets/Creatures/NibblerV2/NibblerV2.blend'
    bpy.ops.wm.open_mainfile(filepath=str(path))
    bind_fibres(bpy.data.objects['SOURCE_ContinuousAnatomy'],bpy.data.objects['SK_Nibbler_Mutant'])
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
