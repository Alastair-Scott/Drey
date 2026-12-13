"""Actual GPU-rendered asset review; does not alter the authoring scene."""
from pathlib import Path
import bpy,sys
here=Path(__file__).resolve().parent;sys.path.insert(0,str(here))
import build_nibbler as build
bpy.ops.wm.open_mainfile(filepath=str(build.SOURCE))
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='HIP';prefs.get_devices()
for d in prefs.devices:d.use='7900 XTX' in d.name
scene=bpy.context.scene;scene.cycles.device='GPU';scene.cycles.samples=96;scene.cycles.use_denoising=True
scene.render.resolution_x=1600;scene.render.resolution_y=1300
for state,frame in [('base',1),('mutant',1),('transform',38)]:
 obj=build.select_state(state,frame);build.frame_camera(obj)
 scene.render.filepath=str(build.PREVIEWS/('gpu-'+state+'.png'));bpy.ops.render.render(write_still=True)
 print('GPU_REVIEW_COMPLETE',state,flush=True)
