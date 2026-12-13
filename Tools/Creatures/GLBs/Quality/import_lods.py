"""UE 5.9 only. Never run against Drey. Each command works on the isolated clone."""
import hashlib,json,os,re
from pathlib import Path
import unreal as ue

stage=Path(ue.Paths.project_dir()).resolve()
assert stage.parent==Path(__file__).resolve().parents[4]/'Saved/Brood'
assert re.fullmatch('BroodQuality[0-9]+',stage.name)
jobs=json.loads((stage/'stage.json').read_text())['jobs']
mode=os.environ['BROOD_QUALITY_MODE']
batch=os.environ['BROOD_QUALITY_BATCH']
forms={'Pair':['Base','Mutant'],'Heavies':['Bulwark','Matriarch','Springheel','Gallnut'],'All':list(jobs)}[batch]
editor=ue.get_editor_subsystem(ue.SkeletalMeshEditorSubsystem)
assets=ue.EditorAssetLibrary
high_color={'Base','Mutant','Matriarch'}

def log(*msg):
    ue.log('QUALITY '+' '.join(map(str,msg)))

log('LOD functions',[k for k in dir(editor) if 'lod' in k or 'lo_d' in k])
def rows(mesh):
    return editor.list_lo_ds(mesh)

def screen_sizes(mesh,form):
    length=jobs[form]['length']
    # Relative to the bounding sphere. Use a shared near cutover distance for both reveal forms.
    pixels={'Base':[500*72/84,120,50],'Mutant':[500,220,70],'Gallnut':[500,155],
            'Springheel':[500,235,78],'Bulwark':[500,220,80],'Matriarch':[550,240,75]}
    ratio=2*mesh.get_bounds().sphere_radius/(length*1080)
    return [1.0]+[round(v*ratio,5) for v in pixels[form]]

def setup(mesh,form,job):
    log('Beginning',form,'existing',[(r.num_triangles,r.screen_size) for r in rows(mesh)])
    for i,lod in enumerate(job['lods']):
        source=stage/'Inputs'/lod['file']
        assert hashlib.sha256(source.read_bytes()).hexdigest()==lod['sha']
        current=rows(mesh)
        if i>=len(current) or current[i].num_triangles!=lod['triangles']:
            # The synchronous Interchange path lets us check the real result after each call.
            assert editor.import_lod(mesh,i,str(source))==i
        info=rows(mesh)
        log(form,'level',i,[(r.num_triangles,r.num_vertices,r.screen_size,r.num_sections) for r in info])
        assert len(info)>i and info[i].num_triangles==lod['triangles'],(form,i,lod)
    for i,screen in enumerate(screen_sizes(mesh,form)):
        settings=editor.get_lod_properties(mesh,i)
        if i==0:
            log(form,'screen setting',settings.get('ScreenSize'),'hysteresis',settings.get('LODHysteresis'))
        editor.set_lod_properties(mesh,i,{'ScreenSize':f'(Default={screen:.6f})','LODHysteresis':f'{screen*.08 if i else 0:.6f}'})
    assert assets.save_loaded_asset(mesh,False)

def verify(form,job,mesh,path):
    base='/Game/Brood/'+form
    assert mesh.get_editor_property('skeleton')==ue.load_asset(path+'_Skeleton')
    assert mesh.get_editor_property('physics_asset')==ue.load_asset(path+'_PhysicsAsset')
    materials=mesh.get_editor_property('materials')
    assert len(materials)==1,(form,len(materials))
    mat=materials[0].get_editor_property('material_interface')
    assert mat==ue.load_asset(base+'/M_'+form) and mat.get_editor_property('used_with_skeletal_mesh')
    reveal=form in ('Base','Mutant')
    assert mat.get_editor_property('blend_mode')==(ue.BlendMode.BLEND_MASKED if reveal else ue.BlendMode.BLEND_OPAQUE)
    if reveal:
        assert 'RevealCM' in [str(p) for p in ue.MaterialEditingLibrary.get_scalar_parameter_names(mat)]
    bounds=mesh.get_bounds()
    floor=bounds.origin.z-bounds.box_extent.z
    assert abs(floor)<.2 and abs(bounds.box_extent.y*2-job['length'])<.2,(form,bounds)
    levels=[]
    for i,(row,source,size) in enumerate(zip(rows(mesh),job['lods'],screen_sizes(mesh,form),strict=True)):
        assert row.num_triangles==source['triangles'] and row.num_vertices>0,(form,i,row)
        assert row.num_sections==1 and editor.get_lod_material_slot(mesh,i,0)==0,(form,i,row)
        assert abs(row.screen_size-size)<.0002 and not row.is_generated,(form,i,row)
        build=editor.get_lod_build_settings(mesh,i)
        assert not build.recompute_normals and build.recompute_tangents,(form,i,build)
        levels.append(dict(triangles=row.num_triangles,vertices=row.num_vertices,screen=round(row.screen_size,6),
                           hysteresis=float(editor.get_lod_properties(mesh,i)['LODHysteresis'])))
    clips={}
    ext=ue.AnimPoseExtensions
    for clip,ticks in job['clips'].items():
        seq=ue.load_asset(path+clip)
        assert seq.get_editor_property('skeleton')==mesh.get_editor_property('skeleton')
        assert abs(seq.get_play_length()-ticks/100)<.001
        heads=[]
        for tick in range(ticks+1):
            pose=ext.get_anim_pose_at_time(seq,min(seq.get_play_length(),tick/100),ue.AnimPoseEvaluationOptions())
            def joint(k):
                return ext.get_bone_pose(pose,k,ue.AnimPoseSpaces.WORLD).translation
            assert joint('root').length()<.01
            head=joint('head')
            assert head.y>10 and head.z>2
            heads.append(head)
        motion=max((v-heads[0]).length() for v in heads)
        assert motion>1
        clips[clip]=dict(seconds=round(seq.get_play_length(),6),head_motion_cm=round(motion,2))
    textures={}
    for role in ('Color','ORM'):
        tex=ue.load_asset(f'{base}/T_{form}_{role}')
        assert tex.get_editor_property('srgb')==(role=='Color')
        cap=tex.get_editor_property('max_texture_size')
        assert cap==(4096 if role=='Color' and form in high_color and mode=='Final' else 2048)
        textures[role]=cap
    log('Verified',form,levels,clips,textures)
    return dict(levels=levels,clips=clips,textures=textures,floor=floor,sphere_cm=bounds.sphere_radius)

report={}
for form in forms:
    job=jobs[form]
    path='/Game/'+job['mesh'].removesuffix('.uasset')
    mesh=ue.load_asset(path)
    assert mesh,path
    if mode=='Import':
        setup(mesh,form,job)
    if mode=='Color':
        if form in high_color:
            tex=ue.load_asset(f'/Game/Brood/{form}/T_{form}_Color')
            tex.set_editor_property('max_texture_size',4096)
            assert assets.save_loaded_asset(tex,False)
            log('Saved colour',form)
    else:
        report[form]=verify(form,job,mesh,path)
if report:
    (stage/(mode+batch+'.json')).write_text(json.dumps(report,indent=2))
log('DONE',mode,batch)
