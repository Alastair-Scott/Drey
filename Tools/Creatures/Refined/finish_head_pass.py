from pathlib import Path
import bpy,sys
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import build_nibbler as build,export_refined
bpy.ops.wm.open_mainfile(filepath=str(build.SOURCE))
build.bake_materials();build.animate()
bpy.context.scene.cycles.device='CPU';bpy.ops.wm.save_as_mainfile(filepath=str(build.SOURCE))
export_refined.export_all(build.DEST,groom_parts={'Ear_L','Ear_R'})
print('HEAD_PASS_REBAKED_AND_EXPORTED',flush=True)
