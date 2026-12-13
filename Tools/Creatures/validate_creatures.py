"""Validate generated rig deformation, export contents and round-trip FBX scale."""
from pathlib import Path
import bpy, json, math
ROOT=Path(r'C:\Projects\Random\xy-game\Assets\Creatures')
results=[]
for name in ['Nibbler','Razorback','Spitter','Dreadnought']:
 folder=ROOT/name
 bpy.ops.wm.open_mainfile(filepath=str(folder/(name+'.blend')))
 arm=bpy.data.objects['RIG_'+name];obj=bpy.data.objects['SK_'+name];scene=bpy.context.scene
 assert len(arm.data.bones)==29,(name,'bone count',len(arm.data.bones))
 weighted=0
 for v in obj.data.vertices:
  total=sum(g.weight for g in v.groups)
  assert abs(total-1)<.001,(name,'weight sum',v.index,total)
  assert all(math.isfinite(x) for x in v.co)
  weighted+=bool(v.groups)
 assert weighted==len(obj.data.vertices)
 clips=[]
 for label in ['Idle','Run','Attack','Death','Pounce','Unfold']:
  action=bpy.data.actions['A_'+name+'_'+label];arm.animation_data.action=action
  start,end=map(int,action.frame_range)
  positions=[]
  for frame in [start,(start+end)//2,end]:
   scene.frame_set(frame);deps=bpy.context.evaluated_depsgraph_get();evaluated=obj.evaluated_get(deps);mesh=evaluated.to_mesh()
   # A stable vertex sample detects actual mesh deformation and invalid data.
   sample=[tuple(mesh.vertices[i].co) for i in range(0,len(mesh.vertices),max(1,len(mesh.vertices)//100))]
   assert all(math.isfinite(c) for p in sample for c in p)
   positions.append(sample);evaluated.to_mesh_clear()
  change=max((sum((a-b)**2 for a,b in zip(p,q)))**.5 for p,q in zip(positions[0],positions[1]))
  assert change>1e-5,(name,label,'does not deform mesh')
  loop_delta=max((sum((a-b)**2 for a,b in zip(p,q)))**.5 for p,q in zip(positions[0],positions[2]))
  if label in ['Idle','Run']:assert loop_delta<1e-4,(name,label,'loop discontinuity',loop_delta)
  clips.append(dict(name=label,start_frame=start,end_frame=end,max_midpoint_deformation_metres=change,loop_endpoint_error_metres=loop_delta if label in ['Idle','Run'] else None))
 arm.animation_data.action=None
 for p in arm.pose.bones:p.location=(0,0,0);p.rotation_euler=(0,0,0);p.scale=(1,1,1)
 scene.frame_set(1);bpy.context.view_layer.update();rest_dims=list(obj.dimensions)
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 bpy.ops.import_scene.fbx(filepath=str(folder/('SK_'+name+'.fbx')),automatic_bone_orientation=False,use_anim=False)
 importedmesh=next(o for o in bpy.context.scene.objects if o.type=='MESH');importedarm=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE');bpy.context.view_layer.update()
 round_dims=list(importedmesh.dimensions)
 error=max(abs(a-b) for a,b in zip(rest_dims,round_dims))
 assert error<.001,(name,'FBX unit roundtrip changed dimensions',rest_dims,round_dims)
 assert len(importedarm.data.bones)==29
 exported_animations=[]
 for clip in clips:
  fbx=folder/'Animations'/('A_'+name+'_'+clip['name']+'.fbx')
  assert fbx.stat().st_size>10000
  # Isolate each animation import to check that real keyframes survived export.
  bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
  before=set(bpy.data.actions)
  bpy.ops.import_scene.fbx(filepath=str(fbx),use_anim=True)
  newactions=[a for a in bpy.data.actions if a not in before]
  assert newactions,(name,clip['name'],'no imported animation')
  keyrange=list(newactions[0].frame_range)
  assert keyrange[1]-keyrange[0]>=clip['end_frame']-clip['start_frame']-1
  exported_animations.append(dict(name=clip['name'],imported_frame_range=keyrange))
 result=dict(name=name,passed=True,weighted_vertices=weighted,bones=29,rest_dimensions_metres=rest_dims,fbx_roundtrip_dimensions_metres=round_dims,fbx_scale_error_metres=error,clips=clips,fbx_animations=exported_animations)
 results.append(result);print('VALIDATED',name,flush=True)
(ROOT/'validation.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
manifest=dict(schema_version=1,stage='rigged procedural prototypes',units='metres',fps=24,creatures=[])
for result in results:
 name=result['name'];data=json.loads((ROOT/name/'asset.json').read_text())
 manifest['creatures'].append(dict(id=name.lower(),display_name=name,role=data['role'],source_blend=f'{name}/{name}.blend',mesh_fbx=f'{name}/SK_{name}.fbx',preview_png=f'{name}/Preview.png',attack_preview_png=f'{name}/AttackPreview.png',dimensions_metres=result['rest_dimensions_metres'],animations=[dict(name=a['name'],fbx=f"{name}/Animations/{a['name']}.fbx",fps=24,start_frame=a['frames'][0],end_frame=a['frames'][1],loop=a['loop'],root_motion=False) for a in data['animations']]))
(ROOT/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print('ALL_CREATURES_VALIDATED',flush=True)
