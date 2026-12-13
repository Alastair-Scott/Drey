"""Preserve the GLB pivots, embedded maps and transparent slots of AssetsFactory v1."""
import bpy
import json
from pathlib import Path
import struct

vault = Path('C:/ProgramData/Epic/EpicGamesLauncher/VaultCache/FabLibrary/Free_Factory_Props_Sample-8ddd3c98')
src, = vault.rglob('manifest.json')
stage = Path('Saved/PackImport/FactoryProps').resolve()
textures = stage/'FactoryProps/textures'
textures.mkdir(parents=True,exist_ok=True)
(stage/'fbx').mkdir(exist_ok=True)
manifest = {}
for name, spec in json.loads(src.read_text()).items():
    source = src.parent/'glb'/(name+'.glb')
    raw = source.read_bytes()
    length, = struct.unpack_from('<I',raw,12)
    data = json.loads(raw[20:20+length])
    mat = data['materials'][0]
    key = name.removeprefix('SM_FY_')
    pbr = mat['pbrMetallicRoughness']
    maps = dict(diff=pbr['baseColorTexture'],nor_gl=mat['normalTexture'],arm=pbr['metallicRoughnessTexture'])
    if 'emissiveTexture' in mat:
        maps['emission'] = mat['emissiveTexture']
        assert mat['extensions']['KHR_materials_emissive_strength']['emissiveStrength']==2.5
    for suffix, tex in maps.items():
        image = data['images'][data['textures'][tex['index']]['source']]
        view = data['bufferViews'][image['bufferView']]
        start = 28+length+view.get('byteOffset',0)
        ext = {'image/jpeg':'jpg','image/png':'png'}[image['mimeType']]
        (textures/f'{key}_{suffix}.{ext}').write_bytes(raw[start:start+view['byteLength']])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(source))
    obj, = [o for o in bpy.context.scene.objects if o.type=='MESH']
    assert max(abs(x-y) for x,y in zip(obj.dimensions,spec['size_m']))<0.005, (name,list(obj.dimensions),spec)
    assert len(obj.data.polygons)==spec['tris'],name
    for m in obj.data.materials:
        m.name=m.name.removeprefix('M_FY_')
    slots=[m.name for m in obj.data.materials]
    assert set(slots)=={m.removeprefix('M_FY_') for m in spec['materials']}
    manifest[name]=dict(pack='FactoryProps',slots=slots,dimensions=list(obj.dimensions))
    bpy.ops.export_scene.fbx(filepath=str(stage/'fbx'/(name+'.fbx')),object_types={'MESH'},
        bake_anim=False,use_tspace=True,mesh_smooth_type='FACE',use_mesh_modifiers=False,
        add_leaf_bones=False,axis_forward='-Y',axis_up='Z',apply_unit_scale=True)
assert len(manifest)==15
(stage/'meshes.json').write_text(json.dumps(manifest,indent=2))
