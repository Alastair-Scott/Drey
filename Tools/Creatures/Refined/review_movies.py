"""Render real asset animation on the workstation's discrete AMD GPU."""
from pathlib import Path
import bpy,sys
here=Path(__file__).resolve().parent;sys.path.insert(0,str(here))
import build_nibbler as build
bpy.ops.wm.open_mainfile(filepath=str(build.SOURCE))
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='HIP';prefs.get_devices()
for d in prefs.devices:d.use='7900 XTX' in d.name
scene=bpy.context.scene;scene.cycles.device='GPU';scene.cycles.samples=24;scene.cycles.use_denoising=True
scene.render.resolution_x=800;scene.render.resolution_y=650;scene.render.fps=24
scene.render.image_settings.media_type='VIDEO';scene.render.image_settings.file_format='FFMPEG'
scene.render.ffmpeg.format='MPEG4';scene.render.ffmpeg.codec='H264';scene.render.ffmpeg.constant_rate_factor='HIGH'
for state,action,end,label in [('transform',None,73,'Mutation'),('base','A_Nibbler_Base_Scamper',25,'Scamper'),('mutant','A_Nibbler_Mutant_Attack',37,'Attack')]:
 obj=build.select_state(state,73 if state=='transform' else 1)
 if action:
  manifest=__import__('json').loads((build.DEST/'animation_manifest.json').read_text())
  entry=next(x for x in manifest[state] if x['name']==label)
  bpy.data.objects['RIG_Nibbler_'+state.title()].animation_data.action=bpy.data.actions[entry['action']]
 build.frame_camera(obj);scene.camera.data.ortho_scale*=1.12
 scene.frame_start=1;scene.frame_end=end;scene.frame_set(1)
 scene.render.filepath=str(build.PREVIEWS/('Nibbler-'+label+'.mp4'));bpy.ops.render.render(animation=True)
 print('ACTUAL_MOVIE_RENDERED',label,flush=True)
