from pathlib import Path
import sys,bpy
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
import build_nibbler as build
bpy.ops.wm.open_mainfile(filepath=str(build.SOURCE))
build.configure_review_device()
scene=bpy.context.scene
scene.render.resolution_x=1000;scene.render.resolution_y=850;scene.cycles.samples=24
scene.render.image_settings.media_type='IMAGE';scene.render.image_settings.file_format='PNG'
for state,frame in [('base',1),('mutant',1),('transform',38)]:
 obj=build.select_state(state,frame);build.frame_camera(obj)
 scene.render.filepath=str(build.PREVIEWS/('review-'+state+'.png'))
 bpy.ops.render.render(write_still=True)
 print('QUICK_REVIEW',state,flush=True)
