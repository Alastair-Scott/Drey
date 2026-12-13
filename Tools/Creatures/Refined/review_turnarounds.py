from pathlib import Path
import bpy,sys
from mathutils import Vector as V
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import build_nibbler as build
bpy.ops.wm.open_mainfile(filepath=str(build.SOURCE));build.configure_review_device()
scene=bpy.context.scene;scene.cycles.samples=72;scene.cycles.use_denoising=True
scene.render.resolution_x=1000;scene.render.resolution_y=1100
for state in ['base','mutant']:
    obj=build.select_state(state,1)
    for view,direction in [('side',(3,0,.25)),('front',(0,-3,.25)),('back',(0,3,.25))]:
        build.frame_camera(obj,'side');camera=scene.camera
        # Retain the full groom framing while rotating around its observed centre.
        center=V((0,.04 if state=='base' else .10,.34 if state=='base' else .86))
        camera.location=center+V(direction)*2
        build.look_at(camera,center);camera.data.ortho_scale*=1.04
        scene.render.filepath=str(build.PREVIEWS/(state+'-turn-'+view+'.png'));bpy.ops.render.render(write_still=True)
print('ACTUAL_TURNAROUNDS_RENDERED',flush=True)
