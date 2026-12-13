import bpy,sys
from pathlib import Path
p=Path(r'C:/Projects/Random/xy-game');bpy.ops.wm.open_mainfile(filepath=str(p/'Assets/Creatures/NibblerV2/NibblerV2.blend'))
for rig in [o for o in bpy.data.objects if o.type=='ARMATURE']:
 if rig.animation_data:rig.animation_data.action=None
 for bone in rig.pose.bones:bone.matrix_basis.identity()
bpy.context.scene.frame_set(1)
bpy.ops.object.select_all(action='DESELECT')
obj=bpy.data.objects['GROOM_Base_Tail'];obj.hide_set(False);obj.select_set(True);bpy.context.view_layer.objects.active=obj
bpy.ops.wm.alembic_export(filepath=str(p/'Assets/Creatures/NibblerV2/GroomProbe.abc'),start=1,end=1,selected=True,flatten=True,curves_as_mesh=False,export_custom_properties=True,as_background_job=False)
