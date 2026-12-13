import bpy,sys,numpy as np
from pathlib import Path
p=Path(r'C:/Projects/Random/xy-game');sys.path.insert(0,str(p/'Tools/Creatures/Refined'))
import materials as mats
bpy.ops.wm.open_mainfile(filepath=str(p/'Assets/Creatures/NibblerV2/NibblerV2.blend'))
o=bpy.data.objects['SOURCE_ContinuousAnatomy'];print('INDICES',np.unique([x.material_index for x in o.data.polygons],return_counts=True))
for x in bpy.context.scene.objects:x.hide_render=True
mesh=bpy.data.meshes.new('CleanBake');mesh.from_pydata([v.co for v in o.data.vertices],[],[tuple(x.vertices) for x in o.data.polygons]);mesh.update()
uv=mesh.uv_layers.new(name='UVMap')
for i,x in enumerate(o.data.uv_layers.active.data):uv.data[i].uv=x.uv
obj=bpy.data.objects.new('CleanBake',mesh);bpy.context.collection.objects.link(obj)
mat=bpy.data.materials['SOURCE_BaseHide'];mesh.materials.append(mat)
obj.hide_render=False
maps=mats.bake_maps(obj,mat,p/'Saved','BakeProbe',512)
for k,f in maps.items():
 im=bpy.data.images.load(f,check_existing=False);a=np.array(im.pixels[:]).reshape(-1,4);print(k,a.min(0),a.max(0),a.mean(0))
