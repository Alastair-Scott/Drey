"""Import the refined Nibbler, preserving the original prototype pack."""
from pathlib import Path
import json,sys,math
import unreal
ROOT=Path(__file__).resolve().parents[2]
PACK=ROOT/'Assets/Creatures/NibblerV2'
DEST='/Game/NibblerV2'
LIB=unreal.EditorAssetLibrary
MAT=unreal.MaterialEditingLibrary
TOOLS=unreal.AssetToolsHelpers.get_asset_tools()


def save(asset):
    LIB.save_loaded_asset(asset,only_if_is_dirty=False)
    return asset


def compile_material(m):
    try:MAT.recompile_material(m)
    except RuntimeError as error:
        if 'no renderer' not in str(error):raise
    return m


def import_file(path,folder,name,options=None,factory=None):
    task=unreal.AssetImportTask();task.filename=str(path);task.destination_path=folder;task.destination_name=name
    task.automated=True;task.replace_existing=True;task.replace_existing_settings=True;task.save=True
    if options:task.options=options
    if factory:task.factory=factory
    TOOLS.import_asset_tasks([task])
    result=[unreal.load_asset(p) for p in task.imported_object_paths]
    if not result:raise RuntimeError('Nothing imported: '+str(path))
    return result


def fbx_options(mesh,skeleton=None):
    o=unreal.FbxImportUI()
    for key,value in {'automated_import_should_detect_type':False,'import_as_skeletal':True,'import_mesh':mesh,'import_animations':not mesh,'import_materials':False,'import_textures':False,'create_physics_asset':False,'mesh_type_to_import':unreal.FBXImportType.FBXIT_SKELETAL_MESH if mesh else unreal.FBXImportType.FBXIT_ANIMATION}.items():o.set_editor_property(key,value)
    if skeleton:o.set_editor_property('skeleton',skeleton)
    data=o.get_editor_property('skeletal_mesh_import_data' if mesh else 'anim_sequence_import_data')
    values={'convert_scene':True,'convert_scene_unit':True,'import_uniform_scale':1}
    if mesh:values.update(import_morph_targets=True,update_skeleton_reference_pose=True,normal_import_method=unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS_AND_TANGENTS,normal_generation_method=unreal.FBXNormalGenerationMethod.BUILT_IN)
    else:values.update(use_default_sample_rate=False,custom_sample_rate=24)
    for key,value in values.items():data.set_editor_property(key,value)
    return o


def material(name):
    path=DEST+'/Materials/'+name
    result=unreal.load_asset(path)
    if not result:result=TOOLS.create_asset(name,DEST+'/Materials',unreal.Material,unreal.MaterialFactoryNew())
    MAT.delete_all_material_expressions(result)
    MAT.set_material_usage(result,unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH)
    return result


def node(m,kind,**properties):
    result=MAT.create_material_expression(m,kind)
    for name,value in properties.items():result.set_editor_property(name,value)
    return result


def scalar(m,value):return node(m,unreal.MaterialExpressionConstant,r=value)

def constant_material(name,color,roughness):
    m=material(name)
    c=node(m,unreal.MaterialExpressionConstant3Vector,constant=unreal.LinearColor(*color,1))
    MAT.connect_material_property(c,'',unreal.MaterialProperty.MP_BASE_COLOR)
    MAT.connect_material_property(scalar(m,roughness),'',unreal.MaterialProperty.MP_ROUGHNESS)
    compile_material(m);return save(m)


def texture(path,normal=False,linear=False):
    name=Path(path).stem;dest=DEST+'/Textures/'+name
    t=unreal.load_asset(dest)
    t=import_file(path,DEST+'/Textures',name)[0]
    if normal:t.compression_settings=unreal.TextureCompressionSettings.TC_NORMALMAP;t.srgb=False;t.flip_green_channel=True
    elif linear:t.srgb=False;t.compression_settings=unreal.TextureCompressionSettings.TC_MASKS
    save(t);return t


def texture_node(m,path,channel):
    normal=channel=='Normal';linear=channel=='Roughness'
    t=texture(path,normal,linear)
    n=node(m,unreal.MaterialExpressionTextureSample,texture=t)
    n.sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL if normal else unreal.MaterialSamplerType.SAMPLERTYPE_MASKS if linear else unreal.MaterialSamplerType.SAMPLERTYPE_COLOR
    return n


def pbr_material(name,maps):
    m=material(name)
    if 'EarAndPads' in name or 'WetTissue' in name:m.set_editor_property('two_sided',True)
    for channel,prop in [('BaseColor',unreal.MaterialProperty.MP_BASE_COLOR),('Roughness',unreal.MaterialProperty.MP_ROUGHNESS),('Normal',unreal.MaterialProperty.MP_NORMAL)]:
        n=texture_node(m,maps[channel],channel);MAT.connect_material_property(n,'RGB' if channel!='Roughness' else 'R',prop)
    compile_material(m);return save(m)


def create_materials():
    maps=json.loads((PACK/'material_maps.json').read_text());result={}
    names=list(maps)+['M_Nibbler_BaseMouth','M_Nibbler_ObsidianCornea','M_Nibbler_AmberIris','M_Nibbler_OralCavity','M_Nibbler_TailUndercoat','M_Nibbler_MutationSkin_Baked','M_Nibbler_Strands']
    stamp={f:str(Path(f).stat().st_mtime_ns) for mapping in maps.values() for f in mapping.values()}
    stamp['material_revision']=4
    stamp_path=ROOT/'Saved/NibblerMaterialStamp.json'
    if stamp_path.exists() and json.loads(stamp_path.read_text())==stamp and all(LIB.does_asset_exist(DEST+'/Materials/'+n) for n in names):
        return {n:unreal.load_asset(DEST+'/Materials/'+n) for n in names}
    for name,mapping in maps.items():result[name]=pbr_material(name,mapping)
    result['M_Nibbler_BaseMouth']=constant_material('M_Nibbler_BaseMouth',(.28,.20,.12),.7)
    result['M_Nibbler_ObsidianCornea']=constant_material('M_Nibbler_ObsidianCornea',(.0014,.001,.0007),.065)
    result['M_Nibbler_AmberIris']=constant_material('M_Nibbler_AmberIris',(.008,.005,.002),.15)
    result['M_Nibbler_OralCavity']=constant_material('M_Nibbler_OralCavity',(.012,.0007,.0015),.38)
    result['M_Nibbler_TailUndercoat']=pbr_material('M_Nibbler_TailUndercoat',maps['M_Nibbler_BaseBody'])
    m=material('M_Nibbler_MutationSkin_Baked');factor=node(m,unreal.MaterialExpressionScalarParameter,parameter_name='Mutation',default_value=0)
    for channel,prop in [('BaseColor',unreal.MaterialProperty.MP_BASE_COLOR),('Roughness',unreal.MaterialProperty.MP_ROUGHNESS),('Normal',unreal.MaterialProperty.MP_NORMAL)]:
        a=texture_node(m,maps['M_Nibbler_BaseBody'][channel],channel);b=texture_node(m,maps['M_Nibbler_MutantBody'][channel],channel)
        mix=node(m,unreal.MaterialExpressionLinearInterpolate)
        output='R' if channel=='Roughness' else 'RGB'
        MAT.connect_material_expressions(a,output,mix,'A');MAT.connect_material_expressions(b,output,mix,'B');MAT.connect_material_expressions(factor,'',mix,'Alpha')
        MAT.connect_material_property(mix,'',prop)
    compile_material(m);result[m.get_name()]=save(m)
    m=material('M_Nibbler_Strands');m.set_editor_property('shading_model',unreal.MaterialShadingModel.MSM_HAIR);m.set_editor_property('two_sided',True)
    MAT.set_material_usage(m,unreal.MaterialUsage.MATUSAGE_HAIR_STRANDS)
    attrs=node(m,unreal.MaterialExpressionHairAttributes)
    if not MAT.connect_material_property(attrs,'BaseColor',unreal.MaterialProperty.MP_BASE_COLOR):raise RuntimeError('Hair colour output unavailable')
    MAT.connect_material_property(scalar(m,.66),'',unreal.MaterialProperty.MP_ROUGHNESS)
    MAT.connect_material_property(scalar(m,.12),'',unreal.MaterialProperty.MP_SPECULAR)
    compile_material(m);result[m.get_name()]=save(m)
    stamp_path.write_text(json.dumps(stamp))
    return result


def groom_import(path,name,animated=False):
    existing=unreal.load_asset(DEST+'/Grooms/'+name)
    cache=unreal.load_asset(DEST+'/Grooms/'+name+'_strands_cache') if animated else None
    asset_file=ROOT/'Content/NibblerV2/Grooms'/(name+'.uasset')
    cache_file=ROOT/'Content/NibblerV2/Grooms'/(name+'_strands_cache.uasset')
    if animated and cache_file.exists() and cache_file.stat().st_mtime<Path(path).stat().st_mtime:cache=None
    if existing and asset_file.exists() and asset_file.stat().st_mtime>=Path(path).stat().st_mtime and (not animated or cache):return existing,cache
    opts=unreal.GroomImportOptions();conv=unreal.GroomConversionSettings()
    conv.scale=unreal.Vector(100,-100,100);conv.rotation=unreal.Vector(0,0,0)
    opts.conversion_settings=conv
    assets=import_file(path,DEST+'/Grooms',name,opts,unreal.HairStrandsFactory())
    asset=next(a for a in assets if isinstance(a,unreal.GroomAsset))
    if animated and cache is None:
        cache_opts=unreal.GroomCacheImportOptions();settings=unreal.GroomCacheImportSettings()
        settings.set_editor_property('import_groom_cache',True);settings.set_editor_property('import_groom_asset',False);settings.set_editor_property('import_type',unreal.GroomCacheImportType.STRANDS)
        settings.set_editor_property('groom_asset',unreal.SoftObjectPath(asset.get_path_name()))
        settings.set_editor_property('override_conversion_settings',True);settings.set_editor_property('conversion_settings',conv)
        settings.set_editor_property('frame_start',0);settings.set_editor_property('frame_end',72);cache_opts.set_editor_property('import_settings',settings)
        assets=import_file(path,DEST+'/Grooms',name,cache_opts,unreal.HairStrandsFactory())
        cache=next((a for a in assets if isinstance(a,unreal.GroomCache)),None)
    return asset,cache


def main():
    manifest=json.loads((PACK/'export_manifest.json').read_text());materials=create_materials();report={'meshes':{},'animations':{},'grooms':{}}
    meshes={};animations={};forms={}
    for state in ['Base','Mutant','Transform']:
        entry=manifest['meshes'][state];name='SK_Nibbler_'+state
        mesh=unreal.load_asset(DEST+'/Meshes/'+name)
        mesh_file=ROOT/'Content/NibblerV2/Meshes'/(name+'.uasset')
        if not mesh or not mesh.get_editor_property('skeleton') or mesh_file.stat().st_mtime<(PACK/'Exports'/entry['fbx']).stat().st_mtime:mesh=next(a for a in import_file(PACK/'Exports'/entry['fbx'],DEST+'/Meshes',name,fbx_options(True),unreal.FbxFactory()) if isinstance(a,unreal.SkeletalMesh))
        if not mesh.get_editor_property('skeleton'):raise RuntimeError('Missing skeleton '+state)
        save(mesh.get_editor_property('skeleton'))
        mesh_materials=mesh.get_editor_property('materials')
        for i,slot in enumerate(mesh_materials):
            slotname=str(slot.material_slot_name)
            if slotname in materials:slot.material_interface=materials[slotname]
            else:unreal.log_warning('Unassigned material '+slotname)
        mesh.set_editor_property('materials',mesh_materials)
        save(mesh);meshes[state]=mesh;clips=[]
        for clip in manifest['clips'].get(state.lower(),[]):
            name='A_Nibbler_'+state+'_'+clip['name'];a=unreal.load_asset(DEST+'/Animations/'+name)
            clip_file=ROOT/'Content/NibblerV2/Animations'/(name+'.uasset')
            if not a or not clip_file.exists() or clip_file.stat().st_mtime<(PACK/'Exports'/clip['fbx']).stat().st_mtime:a=next(x for x in import_file(PACK/'Exports'/clip['fbx'],DEST+'/Animations',name,fbx_options(False,mesh.get_editor_property('skeleton')),unreal.FbxFactory()) if isinstance(x,unreal.AnimSequence))
            clips.append(a)
        if state=='Transform':
            name='A_Nibbler_Transformation';a=unreal.load_asset(DEST+'/Animations/'+name)
            if not a:a=next(x for x in import_file(PACK/'Exports'/(name+'.fbx'),DEST+'/Animations',name,fbx_options(False,mesh.get_editor_property('skeleton')),unreal.FbxFactory()) if isinstance(x,unreal.AnimSequence))
            samples=json.loads((PACK/'mutation_samples.json').read_text())
            curves=unreal.AnimationLibrary.get_animation_curve_names(a,unreal.RawCurveTrackTypes.RCT_FLOAT)
            for curve,values in samples['curves'].items():
                if curve in [str(x) for x in curves]:unreal.AnimationLibrary.remove_curve(a,curve)
                unreal.AnimationLibrary.add_curve(a,curve,unreal.RawCurveTrackTypes.RCT_FLOAT,False)
                unreal.AnimationLibrary.add_float_curve_keys(a,curve,samples['times'],values)
                unreal.AnimationLibrary.set_curve_meta_data_morph_target(mesh.get_editor_property('skeleton'),curve,True)
                if curve=='Mutation':unreal.AnimationLibrary.set_curve_meta_data_material(mesh.get_editor_property('skeleton'),curve,True)
            save(a);save(mesh.get_editor_property('skeleton'));clips.append(a)
        animations[state]=clips;report['meshes'][state]={'path':mesh.get_path_name(),'bounds':str(mesh.get_imported_bounds()),'materials':[str(x.material_slot_name) for x in mesh.get_editor_property('materials')]}
        report['animations'][state]=[a.get_path_name() for a in clips]
        form=unreal.NibblerFormAssets();form.mesh=mesh;form.animation=clips[0];grooms=[];bindings=[];caches=[];report['grooms'][state]=[]
        for item in manifest['grooms'][state]:
            name='GROOM_'+state+'_'+item['part'];asset,cache=groom_import(PACK/'Exports'/item['abc'],name,state=='Transform')
            rendering=asset.get_editor_property('hair_groups_rendering')
            slots=asset.get_editor_property('hair_groups_materials')
            if not slots:
                slot=unreal.HairGroupsMaterial();slot.set_editor_property('slot_name','Default');slots=[slot]
            for slot in slots:slot.set_editor_property('material',materials['M_Nibbler_Strands'])
            for group in rendering:
                geometry=group.get_editor_property('geometry_settings');geometry.set_editor_property('hair_width_override',False);geometry.set_editor_property('hair_width',.0055 if item['part']=='Body' else .007);geometry.set_editor_property('hair_root_scale',1.0);geometry.set_editor_property('hair_tip_scale',1.0);group.set_editor_property('geometry_settings',geometry)
            asset.set_editor_property('hair_groups_materials',slots);asset.set_editor_property('hair_groups_rendering',rendering)
            save(asset)
            binding=None
            if state!='Transform':
                binding_name='BIND_'+state+'_'+item['part']+'_'+str(int((PACK/'Exports'/item['abc']).stat().st_mtime));binding=unreal.load_asset(DEST+'/Grooms/'+binding_name)
                if not binding:binding=unreal.GroomLibrary.create_new_groom_binding_asset_with_path(DEST+'/Grooms/'+binding_name,asset,mesh,30,None,0)
                if not binding:raise RuntimeError('Binding failed '+name)
                save(binding)
            elif not cache:raise RuntimeError('Missing animated fur cache '+name)
            grooms.append(asset);bindings.append(binding);caches.append(cache)
            report['grooms'][state].append({'part':item['part'],'asset':asset.get_path_name(),'cache':cache.get_path_name() if cache else None,'binding':binding.get_path_name() if binding else None,'groups':len(asset.get_editor_property('hair_groups_info'))})
        form.grooms=grooms;form.bindings=bindings;form.caches=caches;forms[state]=form
    factory=unreal.BlueprintFactory();factory.set_editor_property('parent_class',unreal.NibblerReviewActor)
    bp=unreal.load_asset(DEST+'/BP_NibblerReview') or TOOLS.create_asset('BP_NibblerReview',DEST,unreal.Blueprint,factory)
    default=unreal.get_default_object(bp.generated_class());default.unmutated=forms['Base'];default.mutated=forms['Mutant'];default.mutating=forms['Transform']
    unreal.BlueprintEditorLibrary.compile_blueprint(bp);save(bp)
    create_review_map(bp)
    report['passed']=True;report['map']=DEST+'/NibblerReview';(ROOT/'Saved/NibblerImportReport.json').write_text(json.dumps(report,indent=2))
    unreal.log('NIBBLER_REFINED_IMPORT_COMPLETE')


def create_review_map(bp):
    levels=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem);actors=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if LIB.does_asset_exist(DEST+'/NibblerReview'):
        if not levels.load_level(DEST+'/NibblerReview'):raise RuntimeError('Could not load review map')
        default=unreal.get_default_object(bp.generated_class())
        for a in actors.get_all_level_actors():
            if isinstance(a,unreal.NibblerReviewActor):
                a.unmutated=default.unmutated;a.mutating=default.mutating;a.mutated=default.mutated;a.apply_preview()
        if not levels.save_current_level():raise RuntimeError('Could not save review map')
        return
    if not levels.new_level(DEST+'/NibblerReview'):raise RuntimeError('Could not create review map')
    def spawn(kind,location,label,rotation=None):
        a=actors.spawn_actor_from_class(kind,unreal.Vector(*location),rotation or unreal.Rotator());a.set_actor_label(label);return a
    floor=spawn(unreal.StaticMeshActor,(0,0,-2),'Charcoal studio floor');floor.static_mesh_component.set_static_mesh(unreal.load_asset('/Engine/BasicShapes/Cube'));floor.set_actor_scale3d(unreal.Vector(30,30,.04))
    floor.static_mesh_component.set_material(0,constant_material('M_ReviewFloor',(.012,.015,.018),.8))
    for state,pos,form in [('Base',(0,-170,0),unreal.NibblerForm.UNMUTATED),('Transform',(0,0,0),unreal.NibblerForm.MUTATING),('Mutant',(0,220,0),unreal.NibblerForm.MUTATED)]:
        a=spawn(bp.generated_class(),pos,'Nibbler '+state);a.preview_form=form;a.preview_time=1.5 if state=='Transform' else 0;a.apply_preview()
        if state=='Transform':a.loop_mutation_preview=True
    key=spawn(unreal.DirectionalLight,(100,-300,300),'Soft key',unreal.Rotator(-35,-30,0));key.get_component_by_class(unreal.DirectionalLightComponent).set_intensity(3.0)
    fill=spawn(unreal.SkyLight,(0,0,300),'Neutral fill');fill.get_component_by_class(unreal.SkyLightComponent).set_intensity(.6)
    for label,pos,intensity,color in [('Rim',(-200,100,250),6000,(.7,.8,1)),('Face',(250,-200,170),4000,(1,.85,.72))]:
        a=spawn(unreal.RectLight,pos,label);a.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(unreal.Vector(*pos),unreal.Vector(0,0,60)),False)
        c=a.get_component_by_class(unreal.RectLightComponent);c.set_intensity(intensity);c.set_light_color(unreal.LinearColor(*color,1));c.set_source_width(200);c.set_source_height(200)
    spawn(unreal.PlayerStart,(350,-500,150),'Review start',unreal.Rotator(0,140,0))
    if not levels.save_current_level():raise RuntimeError('Could not save review map')

if __name__=='__main__':main()
