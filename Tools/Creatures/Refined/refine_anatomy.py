"""Anatomical silhouette refinements on the existing rig and morph correspondence."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy,numpy as np
from mathutils import Vector as V
import geometry as geo


def refine_anatomy():
    base_rig=bpy.data.objects['RIG_Nibbler_Base'];mutant_rig=bpy.data.objects['RIG_Nibbler_Mutant']
    mutant_mesh=bpy.data.objects['SK_Nibbler_Mutant'].data
    eye_ids={v for p in mutant_mesh.polygons if p.material_index==8 for v in p.vertices}
    eye_centers={}
    for sign,side in [(1,'L'),(-1,'R')]:
        points=[mutant_mesh.vertices[i].co.copy() for i in eye_ids if mutant_mesh.vertices[i].co.x*sign>0]
        eye_centers[side]=sum(points,V((0,0,0)))/len(points)
    for state in ['Base','Mutant','Transform']:
        obj=bpy.data.objects['SK_Nibbler_'+state];mesh=obj.data
        materials={i:set() for i in [6,7,8,9]}
        for polygon in mesh.polygons:
            if polygon.material_index in materials:materials[polygon.material_index].update(polygon.vertices)
        if state=='Transform':
            keys=mesh.shape_keys.key_blocks
            surfaces=[('Base',keys['Basis'].data),('Mutant',keys['Mutation'].data)]
        else:surfaces=[(state,mesh.vertices)]
        for form,vertices in surfaces:
            rig=base_rig if form=='Base' else mutant_rig
            for side in ['L','R']:
                center=rig.data.bones['ear.'+side].head_local
                for i in materials[6]:
                    p=vertices[i].co
                    if p.x*center.x>0 and abs(p.x-center.x)<(.05 if form=='Base' else .12) and abs(p.y-center.y)<(.04 if form=='Base' else .10) and p.z>center.z-.005:
                        old=p.copy();p.x=center.x+(p.x-center.x)*1.40
                        if state=='Transform' and form=='Base':keys['Convulsion'].data[i].co+=p-old
            if form=='Mutant':
                for i in materials[7]|materials[8]|materials[9]:
                    p=vertices[i].co;center=min(eye_centers.values(),key=lambda c:(p-c).length_squared)
                    if (p-center).length<.030:p.z=center.z+(p.z-center.z)*.63+(p.y-center.y)*.16
        if state=='Transform':
            for i,v in enumerate(mesh.vertices):v.co=keys['Basis'].data[i].co
    for obj in bpy.data.objects:
        if obj.type!='CURVES' or '_Ear_' not in obj.name:continue
        form='Mutant' if obj.name.startswith('GROOM_Mutant') else 'Base';rig=mutant_rig if form=='Mutant' else base_rig;side=obj.name[-1]
        for name,target_form in [('position',form),('mutation_position','Mutant')]:
            if name not in obj.data.attributes:continue
            r=mutant_rig if target_form=='Mutant' else base_rig;center=r.data.bones['ear.'+side].head_local
            values=np.empty(len(obj.data.points)*3,dtype=np.float32);obj.data.attributes[name].data.foreach_get('vector',values)
            values=values.reshape(-1,3);values[:,0]=center.x+(values[:,0]-center.x)*1.40
            obj.data.attributes[name].data.foreach_set('vector',values.ravel())
    print('ANATOMY_REFINED_WIDER_EARS_NARROWER_MUTANT_EYES',flush=True)

if __name__=='__main__':
    import sys
    here=Path(__file__).resolve().parent;sys.path.insert(0,str(here))
    import build_nibbler as build
    bpy.ops.wm.open_mainfile(filepath=str(build.SOURCE));refine_anatomy();bpy.ops.wm.save_as_mainfile(filepath=str(build.SOURCE))
