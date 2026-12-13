"""Split Quixel medium glTF sets into placeable FBX pieces. Use stock Fab Launcher cache."""
import bpy
import bmesh
import json
from pathlib import Path
import shutil

vault = Path('C:/ProgramData/Epic/EpicGamesLauncher/VaultCache/FabLibrary')
stage = Path('Saved/PackImport/Sawmill').resolve()
(stage/'fbx').mkdir(parents=True,exist_ok=True)
manifest={}
for key,label in [('yblvci2','LogWall'),('ziuncgegj','WoodBeam'),('ziupbhgiw','MetalBeam')]:
    src,=vault.rglob('SM_'+key+'_tier_2.gltf')
    textures=stage/'Sawmill/textures'
    textures.mkdir(parents=True, exist_ok=True)
    for role,suffix in [('B','diff'),('N','nor_gl'),('ORM','arm')]:
        shutil.copyfile(src.parent/'Textures'/f'T_{key}_2k_{role}.png',textures/f'{label}_{suffix}_2k.png')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(src))
    for i,obj in enumerate(sorted((o for o in bpy.context.scene.objects if o.type=='MESH'),key=lambda o:o.name)):
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        bpy.context.view_layer.objects.active=obj
        obj.name=f'SM_QX_{label}_{i+1:02}'
        bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
        if obj.name=='SM_QX_WoodBeam_01':
            # The 1.5 m source has a nearly collinear sliver along its edge, below 1 square millimetre.
            mesh=bmesh.new()
            mesh.from_mesh(obj.data)
            slivers=[f for f in mesh.faces if f.calc_area()<1e-6]
            assert len(slivers)==1
            bmesh.ops.delete(mesh,geom=slivers,context='FACES')
            mesh.to_mesh(obj.data)
            mesh.free()
        obj.data.materials[0].name=label
        manifest[obj.name]=dict(pack='Sawmill',slots=[label],dimensions=list(obj.dimensions))
        bpy.ops.export_scene.fbx(filepath=str(stage/'fbx'/(obj.name+'.fbx')),use_selection=True,
            object_types={'MESH'},bake_anim=False,use_tspace=True,mesh_smooth_type='FACE',use_mesh_modifiers=False,
            add_leaf_bones=False,axis_forward='-Y',axis_up='Z',apply_unit_scale=True)
assert len(manifest)==6
(stage/'meshes.json').write_text(json.dumps(manifest,indent=2))
