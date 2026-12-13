from pathlib import Path
import sys,bpy
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import build_nibbler as build
from face_pass import refine_face
bpy.ops.wm.open_mainfile(filepath=str(build.SOURCE));refine_face()
bpy.context.scene.cycles.device='CPU';bpy.ops.wm.save_as_mainfile(filepath=str(build.SOURCE))
