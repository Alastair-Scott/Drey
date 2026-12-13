"""Keep folded mutation surfaces hidden without coincident triangle clusters."""
import bpy
from mathutils import Vector as V


def spread_folded_detail(mesh,base_rig,mutant_rig):
    keys=mesh.data.shape_keys.key_blocks;basis=keys['Basis'];target=keys['Mutation'];convulsion=keys['Convulsion']
    anchors=[(bone.name,bone.head_local.copy(),mutant_rig.data.bones[bone.name].head_local.copy()) for bone in base_rig.data.bones if bone.name!='root']
    count=0
    for i,p in enumerate(basis.data):
        name,head,destination=min(anchors,key=lambda item:(p.co-item[1]).length_squared)
        if (p.co-head).length>.0045 or (target.data[i].co-p.co).length<.05:continue
        # Spreading the hidden rest geometry prevents quadratic tangent welding
        # when many emerging fibres occupy precisely the same root position.
        delta=head+(target.data[i].co-destination)*.035-p.co
        p.co+=delta;convulsion.data[i].co+=delta;mesh.data.vertices[i].co=p.co
        count+=1
    print('FOLDED_DETAIL_SPREAD',count,flush=True)

if __name__=='__main__':
    from pathlib import Path
    path=Path(__file__).resolve().parents[3]/'Assets/Creatures/NibblerV2/NibblerV2.blend'
    bpy.ops.wm.open_mainfile(filepath=str(path))
    spread_folded_detail(bpy.data.objects['SK_Nibbler_Transform'],bpy.data.objects['RIG_Nibbler_Base'],bpy.data.objects['RIG_Nibbler_Mutant'])
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
