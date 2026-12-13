"""Run in a disposable UE 5.9 project. Only validated packages are installed in Drey."""
import json, os, struct, hashlib
from pathlib import Path
import unreal as ue

root=Path(__file__).resolve().parents[3]
stage=Path(ue.Paths.project_dir()).resolve()
assert stage.parent==root/'Saved/Brood'
tools=ue.AssetToolsHelpers.get_asset_tools()
assets=ue.EditorAssetLibrary
heavy=stage.name.startswith('HeavyPhase2')
src=root/'Assets/Creatures/Rigged'/('HeavyRuntime' if heavy else 'FirstTurn')
if heavy:
    jobs={name:json.loads((src/(name+'.json')).read_text()) for name in ['springheel','bulwark','gallnut','matriarch']}
else:
    jobs=json.loads((src/'checks.json').read_text())['files']
mode=os.environ['DREY_BROOD_JOB']

def log(msg):
    ue.log('BROOD '+str(msg))

def ingest(file,dest,factory=None):
    task=ue.AssetImportTask()
    task.filename=str(file)
    task.destination_path=dest
    task.automated=True
    task.save=True
    if factory:
        task.factory=factory
    tools.import_asset_tasks([task])
    objects=task.get_objects()
    log([(o.get_name(),o.get_class().get_name()) for o in objects])
    assert objects,file
    return objects

def prepare(name,form,job):
    raw=(src/(name+'_motion.glb')).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==job['animated']
    end=20+struct.unpack_from('<I',raw,12)[0]
    data=json.loads(raw[20:end])
    buf=raw[end+8:]
    # Same packed images, separate data and colour samplers in our UE materials.
    for role,im in zip(['Color','ORM'],data.pop('images'),strict=True):
        view=data['bufferViews'][im['bufferView']]
        start=view['byteOffset']
        (stage/f'T_{form}_{role}.jpg').write_bytes(buf[start:start+view['byteLength']])
    del data['materials'],data['textures']
    del data['meshes'][0]['primitives'][0]['material']
    js=json.dumps(data,separators=(',',':')).encode()
    js+=b' '*(-len(js)%4)
    file=stage/f'SK_{form}.glb'
    file.write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(js)+len(buf),len(js),b'JSON')+js+raw[end:])
    return file

def run():
    for name,job in jobs.items():
        form=name.capitalize() if heavy else ('Base' if name.endswith('base') else 'Mutant')
        dest='/Game/Brood/'+form
        if mode=='Import':
            for o in ingest(prepare(name,form,job),dest):
                if isinstance(o,ue.AnimSequence):
                    log((o.get_name(),o.get_play_length(),o.get_editor_property('skeleton')))
                elif isinstance(o,ue.SkeletalMesh):
                    log((o.get_name(),o.get_bounds(),o.get_editor_property('materials')))
        else:
            path=f'{dest}/SK_{form}/SkeletalMeshes/SK_{form}'
            mesh=ue.load_asset(path)
            if mode=='Materials':
                build(form,mesh,dest,job)
            if mode=='Check':
                check(form,job,path,mesh,dest)
    log('DONE '+mode)

def check(form,job,path,mesh,dest):
    ext=ue.AnimPoseExtensions
    bounds=mesh.get_bounds()
    expected=job['length_cm'] if heavy else (72 if form=='Base' else 84)
    assert abs(bounds.origin.z-bounds.box_extent.z)<.05 and abs(bounds.box_extent.y*2-expected)<.05
    mat=mesh.get_editor_property('materials')[0].get_editor_property('material_interface')
    assert mat==ue.load_asset(dest+'/M_'+form)
    assert mat.get_editor_property('blend_mode')==(ue.BlendMode.BLEND_OPAQUE if heavy else ue.BlendMode.BLEND_MASKED)
    assert mat.get_editor_property('used_with_skeletal_mesh')
    if not heavy:
        assert 'RevealCM' in [str(n) for n in ue.MaterialEditingLibrary.get_scalar_parameter_names(mat)]
    for role in ['Color','ORM']:
        tex=ue.load_asset(dest+'/T_'+form+'_'+role)
        assert tex.get_editor_property('srgb')==(role=='Color')
        assert tex.get_editor_property('max_texture_size')==2048
    log((form,'size',bounds.box_extent*2,'floor',bounds.origin.z-bounds.box_extent.z))
    for clip,ticks in job['clips'].items():
        seq=ue.load_asset(path+clip)
        assert seq.get_editor_property('skeleton')==mesh.get_editor_property('skeleton')
        # Interchange rounds the 0.98 s Matriarch gait to 0.9791667 s.
        tolerance=.001 if clip=='Pursuit' else .0001
        assert abs(seq.get_play_length()-ticks/100)<tolerance,(clip,seq.get_play_length())
        heads=[]
        feet=[]
        for frame in range(ticks+1):
            pose=ext.get_anim_pose_at_time(seq,min(seq.get_play_length(),frame/100),ue.AnimPoseEvaluationOptions())
            def joint(key):
                return ext.get_bone_pose(pose,key,ue.AnimPoseSpaces.WORLD).translation
            if frame==0:
                names={str(n) for n in ext.get_bone_names(pose)}
                assert {'root','head','jaw','pelvis'}<=names,names
                if clip=='Pursuit':
                    foot=next(n for n in names if n.startswith('foot'))
                    if form=='Matriarch':
                        stride=next(n for n in names if n.startswith('stride'))
            if clip=='Pursuit':
                feet.append(joint(foot))
                if form=='Matriarch' and frame==0:
                    assert (joint(stride)-joint('pelvis')).length()>5
            assert joint('root').length()<.01
            head=joint('head')
            assert head.y>10 and head.z>2,(clip,frame,head)
            heads.append(head)
        if clip=='Pursuit':
            seam=max((heads[0]-heads[-1]).length(),(feet[0]-feet[-1]).length())
            assert seam<.2,(form,seam)
            travel=max(p.y for p in feet)-min(p.y for p in feet)
            assert travel>10,(form,travel)
            log((form,'hind paw travel cm',round(travel,2),'loop seam mm',round(10*seam,3)))
        motion=max((v-heads[0]).length() for v in heads)
        assert motion>1,(clip,motion)
        log((clip,'seconds',seq.get_play_length(),'head motion cm',round(motion,2),'start',heads[0]))

def build(form,mesh,dest,job):
    mutant=form=='Mutant'
    edit=ue.MaterialEditingLibrary
    matname='M_'+form
    path=dest+'/'+matname
    mat=ue.load_asset(path) if assets.does_asset_exist(path) else tools.create_asset(matname,dest,ue.Material,ue.MaterialFactoryNew())
    mat.set_editor_property('blend_mode',ue.BlendMode.BLEND_OPAQUE if heavy else ue.BlendMode.BLEND_MASKED)
    mat.set_editor_property('used_with_skeletal_mesh',True)
    edit.delete_all_material_expressions(mat)
    def node(kind,x,y,**props):
        obj=edit.create_material_expression(mat,getattr(ue,'MaterialExpression'+kind),x,y)
        for k,v in props.items():
            obj.set_editor_property(k,v)
        return obj
    def connect(a,b,pin,out=''):
        assert edit.connect_material_expressions(a,out,b,pin),(a,b,pin)
    def binary(kind,a,b,x,y):
        n=node(kind,x,y)
        connect(a,n,'A')
        connect(b,n,'B')
        return n
    def vec(rgb,x,y):
        return node('Constant3Vector',x,y,constant=ue.LinearColor(*rgb,1))
    def wire(a,prop,out=''):
        assert edit.connect_material_property(a,out,getattr(ue.MaterialProperty,'MP_'+prop))
    for role,y in [('Color',-520),('ORM',-190)]:
        name='T_'+form+'_'+role
        tpath=dest+'/'+name
        tex=ue.load_asset(tpath) if assets.does_asset_exist(tpath) else ingest(stage/(name+'.jpg'),dest,ue.TextureFactory())[0]
        color=role=='Color'
        tex.set_editor_property('max_texture_size',2048)
        tex.set_editor_property('compression_settings',ue.TextureCompressionSettings.TC_DEFAULT if color else ue.TextureCompressionSettings.TC_MASKS)
        tex.set_editor_property('srgb',color)
        assert assets.save_loaded_asset(tex,False)
        sample=node('TextureSample',-900,y,texture=tex,sampler_type=ue.MaterialSamplerType.SAMPLERTYPE_COLOR if color else ue.MaterialSamplerType.SAMPLERTYPE_MASKS)
        if color:
            tint=vec(job['tint'] if heavy else ((.88,.96,1) if mutant else (.88,1,.95)),-600,y-100)
            wire(binary('Multiply',sample,tint,-300,y),'BASE_COLOR')
        else:
            wire(sample,'ROUGHNESS','G')
            metal=node('Multiply',-300,y,const_b=.15)
            connect(sample,metal,'A','B')
            wire(metal,'METALLIC')
    if not heavy:
        # Shared local space is +Y forward, +Z up in the UE Interchange skeletal meshes.
        pos=node('LocalPosition',-1980,470)
        distance=binary('Distance',pos,vec((0,17,21),-1950,260),-1700,245)
        waves=[]
        for y,axis in [(510,(.23,.18,-.26)),(800,(-.34,.27,.13))]:
            phase=binary('DotProduct',pos,vec(axis,-1960,y+100),-1670,y)
            wave=node('Sine',-1480,y)
            connect(phase,wave,'')
            waves.append(wave)
        noise=binary('Add',*waves,-1250,580)
        radius=node('ScalarParameter',-1240,310,parameter_name='RevealCM',default_value=76.0 if mutant else 0.0)
        edge=binary('Subtract',binary('Add',distance,noise,-1010,470),radius,-820,410)
        mask=node('Multiply',-630,410,const_b=-1.0 if mutant else 1.0)
        connect(edge,mask,'A')
        overlap=node('Add',-400,410,const_b=3.25)
        connect(mask,overlap,'A')
        wire(overlap,'OPACITY_MASK')
        if mutant:
            rim=node('Subtract',-650,690,const_b=.85)
            connect(edge,rim,'A')
            glow=node('Saturate',-450,690)
            connect(rim,glow,'')
            wire(binary('Multiply',glow,vec((1.3,.035,.008),-420,900),-220,680),'EMISSIVE_COLOR')
    edit.recompile_material(mat)
    assert assets.save_loaded_asset(mat,False)
    slots=list(mesh.get_editor_property('materials'))
    assert len(slots)==1
    slots[0].set_editor_property('material_interface',mat)
    mesh.set_editor_property('materials',slots)
    assert assets.save_loaded_asset(mesh,False)
    log('Saved '+path)

run()
