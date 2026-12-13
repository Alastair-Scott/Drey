"""Import into an isolated UE 5.9 project. Only the validated package subtree ships to Drey."""
from pathlib import Path
import json
import re
import unreal as ue
import os

root = Path(__file__).resolve().parents[2]
stage = root/'Saved/PackImport'
pack_type = os.environ.get('DREY_IMPORT','PolyHaven')
prefix = {'Sawmill':'QX_', 'FactoryProps':'FY_', 'PolyHaven':'PH_'}[pack_type]
fab = pack_type != 'PolyHaven'
props = pack_type == 'FactoryProps'
if fab:
    stage = stage/pack_type
source = stage if fab else root/'Assets/ThirdParty/PolyHaven'
dest = '/Game/ThirdParty/Fab' if fab else '/Game/ThirdParty/PolyHaven'
tools = ue.AssetToolsHelpers.get_asset_tools()
assets = ue.EditorAssetLibrary
edit = ue.MaterialEditingLibrary
manifest = json.loads((stage/'meshes.json').read_text())
materials = {}
paths = []


def save(obj):
    assert assets.save_loaded_asset(obj,False), obj.get_name()
    if obj.get_path_name() not in paths:
        paths.append(obj.get_path_name())


def load_file(path, folder, name, factory, options=None):
    task = ue.AssetImportTask()
    task.filename = str(path)
    task.destination_path = folder
    task.destination_name = name
    task.automated = True
    task.replace_existing = True
    task.factory = factory
    if options:
        task.options = options
    tools.import_asset_tasks([task])
    loaded, = task.get_objects()
    assert loaded.get_name()==name, loaded.get_path_name()
    return loaded


def surface(pack, key):
    folder = dest+'/'+pack
    files = source/pack/'textures'
    material_name = 'M_'+prefix+key
    path = folder+'/'+material_name
    mat = assets.load_asset(path) if assets.does_asset_exist(path) else tools.create_asset(
        material_name,folder,ue.Material,ue.MaterialFactoryNew())
    edit.delete_all_material_expressions(mat)

    def sample(suffix, y, compression, sampler):
        base = key.removesuffix('_Blend')
        src, = files.glob(base+'_'+suffix+('.*' if props else '_2k.*'))
        name='T_'+prefix+base+'_'+suffix
        texpath=folder+'/Textures/'+name
        tex=assets.load_asset(texpath) if assets.does_asset_exist(texpath) else load_file(
            src,folder+'/Textures',name,ue.TextureFactory())
        tex.set_editor_property('compression_settings',compression)
        tex.set_editor_property('srgb', suffix in ('diff','emission'))
        if suffix=='nor_gl':
            tex.set_editor_property('flip_green_channel',True)
        save(tex)
        node = edit.create_material_expression(mat,ue.MaterialExpressionTextureSample,-450,y)
        node.set_editor_property('texture',tex)
        node.set_editor_property('sampler_type',sampler)
        return node

    tc = ue.TextureCompressionSettings
    sm = ue.MaterialSamplerType
    prop = ue.MaterialProperty
    color = sample('diff',-420,tc.TC_DEFAULT,sm.SAMPLERTYPE_COLOR)
    arm = sample('arm',-130,tc.TC_MASKS,sm.SAMPLERTYPE_MASKS)
    normal = sample('nor_gl' if fab else 'nor_dx',160,tc.TC_NORMALMAP,sm.SAMPLERTYPE_NORMAL)
    assert edit.connect_material_property(color,'RGB',prop.MP_BASE_COLOR)
    if not props:
        assert edit.connect_material_property(arm,'R',prop.MP_AMBIENT_OCCLUSION)
    assert edit.connect_material_property(arm,'G',prop.MP_ROUGHNESS)
    assert edit.connect_material_property(arm,'B',prop.MP_METALLIC)
    assert edit.connect_material_property(normal,'RGB',prop.MP_NORMAL)
    if key.endswith('_Blend'):
        mat.set_editor_property('blend_mode',ue.BlendMode.BLEND_TRANSLUCENT)
        mat.set_editor_property('translucency_lighting_mode',ue.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
        mat.set_editor_property('two_sided',True)
        assert edit.connect_material_property(color,'A',prop.MP_OPACITY)
    if key=='Structure_CeilHighBayEnamel_dirty':
        emission=sample('emission',450,tc.TC_DEFAULT,sm.SAMPLERTYPE_COLOR)
        multiply=edit.create_material_expression(mat,ue.MaterialExpressionMultiply,-160,450)
        multiply.set_editor_property('const_b',2.5)
        assert edit.connect_material_expressions(emission,'RGB',multiply,'A')
        assert edit.connect_material_property(multiply,'',prop.MP_EMISSIVE_COLOR)
    if key=='LogWall':
        mat.set_editor_property('two_sided',True)
    if 'twig' in key:
        mat.set_editor_property('blend_mode',ue.BlendMode.BLEND_MASKED)
        mat.set_editor_property('two_sided',True)
        alpha=sample('alpha',450,tc.TC_MASKS,sm.SAMPLERTYPE_MASKS)
        assert edit.connect_material_property(alpha,'R',prop.MP_OPACITY_MASK)
    edit.recompile_material(mat)
    save(mat)
    materials[key]=mat


def mesh(name, entry):
    options=ue.FbxImportUI()
    for k,v in dict(automated_import_should_detect_type=False,import_as_skeletal=False,
                    import_mesh=True,import_animations=False,import_materials=False,import_textures=False,
                    mesh_type_to_import=ue.FBXImportType.FBXIT_STATIC_MESH).items():
        options.set_editor_property(k,v)
    data=options.get_editor_property('static_mesh_import_data')
    normals=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS
    if name=='SM_QX_WoodBeam_01':
        normals=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS
    for k,v in dict(combine_meshes=True,convert_scene=True,convert_scene_unit=True,
                    generate_lightmap_u_vs=False,auto_generate_collision=False,
                    remove_degenerates=True,normal_import_method=normals).items():
        data.set_editor_property(k,v)
    obj=load_file(stage/'fbx'/(name+'.fbx'),dest+'/'+entry['pack'],name,ue.FbxFactory(),options)
    for i,slot in enumerate(obj.get_editor_property('static_materials')):
        key=re.sub(r'[._]\d{3}$','',str(slot.get_editor_property('imported_material_slot_name')))
        assert key in entry['slots'], (key,entry)
        obj.set_material(i,materials[key])
    save(obj)
    ue.log('Imported '+name)


if not fab:
    surface('snow_02','snow_02')
for name,entry in manifest.items():
    for key in entry['slots']:
        if key not in materials:
            surface(entry['pack'],key)
    mesh(name,entry)
(stage/'packages.json').write_text(json.dumps(paths,indent=2))


