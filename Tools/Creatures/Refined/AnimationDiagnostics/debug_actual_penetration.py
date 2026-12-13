import bpy,sys,numpy as np,json
sys.path.insert(0,r'C:\Projects\Random\xy-game\Tools\Creatures\Refined')
from animate import animate_rig
bpy.ops.wm.open_mainfile(filepath=r'C:\Projects\Random\xy-game\Assets\Creatures\NibblerV2\NibblerV2.blend')
rig=bpy.data.objects['RIG_Nibbler_Mutant'];obj=bpy.data.objects['SK_Nibbler_Mutant'];
for modifier in obj.modifiers:
 if modifier.type=='NODES':modifier.show_viewport=False
clips=animate_rig(rig,'mutant');solid=set();vmats={}
for p in obj.data.polygons:
 if p.material_index!=1:
  solid.update(p.vertices)
  for v in p.vertices:vmats[v]=p.material_index
solid=np.array(sorted(solid),dtype=np.int32)
for label,frame in [('Bound',9),('Attack',30),('Death',8),('Death',49)]:
 rig.animation_data.action=next(c['action'] for c in clips if c['name']==label);bpy.context.scene.frame_set(frame);e=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();co=np.empty(len(m.vertices)*3,dtype=np.float32);m.vertices.foreach_get('co',co);co=co.reshape((-1,3));ids=solid[np.argsort(co[solid,2])[:4]]
 print(label,frame,[{'index':int(i),'pos':list(map(float,co[i])),'material':obj.data.materials[vmats[int(i)]].name,'weights':[(obj.vertex_groups[g.group].name,round(g.weight,3)) for g in obj.data.vertices[int(i)].groups]} for i in ids],flush=True);e.to_mesh_clear()
