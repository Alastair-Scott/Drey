import bpy,sys
from pathlib import Path
from mathutils import Vector
sys.dont_write_bytecode=True
sys.path.insert(0,r'C:\Projects\Random\xy-game\Tools\Creatures\Refined')
from animate import animate_rig
bpy.ops.wm.open_mainfile(filepath=r'C:\Projects\Random\xy-game\Assets\Creatures\NibblerV2\NibblerV2.blend')
OUT=Path(r'C:\Projects\Random\xy-game\Tools\Creatures\Refined\AnimationDiagnostics')
scene=bpy.context.scene;scene.render.resolution_x=768;scene.render.resolution_y=640;scene.render.resolution_percentage=100;scene.cycles.samples=16;scene.cycles.use_denoising=True
for state,poses in [('base',[('Scamper',4)]),('mutant',[('Attack',16),('Death',49)])]:
 title=state.title();rig=bpy.data.objects['RIG_Nibbler_'+title];mesh=bpy.data.objects['SK_Nibbler_'+title]
 for obj in scene.objects:
  if obj.name.startswith(('SK_','SOURCE_')):obj.hide_render=obj!=mesh
  if obj.type=='CURVES':obj.hide_render=not obj.name.startswith('GROOM_'+title+'_')
  if obj.name.startswith('GROOM_Surface_'):obj.hide_render=True
 clips=animate_rig(rig,state);height=.60 if state=='base' else 1.65
 camera=scene.camera;camera.data.type='ORTHO';camera.data.ortho_scale=height*1.65;camera.location=Vector((height*4,-height*.5,height*.65));target=Vector((0,-height*.05,height*.45));camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler()
 for label,frame in poses:
  rig.animation_data.action=next(c['action'] for c in clips if c['name']==label);scene.frame_set(frame);scene.render.filepath=str(OUT/f'final-{state}-{label.lower()}-{frame:02d}.png');bpy.ops.render.render(write_still=True)
print('FINAL_DIAGNOSTIC_RENDERS_COMPLETE',flush=True)
