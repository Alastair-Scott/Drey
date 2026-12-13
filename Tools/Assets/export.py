"""Create individual FBX meshes with centred placement pivots and material slot names."""
from pathlib import Path
import bpy
import json
import re

stage = Path('Saved/PackImport').resolve()
manifest = {}
packs = {'modular_industrial_pipes_01':'Pipe','industrial_microscope':'Microscope',
         'fir_sapling':'Sapling','fir_tree_01':'Fir','pine_tree_01':'Pine'}
for pack, label in packs.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(stage/(pack+'.gltf')))
    if label=='Microscope':
        bpy.context.view_layer.objects.active = bpy.data.objects[pack]
        bpy.ops.object.select_all(action='SELECT')
        bpy.ops.object.join()
    for obj in list(bpy.context.scene.objects):
        if obj.type!='MESH':
            continue
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        bpy.context.view_layer.objects.active=obj
        suffix=obj.name[len(pack):].removesuffix('_LOD0').replace('_pipe','_').upper()
        obj.name='SM_PH_'+label+suffix
        obj.location=(0,0,0)
        bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
        slots=[re.sub(r'\.\d+$','',m.name) for m in obj.data.materials]
        manifest[obj.name]=dict(pack=pack,slots=slots,dimensions=list(obj.dimensions))
        bpy.ops.export_scene.fbx(filepath=str(stage/'fbx'/(obj.name+'.fbx')),use_selection=True,
            object_types={'MESH'},bake_anim=False,use_tspace=True,mesh_smooth_type='FACE',use_mesh_modifiers=False,
            add_leaf_bones=False,axis_forward='-Y',axis_up='Z',apply_unit_scale=True)
(stage/'meshes.json').write_text(json.dumps(manifest,indent=2))


