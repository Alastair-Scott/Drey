from pathlib import Path
import bpy,sys,numpy as np
sys.path.insert(0,r'C:\Projects\Random\xy-game\Tools\Creatures\Refined')
bpy.ops.wm.open_mainfile(filepath=r'C:\Projects\Random\xy-game\Assets\Creatures\NibblerV2\NibblerV2.blend')
rig=bpy.data.objects['RIG_Nibbler_Base'];hair=bpy.data.objects['GROOM_Base_Tail'];surface=hair.data.surface
rest=surface.data.attributes.new('rest_position','FLOAT_VECTOR','POINT') if 'rest_position' not in surface.data.attributes else surface.data.attributes['rest_position']
rest.data.foreach_set('vector',np.asarray([v.co for v in surface.data.vertices],dtype=np.float32).ravel())
surface.data.update()
for hidden in [True,False]:
 surface.hide_set(hidden)
 rig.pose.bones['tail_04'].rotation_mode='XYZ';rig.pose.bones['tail_04'].rotation_euler.x=0
 bpy.context.view_layer.update();dep=bpy.context.evaluated_depsgraph_get()
 before=[hair.evaluated_get(dep).data.position_data[i].vector.copy() for i in [0,10,100,1000]]
 before_surface=[surface.evaluated_get(dep).data.vertices[i].co.copy() for i in [100,300,800]]
 rig.pose.bones['tail_04'].rotation_euler.x=.65;bpy.context.view_layer.update();dep=bpy.context.evaluated_depsgraph_get()
 after=[hair.evaluated_get(dep).data.position_data[i].vector.copy() for i in [0,10,100,1000]]
 after_surface=[surface.evaluated_get(dep).data.vertices[i].co.copy() for i in [100,300,800]]
 print('GROOM_DEFORM_CHECK',hidden,'hair',[round((a-b).length,5) for a,b in zip(before,after)],'surface',[round((a-b).length,5) for a,b in zip(before_surface,after_surface)],flush=True)
 rig.pose.bones['tail_04'].rotation_euler.x=0
