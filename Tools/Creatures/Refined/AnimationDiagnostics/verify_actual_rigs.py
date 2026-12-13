from pathlib import Path
import bpy,sys,json,math
import numpy as np
from mathutils import Vector
sys.path.insert(0,r'C:\Projects\Random\xy-game\Tools\Creatures\Refined')
import animate
SOURCE=Path(r'C:\Projects\Random\xy-game\Assets\Creatures\NibblerV2\NibblerV2.blend')
OUT=Path(r'C:\Projects\Random\xy-game\Tools\Creatures\Refined\AnimationDiagnostics')
bpy.ops.wm.open_mainfile(filepath=str(SOURCE))
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=12;scene.cycles.use_denoising=True;scene.render.resolution_x=640;scene.render.resolution_y=640;scene.render.resolution_percentage=100
NO_RENDER='--no-render' in sys.argv
if NO_RENDER:
 for ob in scene.objects:
  if ob.type=='CURVES':ob.hide_viewport=True
report=[]
for state in ['base','mutant']:
 title=state.title();rig=bpy.data.objects['RIG_Nibbler_'+title];obj=bpy.data.objects['SK_Nibbler_'+title]
 for ob in scene.objects:
  if ob.name.startswith('SK_') or ob.name.startswith('SOURCE_'):ob.hide_render=(ob!=obj)
  if ob.type=='CURVES':ob.hide_render=not ob.name.startswith('GROOM_'+title+'_')
  if ob.name.startswith('GROOM_Surface_'):ob.hide_render=True
 # Probe the evaluated solid mesh; review nodes remove alpha card geometry.
 rig.animation_data_create();rig.animation_data.action=None;animate._reset(rig);bpy.context.view_layer.update()
 rest=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());rm=rest.to_mesh();solid=set()
 for polygon in rm.polygons:
  if polygon.material_index!=1:solid.update(polygon.vertices)
 solid=np.array(sorted(solid),dtype=np.int32)
 v=np.empty(len(rm.vertices)*3,dtype=np.float32);rm.vertices.foreach_get('co',v);rest_min=float(v.reshape((-1,3))[solid,2].min());rest.to_mesh_clear()
 clips=animate.animate_rig(rig,state)
 info={'state':state,'source':str(SOURCE),'rest_solid_min_z':rest_min,'clips':[]}
 for clip in clips:
  rig.animation_data.action=clip['action'];bounds=[];first=None;last=None;previous={};max_angle=0
  for frame in range(1,clip['end_frame']+1):
   scene.frame_set(frame);deps=bpy.context.evaluated_depsgraph_get();evaluated=obj.evaluated_get(deps);mesh=evaluated.to_mesh();coords=np.empty(len(mesh.vertices)*3,dtype=np.float32);mesh.vertices.foreach_get('co',coords);coords=coords.reshape((-1,3));assert np.isfinite(coords).all();minimum=coords[solid].min(axis=0);maximum=coords[solid].max(axis=0);bounds.append({'frame':frame,'min_z':float(minimum[2]),'max_z':float(maximum[2]),'height':float(maximum[2]-minimum[2])})
   for bone in rig.pose.bones:
    q=bone.rotation_quaternion.copy()
    if bone.name in previous:
     angle=q.rotation_difference(previous[bone.name]).angle;angle=min(angle,math.tau-angle);max_angle=max(max_angle,angle)
    previous[bone.name]=q
   sample=coords[::113].copy()
   if frame==1:first=sample
   if frame==clip['end_frame']:last=sample
   evaluated.to_mesh_clear()
  loop_error=float(np.max(np.abs(first-last)))
  if clip['loop']:assert loop_error<1e-5,(state,clip['name'],'mesh loop mismatch',loop_error)
  item={'name':clip['name'],'min_solid_z':min(b['min_z'] for b in bounds),'min_frame':min(bounds,key=lambda b:b['min_z'])['frame'],'max_height':max(b['height'] for b in bounds),'loop_endpoint_mesh_error':loop_error if clip['loop'] else None,'max_stance_error_m':clip['action']['max_stance_contact_error_metres'],'max_reach_error_m':clip['action']['max_ik_reach_error_metres'],'max_bone_rotation_per_frame_degrees':math.degrees(max_angle)}
  assert item['min_solid_z']>=-.0001,(state,clip['name'],'solid floor penetration',item['min_solid_z'])
  assert max_angle<math.pi*.5,(state,clip['name'],'pose discontinuity',math.degrees(max_angle))
  info['clips'].append(item);print(state,item,flush=True)
 # Geometry-scale review renders in pure side view, with all poses fitting.
 visible_height=.60 if state=='base' else 1.65
 cam=scene.camera;cam.data.type='ORTHO';cam.data.ortho_scale=visible_height*1.75;cam.location=Vector((visible_height*4,0,visible_height*.62));target=Vector((0,-.01,visible_height*.50));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
 render_names=[('Idle',1),('Scamper',4),('Scamper',8)] if state=='base' else [('Idle',1),('Bound',5),('Attack',16),('Death',49)]
 if NO_RENDER:render_names=[]
 for label,frame in render_names:
  clip=next(c for c in clips if c['name']==label);rig.animation_data.action=clip['action'];scene.frame_set(frame);scene.render.filepath=str(OUT/f'actual-{state}-{label.lower()}-{frame:02d}.png');bpy.ops.render.render(write_still=True)
 report.append(info)
(OUT/'actual-rig-validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('ACTUAL_RIG_VALIDATION_COMPLETE',flush=True)
