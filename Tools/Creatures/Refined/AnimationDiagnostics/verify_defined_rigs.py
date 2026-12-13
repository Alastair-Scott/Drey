from pathlib import Path
import bpy, sys, json, math
from mathutils import Vector
sys.path.insert(0,r'C:\Projects\Random\xy-game\Tools\Creatures\Refined')
from animate import animate_rig
OUT=Path(r'C:\Projects\Random\xy-game\Tools\Creatures\Refined\AnimationDiagnostics')

from geometry import skeleton_definition, make_rig

def fixture(state):
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 return make_rig('Definition_'+state,skeleton_definition(state))

report=[]
for state in ['base','mutant']:
 rig=fixture(state);clips=animate_rig(rig,state);info={'state':state,'clips':[]}
 for clip in clips:
  rig.animation_data.action=clip['action'];start,end=clip['start_frame'],clip['end_frame'];matrices=[]
  for frame in [start,start+max(1,(end-start)//8),end]:
   bpy.context.scene.frame_set(frame);bpy.context.view_layer.update();sample={b.name:[v for row in b.matrix for v in row] for b in rig.pose.bones};assert all(math.isfinite(v) for m in sample.values() for v in m);matrices.append(sample)
  error=max(abs(a-b) for name in matrices[0] for a,b in zip(matrices[0][name],matrices[2][name]))
  change=max(abs(a-b) for name in matrices[0] for a,b in zip(matrices[0][name],matrices[1][name]))
  assert change>1e-4,(state,clip['name'],'no deformation')
  if clip['loop']:assert error<1e-5,(state,clip['name'],'bad loop',error)
  item={'name':clip['name'],'loop_error':error if clip['loop'] else None,'midpoint_change':change,'stance_error_m':clip['action']['max_stance_contact_error_metres'],'reach_error_m':clip['action']['max_ik_reach_error_metres']};info['clips'].append(item);print(state,item,flush=True)
 rig.animation_data.action=clips[0]['action'];bpy.context.scene.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=str(OUT/(state+'-defined-rig.blend')));report.append(info)
(OUT/'defined-rig-validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('FIXTURE_VALIDATION_COMPLETE',flush=True)
