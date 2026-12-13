import hashlib,json,os
from pathlib import Path
import unreal as ue

root=Path(__file__).resolve().parents[3]
stage=root/'Saved/PackImport/Remnants'
assert Path(ue.Paths.project_dir()).resolve()==stage/'RemnantFinal'
mode=os.environ['REMNANT_STAGE']
write=mode=='Import'
catalog=json.loads((root/'Assets/ThirdParty/PolyHaven/Remnants/source.json').read_text())
meshes=json.loads((stage/'source.json').read_text())
folder='/Game/ThirdParty/PolyHaven/Remnants'
tools=ue.AssetToolsHelpers.get_asset_tools()
assets=ue.EditorAssetLibrary
edit=ue.MaterialEditingLibrary
editor=ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
tc=ue.TextureCompressionSettings
sm=ue.MaterialSamplerType
options={'Color':(tc.TC_DEFAULT,sm.SAMPLERTYPE_COLOR),'Normal':(tc.TC_NORMALMAP,sm.SAMPLERTYPE_NORMAL),
         'ARM':(tc.TC_MASKS,sm.SAMPLERTYPE_MASKS)}
results={}
def log(msg):
    ue.log('REMNANT '+msg)

def setprops(obj,**props):
    for key,value in props.items():
        obj.set_editor_property(key,value)

def ingest(src,dest,name,factory,settings=None):
    task=ue.AssetImportTask()
    setprops(task,filename=str(src),destination_path=dest,destination_name=name,automated=True,replace_existing=True,factory=factory)
    if settings:
        task.options=settings
    tools.import_asset_tasks([task])
    obj,=task.get_objects()
    assert obj.get_name()==name
    return obj

def load_texture(group,role,item):
    name=f'T_{group}_{role}'
    dest=folder+'/Textures'
    path=dest+'/'+name
    compression,sampler=options[role]
    if write and not assets.does_asset_exist(path):
        src=stage/(role+'.jpg')
        assert hashlib.sha256(src.read_bytes()).hexdigest()==item['sha256']
        tex=ingest(src,dest,name,ue.TextureFactory())
        setprops(tex,compression_settings=compression,srgb=role=='Color',max_texture_size=1024)
        assert assets.save_loaded_asset(tex,False)
    tex=ue.load_asset(path)
    assert tex and tex.get_editor_property('compression_settings')==compression
    assert tex.get_editor_property('srgb')==(role=='Color')
    assert tex.get_editor_property('max_texture_size')==1024 and not tex.get_editor_property('never_stream')
    if role=='Normal':
        assert not tex.get_editor_property('flip_green_channel')
    results[path]=dict(kind='Texture2D',role=role)
    return tex

def material(group,textures):
    name='M_'+group
    path=folder+'/'+name
    if write and not assets.does_asset_exist(path):
        mat=tools.create_asset(name,folder,ue.Material,ue.MaterialFactoryNew())
        setprops(mat,used_with_instanced_static_meshes=True)
        def node(kind,x,y,**props):
            n=edit.create_material_expression(mat,getattr(ue,'MaterialExpression'+kind),x,y)
            setprops(n,**props)
            return n
        def wire(n,channel,prop):
            assert edit.connect_material_property(n,channel,getattr(ue.MaterialProperty,'MP_'+prop))
        nodes={role:node('TextureSample',-800,i*330,texture=tex,sampler_type=options[role][1]) for i,(role,tex) in enumerate(textures.items())}
        wire(nodes['Color'],'RGB','BASE_COLOR')
        wire(nodes['Normal'],'RGB','NORMAL')
        wire(nodes['ARM'],'R','AMBIENT_OCCLUSION')
        wire(nodes['ARM'],'G','ROUGHNESS')
        wire(nodes['ARM'],'B','METALLIC')
        errors=edit.recompile_material(mat)
        assert not errors,list(errors)
        assert assets.save_loaded_asset(mat,False)
    mat=ue.load_asset(path)
    assert mat and mat.get_editor_property('used_with_instanced_static_meshes')
    assert not mat.get_editor_property('two_sided')
    assert mat.get_editor_property('blend_mode')==ue.BlendMode.BLEND_OPAQUE
    if not write:
        errors=edit.recompile_material(mat)
        assert not errors,list(errors)
    used=sorted(t.get_name() for t in edit.get_material_used_textures(mat))
    assert used==sorted(t.get_name() for t in textures.values()),(path,used)
    results[path]=dict(kind='Material',textures=used)
    return mat

def mesh(name,info,mat):
    path=folder+'/'+name
    if write and not assets.does_asset_exist(path):
        opts=ue.FbxImportUI()
        setprops(opts,automated_import_should_detect_type=False,import_as_skeletal=False,import_animations=False,
                 import_mesh=True,import_materials=False,import_textures=False,mesh_type_to_import=ue.FBXImportType.FBXIT_STATIC_MESH)
        setprops(opts.get_editor_property('static_mesh_import_data'),combine_meshes=True,convert_scene=True,convert_scene_unit=True,
                 generate_lightmap_u_vs=False,auto_generate_collision=False,remove_degenerates=True,
                 normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
        obj=ingest(stage/(name+'.fbx'),folder,name,ue.FbxFactory(),opts)
        obj.set_material(0,mat)
        assert assets.save_loaded_asset(obj,False)
    obj=ue.load_asset(path)
    slots=obj.get_editor_property('static_materials')
    assert len(slots)==1 and slots[0].get_editor_property('material_interface')==mat
    assert editor.get_simple_collision_count(obj)==editor.get_convex_collision_count(obj)==0
    b=obj.get_bounds()
    def xyz(p):
        return [round(x,3) for x in (p.x,p.y,p.z)]
    lo=xyz(b.origin-b.box_extent)
    hi=xyz(b.origin+b.box_extent)
    tris=obj.get_num_triangles(0)
    log(f'{name} min {lo} max {hi} tris {tris}')
    assert abs(tris-info['triangles'])<10
    results[path]=dict(kind='StaticMesh',minimum=lo,maximum=hi,triangles=tris,material=mat.get_name())
    if not write:
        assert all(abs(a-b)<.1 for a,b in zip(lo+hi,info['min']+info['max'])),name


tex={k:load_texture('Fence',k,d) for k,d in catalog['files'].items()}
mat=material('Fence',tex)
for name,info in meshes.items():
    mesh(name,info,mat)
assert len(results)==7
if not write:
    assert json.loads((stage/'imported.json').read_text())==results
(stage/('imported.json' if write else 'verified.json')).write_text(json.dumps(results,indent=2))
log('DONE '+mode)
