"""Rebake, animate and export a reviewed model while keeping F12 portable."""
from pathlib import Path
import sys,bpy
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import build_nibbler as build,export_refined
bpy.ops.wm.open_mainfile(filepath=str(build.SOURCE))
build.mats.surviving_mutant_coat(bpy.data.materials['SOURCE_MutantMuscle'],build.TEXTURES/'T_Undercoat_Source.png')
build.bake_materials();build.animate()
bpy.context.scene.cycles.device='CPU'
bpy.ops.wm.save_as_mainfile(filepath=str(build.SOURCE))
export_refined.export_all(build.DEST)
print('SURFACE_PASS_EXPORT_COMPLETE',flush=True)
