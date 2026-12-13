"""Isolated import and fresh-editor verification. No level packages are written."""
import os,runpy,json,time,traceback
from pathlib import Path
import unreal as ue

here=Path(__file__).resolve().parent
work=here.parents[2]/'Saved/PackImport/Spillway'
assert Path(ue.Paths.project_dir()).resolve()==work/'FallsStudy'
mode=os.environ['SPILL_STAGE']
data=json.loads((work/'geometry.json').read_text())
m=runpy.run_path(str(here/'materials.py'))
kit=runpy.run_path(str(here/'falls.py'))
props=m['setprops']
folder=m['folder']
assets=ue.EditorAssetLibrary
ed=ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem)
def log(*args):
    ue.log('SPILL '+' '.join(map(str,args)))


def ingest(key,ext,factory,options=None):
    task=ue.AssetImportTask()
    props(task,automated=True,replace_existing=True,replace_existing_settings=True,save=False,
          filename=str(work/(key+ext)),destination_path=folder,destination_name=key,factory=factory)
    if options:
        task.options=options
    m['tools'].import_asset_tasks([task])
    obj,=task.get_objects()
    assert obj.get_name()==key
    return obj


def make_mesh(key):
    opts=ue.FbxImportUI()
    props(opts,automated_import_should_detect_type=False,import_as_skeletal=False,
          import_mesh=True,import_materials=False,import_textures=False,import_animations=False,
          mesh_type_to_import=ue.FBXImportType.FBXIT_STATIC_MESH)
    props(opts.get_editor_property('static_mesh_import_data'),combine_meshes=True,
          generate_lightmap_u_vs=False,auto_generate_collision=False,convert_scene=True,convert_scene_unit=True,
          normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS,
          vertex_color_import_option=ue.VertexColorImportOption.REPLACE,build_nanite=False)
    return ingest(key,'.fbx',ue.FbxFactory(),opts)


def run():
    texkey='T_SpillFlow'
    if mode=='Import' and not assets.does_asset_exist(folder+'/'+texkey):
        tex=ingest(texkey,'.tga',ue.TextureFactory())
        props(tex,srgb=False,compression_settings=ue.TextureCompressionSettings.TC_MASKS,max_texture_size=1024)
        assert assets.save_loaded_asset(tex,False)
    tex=ue.load_asset(folder+'/'+texkey)
    assert tex and not tex.get_editor_property('srgb')
    assert tex.get_editor_property('compression_settings')==ue.TextureCompressionSettings.TC_MASKS
    result={}
    for name,info in data.items():
        key='SM_'+name
        mat=m['build'](name,tex) if mode in ('Import','Shade') else ue.load_asset(folder+'/M_'+name)
        assert mat
        if mode=='Import':
            mesh=make_mesh(key)
            mesh.set_material(0,mat)
            assert assets.save_loaded_asset(mesh,False)
        mesh=ue.load_asset(folder+'/'+key)
        assert mesh and mesh.get_material(0)==mat
        assert ed.get_simple_collision_count(mesh)==ed.get_convex_collision_count(mesh)==0
        n=mesh.get_num_triangles(0)
        size=mesh.get_bounds().box_extent*2
        cm=[round(c,2) for c in (size.x,size.y,size.z)]
        log(name,n,cm,mat.get_editor_property('blend_mode'))
        assert abs(n-info['triangles'])<=max(5,n*.005),name
        assert max(abs(a-b) for a,b in zip(cm,info['cm']))<.5
        if mode=='Check':
            errors=m['edit'].recompile_material(mat)
            assert not errors,list(errors)
            if name!='Droplets':
                assert tex in m['edit'].get_material_used_textures(mat)
        result[key]=dict(triangles=n,cm=cm,material=mat.get_name())
    if mode=='Check':
        assert result==json.loads((work/'Import.json').read_text())
    (work/(mode+'.json')).write_text(json.dumps(result,indent=2))


run()
if mode=='View':
    runpy.run_path(str(here/'preview.py'),init_globals=dict(work=work,kit=kit,props=props,log=log))
else:
    log('DONE',mode)
