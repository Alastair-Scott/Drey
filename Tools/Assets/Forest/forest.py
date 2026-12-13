"""Isolated UE 5.9 import and fresh-load audit. Never targets Drey."""
import hashlib,json,os
from pathlib import Path
import unreal as ue

root=Path(__file__).resolve().parents[3]
stage=root/'Saved/PackImport/Forest'
assert Path(ue.Paths.project_dir()).resolve()==stage/'ForestStage'
mode=os.environ['FOREST_STAGE']
write=mode=='Import'
catalog=json.loads((root/'Assets/ThirdParty/PolyHaven/Forest/source.json').read_text())
meshes=json.loads((stage/'meshes.json').read_text())
folder='/Game/ThirdParty/PolyHaven/Forest'
tools=ue.AssetToolsHelpers.get_asset_tools()
assets=ue.EditorAssetLibrary
edit=ue.MaterialEditingLibrary
editor=ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
tc=ue.TextureCompressionSettings
sm=ue.MaterialSamplerType
options={'Color':(tc.TC_DEFAULT,sm.SAMPLERTYPE_COLOR),'Normal':(tc.TC_NORMALMAP,sm.SAMPLERTYPE_NORMAL),
         'ARM':(tc.TC_MASKS,sm.SAMPLERTYPE_MASKS),'Alpha':(tc.TC_MASKS,sm.SAMPLERTYPE_MASKS)}
screen={'Fern':.095,'Grass':.085,'Shrub':.12,'Log':.145}
results={}
def log(msg):
    ue.log('FOREST '+msg)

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
        src=stage/'raw'/group/item['url'].split('/')[-1]
        assert hashlib.sha256(src.read_bytes()).hexdigest()==item['sha256']
        tex=ingest(src,dest,name,ue.TextureFactory())
        setprops(tex,compression_settings=compression,srgb=role=='Color',max_texture_size=1024)
        if role=='Alpha':
            setprops(tex,do_scale_mips_for_alpha_coverage=True,alpha_coverage_thresholds=ue.Vector4(.36,0,0,0))
        assert assets.save_loaded_asset(tex,False)
    tex=ue.load_asset(path)
    assert tex and tex.get_editor_property('compression_settings')==compression
    assert tex.get_editor_property('srgb')==(role=='Color')
    assert tex.get_editor_property('max_texture_size')==1024 and not tex.get_editor_property('never_stream')
    if role=='Normal':
        assert not tex.get_editor_property('flip_green_channel')
    if role=='Alpha':
        assert tex.get_editor_property('do_scale_mips_for_alpha_coverage')
    results[path]=dict(kind='Texture2D',role=role)
    return tex

def material(group,textures):
    name='M_'+group
    path=folder+'/'+name
    plant=group!='Log'
    masked='Alpha' in textures
    if write and not assets.does_asset_exist(path):
        mat=tools.create_asset(name,folder,ue.Material,ue.MaterialFactoryNew())
        setprops(mat,two_sided=plant,used_with_instanced_static_meshes=True)
        if masked:
            setprops(mat,blend_mode=ue.BlendMode.BLEND_MASKED,opacity_mask_clip_value=.36)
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
        if masked:
            wire(nodes['Alpha'],'R','OPACITY_MASK')
        if plant:
            setprops(mat,shading_model=ue.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
            transmission=node('Multiply',-380,75,const_b=.35)
            assert edit.connect_material_expressions(nodes['Color'],'RGB',transmission,'A')
            wire(transmission,'','SUBSURFACE_COLOR')
        errors=edit.recompile_material(mat)
        assert not errors,list(errors)
        assert assets.save_loaded_asset(mat,False)
    mat=ue.load_asset(path)
    assert mat and mat.get_editor_property('used_with_instanced_static_meshes')
    assert mat.get_editor_property('two_sided')==plant
    assert mat.get_editor_property('blend_mode')==(ue.BlendMode.BLEND_MASKED if masked else ue.BlendMode.BLEND_OPAQUE)
    if plant:
        assert mat.get_editor_property('shading_model')==ue.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE
    if not write:
        errors=edit.recompile_material(mat)
        assert not errors,list(errors)
    used=sorted(t.get_name() for t in edit.get_material_used_textures(mat))
    assert used==sorted(t.get_name() for t in textures.values()),(path,used)
    results[path]=dict(kind='Material',textures=used,masked=masked,two_sided=plant)
    return mat

def mesh(name,info,mat):
    path=folder+'/'+name
    threshold=screen[info['group']]
    if write and not assets.does_asset_exist(path):
        opts=ue.FbxImportUI()
        setprops(opts,automated_import_should_detect_type=False,import_as_skeletal=False,import_animations=False,
                 import_mesh=True,import_materials=False,import_textures=False,mesh_type_to_import=ue.FBXImportType.FBXIT_STATIC_MESH)
        setprops(opts.get_editor_property('static_mesh_import_data'),combine_meshes=True,convert_scene=True,convert_scene_unit=True,
                 generate_lightmap_u_vs=False,auto_generate_collision=False,remove_degenerates=True,
                 normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS)
        obj=ingest(stage/'fbx'/(name+'.fbx'),folder,name,ue.FbxFactory(),opts)
        obj.set_material(0,mat)
        assert editor.import_lod(obj,1,str(stage/'fbx'/(name+'_Far.fbx')))==1
        assert editor.set_lod_screen_sizes(obj,[1.,threshold])
        assert assets.save_loaded_asset(obj,False)
    obj=ue.load_asset(path)
    slots=obj.get_editor_property('static_materials')
    assert len(slots)==1 and slots[0].get_editor_property('material_interface')==mat
    assert editor.get_simple_collision_count(obj)==editor.get_convex_collision_count(obj)==0
    sizes=editor.get_lod_screen_sizes(obj)
    assert len(sizes)==2 and abs(sizes[1]-threshold)<.001,list(sizes)
    b=obj.get_bounds()
    dim=b.box_extent*2
    cm=[round(x,2) for x in (dim.x,dim.y,dim.z)]
    z=round(b.origin.z-b.box_extent.z,2)
    tris=[obj.get_num_triangles(i) for i in (0,1)]
    log(f'{name} {cm} cm, floor {z}, tris {tris}')
    assert all(abs(a-b)<.3 for a,b in zip(cm,info['cm'])) and abs(z-info['z_min'])<.3
    assert all(abs(a-b)<max(3,b*.01) for a,b in zip(tris,[info['triangles'],info['far']]))
    results[path]=dict(kind='StaticMesh',cm=cm,z_min=z,triangles=tris,screen=threshold,material=mat.get_name())

materials={}
for group,data in catalog.items():
    tex={role:load_texture(group,role,item) for role,item in data['files'].items() if role in options}
    if group in screen:
        materials[group]=material(group,tex)
    log(group+' surfaces ready')
for name,info in meshes.items():
    mesh(name,info,materials[info['group']])
assert len(results)==31,len(results)
if not write:
    assert json.loads((stage/'imported.json').read_text())==results
(stage/('imported.json' if write else 'verified.json')).write_text(json.dumps(results,indent=2))
log('DONE '+mode)
