"""Run in disposable projects only, once per isolated.ps1 mode."""
import os,json,struct
from pathlib import Path
import unreal as ue

work = Path(__file__).resolve().parents[4]/'Saved/Brood/Queen'
mode = os.environ['DREY_QUEEN_MODE']
stage = Path(ue.Paths.project_dir()).resolve()
assert stage == work/('QueenBake' if mode=='Import' else 'QueenCheck')
dest = '/Game/Brood/Matriarch'
path = dest+'/SK_Matriarch/SkeletalMeshes/SK_Matriarch'
clips = dict(Sentinel=320,Biped=120,Swipe=190,Brood=310,Charge=300)
editor = ue.get_editor_subsystem(ue.SkeletalMeshEditorSubsystem)


def log(*msg):
    ue.log('QUEEN '+' '.join(map(str,msg)))


def ingest():
    raw = (work/'sample.glb').read_bytes()
    end = 20+struct.unpack_from('<I',raw,12)[0]
    g = json.loads(raw[20:end])
    for key in ('images','materials','textures'):
        del g[key]
    del g['meshes'][0]['primitives'][0]['material']
    data = json.dumps(g,separators=(',',':')).encode()
    data += b' '*(-len(data)%4)
    src = work/'SK_Matriarch.glb'
    src.write_bytes(struct.pack('<4sIII4s',b'glTF',2,len(raw)-end+20+len(data),len(data),b'JSON')+data+raw[end:])
    pipeline = ue.InterchangeGenericAssetsPipeline()
    animation = pipeline.get_editor_property('animation_pipeline')
    animation.set_editor_property('custom_bone_animation_sample_rate',100)
    params = ue.ImportAssetParameters()
    params.set_editor_property('is_automated',True)
    params.set_editor_property('override_pipelines',[ue.SystemLibrary.get_soft_object_path(pipeline)])
    manager = ue.InterchangeManager.get_interchange_manager_scripted()
    imported = manager.import_asset(path.rsplit('/',1)[0],manager.create_source_data(str(src)),params)
    log('Ingest',imported)
    assert imported
    assert ue.EditorAssetLibrary.save_directory(dest,only_if_is_dirty=False,recursive=True)
    assert all(ue.EditorAssetLibrary.does_asset_exist(path+k) for k in clips)


def weights(mesh):
    levels = editor.list_lo_ds(mesh)
    assert len(levels)==4
    for i in range(len(levels)):
        src = work/f'SK_Matriarch_LOD{i}.glb'
        assert editor.import_lod(mesh,i,str(src))==i
        log('Imported LOD',i)
    assert ue.EditorAssetLibrary.save_loaded_asset(mesh,False)


def check(mesh):
    skeleton = ue.load_asset(path+'_Skeleton')
    assert mesh.get_editor_property('skeleton')==skeleton
    assert mesh.get_editor_property('physics_asset')==ue.load_asset(path+'_PhysicsAsset')
    assert mesh.get_editor_property('materials')[0].get_editor_property('material_interface')==ue.load_asset(dest+'/M_Matriarch')
    levels = editor.list_lo_ds(mesh)
    assert len(levels)==4
    for i,row in enumerate(levels):
        log('Level',i,row.num_triangles,row.num_vertices,row.screen_size)
        assert row.num_triangles==[339913,169842,81823,23659][i]
        assert row.num_sections==1 and editor.get_lod_material_slot(mesh,i,0)==0
        assert abs(row.screen_size-[1,.75964,.33148,.10359][i])<.0002
        assert not editor.get_lod_build_settings(mesh,i).recompute_normals
    ext = ue.AnimPoseExtensions
    expect = json.loads((work/'expected.json').read_text())
    report = {}
    for name,ticks in clips.items():
        seq = ue.load_asset(path+name)
        assert seq.get_editor_property('skeleton')==skeleton
        seconds = seq.get_play_length()
        log('Clip',name,seconds)
        assert abs(seconds-ticks/100)<.001
        worst = {}
        for i in range(ticks+1):
            pose = ext.get_anim_pose_at_time(seq,min(seconds,i/100),ue.AnimPoseEvaluationOptions())
            if i==0:
                keys = {str(k).replace('_','.'):k for k in ext.get_bone_names(pose)}
                if name=='Sentinel':
                    log('Joints',keys)
            for key,frames in expect[name].items():
                actual = ext.get_bone_pose(pose,keys[key],ue.AnimPoseSpaces.WORLD).translation
                expected = ue.Vector(*frames[i])
                if i==0 and name=='Sentinel':
                    log(key,actual,expected)
                error = (actual-expected).length()
                worst[key] = max(worst.get(key,0),error)
                if name=='Brood' and key=='jaw' and i in [160,178,196,214,232]:
                    log('Launch',i,(actual+ue.Vector(0,89,-19))*1.75)
        log(name,'max unscaled cm',worst)
        report[name] = dict(seconds=seconds,worst=worst)
    (work/'ue.json').write_text(json.dumps(report,indent=2))
    assert all(max(r['worst'].values())<.01 for r in report.values())


if mode=='Import':
    ingest()
else:
    mesh = ue.load_asset(path)
    if mode=='Weights':
        weights(mesh)
    else:
        check(mesh)
log('DONE',mode)
