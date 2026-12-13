from pathlib import Path
import sys,bpy
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import build_nibbler as build
from head_pass import refine_head
bpy.ops.wm.open_mainfile(filepath=str(build.SOURCE));refine_head()
bpy.context.scene.cycles.device='CPU';bpy.ops.wm.save_as_mainfile(filepath=str(build.SOURCE))
build.configure_review_device();scene=bpy.context.scene;scene.cycles.samples=72
scene.render.resolution_x=1100;scene.render.resolution_y=1100
for state,center,size in [('base',(0,-.25,.32),.36),('mutant',(0,-.68,.61),.80)]:
    obj=build.select_state(state,1);cam=scene.camera;cam.data.ortho_scale=size
    cam.location=__import__('mathutils').Vector(center)+__import__('mathutils').Vector((2,-3,.35))
    build.look_at(cam,center);scene.render.filepath=str(build.PREVIEWS/('head-pass-'+state+'.png'));bpy.ops.render.render(write_still=True)
