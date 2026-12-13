from pathlib import Path
import sys,bpy
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import build_nibbler as build
from organic_pass import refine_organic
bpy.ops.wm.open_mainfile(filepath=str(build.SOURCE))
from restore_authoring import restore
restore()
refine_organic()
for name in ['SOURCE_MutantMuscle','M_Nibbler_WetTissue']:build.mats.organic_tissue(bpy.data.materials[name])
bpy.context.scene.cycles.device='CPU'
bpy.ops.wm.save_as_mainfile(filepath=str(build.SOURCE))
