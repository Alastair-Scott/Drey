from pathlib import Path
import sys,bpy,json,numpy as np
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import build_nibbler as build
bpy.ops.wm.open_mainfile(filepath=str(build.SOURCE))
for obj in bpy.context.scene.objects:obj.hide_render=True
mat=bpy.data.materials['M_Nibbler_EarAndPads']
bpy.ops.mesh.primitive_plane_add(size=1);obj=bpy.context.object;obj.data.materials.append(mat)
maps=build.mats.bake_maps(obj,mat,build.TEXTURES,'T_Nibbler_EarAndPads',2048)
image=bpy.data.images.load(maps['Roughness'],check_existing=False)
a=np.empty(len(image.pixels),dtype=np.float32);image.pixels.foreach_get(a)
expected=mat.node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value
actual=float(a.reshape(-1,4)[:,:3].mean());assert abs(actual-expected)<.025,(actual,expected)
print('CONSTANT_ROUGHNESS_BAKE_VERIFIED',actual,expected,flush=True)
build.mats.baked_material('M_Nibbler_EarAndPads_PBR',maps)
bpy.data.objects.remove(obj,do_unlink=True)
manifest=json.loads((build.DEST/'material_maps.json').read_text());manifest['M_Nibbler_EarAndPads_PBR']=maps
(build.DEST/'material_maps.json').write_text(json.dumps(manifest,indent=2))
build.select_state('base',1);build.frame_camera(bpy.data.objects['SK_Nibbler_Base']);bpy.context.scene.cycles.device='CPU'
bpy.ops.wm.save_as_mainfile(filepath=str(build.SOURCE))
