import bpy,sys
from pathlib import Path
here=Path(__file__).resolve().parent;sys.path.insert(0,str(here))
import build_nibbler as build,export_refined
bpy.ops.wm.open_mainfile(filepath=str(build.SOURCE));export_refined.export_all(build.DEST,skip_grooms=True)
