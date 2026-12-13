from pathlib import Path
import sys,bpy
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import build_nibbler as build,export_refined
from fine_coat import refine_fine_coat
bpy.ops.wm.open_mainfile(filepath=str(build.SOURCE));refine_fine_coat()
bpy.context.scene.cycles.device='CPU';bpy.ops.wm.save_as_mainfile(filepath=str(build.SOURCE))
export_refined.export_all(build.DEST)
