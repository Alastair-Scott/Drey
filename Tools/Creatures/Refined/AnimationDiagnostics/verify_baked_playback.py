from pathlib import Path
import bpy,sys,json,math
from mathutils import Vector
sys.path.insert(0,r'C:\Projects\Random\xy-game\Tools\Creatures\Refined')
import animate
from geometry import skeleton_definition,make_rig
OUT=Path(r'C:\Projects\Random\xy-game\Tools\Creatures\Refined\AnimationDiagnostics')
original=animate._clip_pose
report=[]
ends={'Idle':97,'Scamper':25,'Sniff':73,'Startle':37,'Bound':33,'Threaten':61,'Attack':37,'Death':49}
for state in ['base','mutant']:
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 rig=make_rig('Playback_'+state,skeleton_definition(state));expected={}
 def record(rig,state,clip,t,limbs,body,leg):
  goals=original(rig,state,clip,t,limbs,body,leg)
  frame=1+round(t*(ends[clip]-1))
  expected[(clip,frame)]=[(limb.paw,toe.copy()) for limb,toe,pitch,stance in goals if stance]
  return goals
 animate._clip_pose=record
 clips=animate.animate_rig(rig,state);animate._clip_pose=original
 for clip in clips:
  rig.animation_data.action=clip['action'];maxerr=0;previous={};maxangle=0
  for frame in range(clip['start_frame'],clip['end_frame']+1):
   bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
   for name,toe in expected[(clip['name'],frame)]:
    bone=rig.pose.bones[name];actual=bone.matrix@Vector((0,bone.bone.length,0));maxerr=max(maxerr,(actual-toe).length)
   for bone in rig.pose.bones:
    q=bone.rotation_quaternion.copy()
    if bone.name in previous:
     delta=q.rotation_difference(previous[bone.name]).angle
     delta=min(delta,math.tau-delta)
     maxangle=max(maxangle,delta)
     if delta>1.3: print('JUMP',state,clip['name'],frame,bone.name,math.degrees(delta),flush=True)
    previous[bone.name]=q
  assert maxerr<1e-6,(state,clip['name'],'baked contact error',maxerr)
  # Inspect discontinuities before asserting the final threshold.
  item={'state':state,'clip':clip['name'],'max_baked_stance_error_m':maxerr,'max_bone_rotation_per_frame_degrees':math.degrees(maxangle)};report.append(item);print(item,flush=True)
(OUT/'baked-playback-validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('BAKED_PLAYBACK_PASSED',flush=True)
