import bpy,sys
sys.path.insert(0,r'C:\Projects\Random\xy-game\Tools\Creatures\Refined')
import animate
from geometry import make_rig,skeleton_definition
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
rig=make_rig('Debug',skeleton_definition('base'));old=animate._solve_limb;count=0

def wrapped(rig,limb,toe,pitch):
 global count
 count+=1
 out=old(rig,limb,toe,pitch)
 if out[0]>.001:print('REACH',count,limb.upper,'err',out[0],'toe',tuple(toe),'pitch',pitch,flush=True)
 return out
animate._solve_limb=wrapped
animate.animate_rig(rig,'base')
