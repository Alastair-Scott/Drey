from pathlib import Path
import bpy, sys, json, math
from mathutils import Vector
sys.path.insert(0,r'C:\Projects\Random\xy-game\Tools\Creatures\Refined')
from animate import animate_rig
OUT=Path(r'C:\Projects\Random\xy-game\Tools\Creatures\Refined\AnimationDiagnostics')

def fixture(state):
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 scale=1 if state=='base' else 4.1
 data=bpy.data.armatures.new('Fixture_'+state);rig=bpy.data.objects.new('RIG_Fixture_'+state,data);bpy.context.scene.collection.objects.link(rig);bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
 def bone(name,h,t,parent=None):
  b=data.edit_bones.new(name);b.head=Vector(h)*scale;b.tail=Vector(t)*scale
  if parent:b.parent=data.edit_bones[parent]
 bone('root',(0,0,0),(0,0,.03))
 bone('pelvis',(0,.095,.10),(0,.04,.105),'root');bone('spine',(0,.04,.105),(0,-.04,.12),'pelvis');bone('chest',(0,-.04,.12),(0,-.10,.125),'spine');bone('neck',(0,-.10,.125),(0,-.145,.145),'chest');bone('head',(0,-.145,.145),(0,-.205,.145),'neck');bone('jaw',(0,-.155,.13),(0,-.21,.125),'head')
 for side,sign in [('L',1),('R',-1)]:
  bone('ear.'+side,(sign*.025,-.145,.17),(sign*.03,-.13,.21),'head')
  for prefix,pts,parent in [('front',[(sign*.035,-.08,.12),(sign*.045,-.055,.065),(sign*.045,-.11,.025),(sign*.045,-.15,.008)],'chest'),('hind',[(sign*.04,.075,.10),(sign*.065,.025,.067),(sign*.055,.085,.025),(sign*.055,.015,.008)],'pelvis')]:
   for i,part in enumerate(['upper','lower','paw']):bone(prefix+'_'+part+'.'+side,pts[i],pts[i+1],parent if i==0 else prefix+'_'+['upper','lower','paw'][i-1]+'.'+side)
  if state=='mutant':
   pts=[(sign*.045,-.04,.15),(sign*.12,-.06,.22),(sign*.14,-.16,.16),(sign*.12,-.22,.06)]
   for i,part in enumerate(['upper','lower','blade']):bone('aux_'+part+'.'+side,pts[i],pts[i+1],'chest' if i==0 else 'aux_'+['upper','lower','blade'][i-1]+'.'+side)
 pts=[(0,.10,.11),(0,.17,.15),(0,.23,.22),(0,.25,.29),(0,.23,.36),(0,.18,.40),(0,.12,.40),(0,.08,.36),(0,.08,.31)]
 for i in range(8):bone('tail_%02d'%(i+1),pts[i],pts[i+1],'pelvis' if i==0 else 'tail_%02d'%i)
 bpy.ops.object.mode_set(mode='OBJECT');return rig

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
 rig.animation_data.action=clips[0]['action'];bpy.context.scene.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=str(OUT/(state+'-fixture.blend')));report.append(info)
(OUT/'fixture-validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('FIXTURE_VALIDATION_COMPLETE',flush=True)
