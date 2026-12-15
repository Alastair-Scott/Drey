"""Assemble the mission in the Drey project using the UE Python commandlet."""
from pathlib import Path
import json
import unreal as ue

OUT = Path(__file__).resolve().parents[2] / 'Saved/Blackpine'
DEST = '/Game/Blackpine'
MAP = DEST + '/Maps/L_Blackpine'
tools = ue.AssetToolsHelpers.get_asset_tools()
assets = ue.EditorAssetLibrary
levels = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
mat = ue.MaterialEditingLibrary


def set_props(obj, **props):
    for key, value in props.items():
        obj.set_editor_property(key, value)


def import_mesh(name, source=OUT, dest=DEST+'/Meshes', visual=False, *, nanite=True):
    options = ue.FbxImportUI()
    set_props(options, automated_import_should_detect_type=False, import_as_skeletal=False,
              import_mesh=True, import_animations=False, import_materials=False,
              import_textures=False, mesh_type_to_import=ue.FBXImportType.FBXIT_STATIC_MESH)
    data = options.get_editor_property('static_mesh_import_data')
    set_props(data, combine_meshes=True, convert_scene=True, convert_scene_unit=True,
              generate_lightmap_u_vs=False, auto_generate_collision=False,
              normal_import_method=ue.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS,
              vertex_color_import_option=ue.VertexColorImportOption.REPLACE)
    if visual:
        set_props(data,build_nanite=nanite and name not in ('SM_Runs','SM_TrailFurniture'))
    task = ue.AssetImportTask()
    set_props(task, filename=str(source / (name+'.fbx')), destination_path=dest,
              destination_name=name, automated=True, replace_existing=True, replace_existing_settings=True, save=False,
              options=options, factory=ue.FbxFactory())
    tools.import_asset_tasks([task])
    mesh = ue.load_asset(task.imported_object_paths[0])
    if visual:
        return mesh
    set_props(mesh.get_editor_property('body_setup'),
              collision_trace_flag=ue.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    ue.get_editor_subsystem(ue.StaticMeshEditorSubsystem).enable_section_collision(mesh,True,0,0)
    ue.log(f'Blackpine {name}: {mesh.get_bounds()}')
    return mesh


def surface(glow):
    name = 'M_Signal' if glow else 'M_Valley'
    path = DEST+'/Materials'
    material = (assets.load_asset(path+'/'+name) if assets.does_asset_exist(path+'/'+name)
                else tools.create_asset(name, path, ue.Material, ue.MaterialFactoryNew()))
    mat.delete_all_material_expressions(material)
    set_props(material, two_sided=True)
    rgb = mat.create_material_expression(material,ue.MaterialExpressionVertexColor,-550,0)
    mat.connect_material_property(rgb,'',ue.MaterialProperty.MP_BASE_COLOR)
    if glow:
        amp = mat.create_material_expression(material,ue.MaterialExpressionMultiply,-280,150)
        set_props(amp,const_b=3.0)
        mat.connect_material_expressions(rgb,'',amp,'A')
        mat.connect_material_property(amp,'',ue.MaterialProperty.MP_EMISSIVE_COLOR)
    else:
        rough = mat.create_material_expression(material,ue.MaterialExpressionConstant,-240,300)
        set_props(rough,r=.74)
        mat.connect_material_property(rough,'',ue.MaterialProperty.MP_ROUGHNESS)
    # The rendering editor compiles the saved graph on first load.
    assert assets.save_loaded_asset(material,only_if_is_dirty=False)
    return material


def at(x,y,z):
    return ue.Vector(x*100,y*100,z*100)


def spawn(kind,label,xyz=(0,0,0),yaw=0,pitch=0,folder='Valley'):
    actor = actors.spawn_actor_from_class(kind,at(*xyz),ue.Rotator(roll=0,pitch=pitch,yaw=yaw))
    actor.set_actor_label(label,False)
    actor.set_folder_path('Blackpine/'+folder)
    actor.tags = ['BlackpineGenerated']
    return actor


def lighting():
    sun = spawn(ue.DirectionalLight,'First light',(0,0,54),142,-29)
    key = sun.get_component_by_class(ue.DirectionalLightComponent)
    key.set_mobility(ue.ComponentMobility.MOVABLE)
    key.set_intensity(7.5)
    key.set_light_color(ue.LinearColor(1,.806,.612,1))
    set_props(key,atmosphere_sun_light=True,dynamic_shadow_distance_movable_light=16000)
    spawn(ue.SkyAtmosphere,'Morning sky')
    sky = spawn(ue.SkyLight,'Cloud fill',(0,0,40)).get_component_by_class(ue.SkyLightComponent)
    sky.set_mobility(ue.ComponentMobility.MOVABLE)
    sky.set_intensity(6.5)
    fog = spawn(ue.ExponentialHeightFog,'Inversion',(0,0,3)).get_component_by_class(ue.ExponentialHeightFogComponent)
    set_props(fog,fog_density=.065,fog_height_falloff=.56,start_distance=650,
              fog_inscattering_luminance=ue.LinearColor(.245,.35,.46,1))
    post = spawn(ue.PostProcessVolume,'Exposure')
    set_props(post,unbound=True)
    settings = post.get_editor_property('settings')
    set_props(settings,override_auto_exposure_method=True,auto_exposure_method=ue.AutoExposureMethod.AEM_MANUAL,
              override_auto_exposure_apply_physical_camera_exposure=True,
              auto_exposure_apply_physical_camera_exposure=False,
              override_auto_exposure_bias=True,auto_exposure_bias=.6)
    set_props(post,settings=settings)


def assemble():
    scene = json.loads((OUT/'scene.json').read_text())
    if assets.does_asset_exist(MAP):
        assert levels.load_level(MAP)
        old = [a for a in actors.get_all_level_actors() if a.actor_has_tag('BlackpineGenerated')]
        if old:
            assert actors.destroy_actors(old)
    else:
        assert levels.new_level(MAP)
    lighting()
    materials = [surface(False),surface(True)]
    for item in scene['meshes']:
        name = item['name']
        mesh = import_mesh(name)
        mesh.set_material(0,materials[item['glow']])
        assert assets.save_loaded_asset(mesh,only_if_is_dirty=False)
        if name == 'SM_BlackFir':
            fir = mesh
            continue
        actor = spawn(ue.StaticMeshActor,name[3:])
        component = actor.static_mesh_component
        component.set_static_mesh(mesh)
        if not item['collision']:
            component.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)
            component.set_cast_shadow(False)
    for idx,(x,y,z,c,power,radius) in enumerate(scene['lights']):
        lamp = spawn(ue.PointLight,f'Lamp_{idx:02}',(x,y,z),folder='Lighting')
        bulb = lamp.get_component_by_class(ue.PointLightComponent)
        bulb.set_mobility(ue.ComponentMobility.MOVABLE)
        bulb.set_intensity(power*.016)
        bulb.set_light_color(ue.LinearColor(*c,1))
        bulb.set_attenuation_radius(radius*100)
        bulb.set_cast_shadows(False)
    for x,y,z,yaw,text,size in scene['signs']:
        sign = spawn(ue.TextRenderActor,'Sign '+text,(x,y,z),yaw,folder='Wayfinding')
        face = sign.get_component_by_class(ue.TextRenderComponent)
        face.set_horizontal_alignment(ue.HorizTextAligment.EHTA_CENTER)
        face.set_vertical_alignment(ue.VerticalTextAligment.EVRTA_TEXT_CENTER)
        face.set_text(ue.Text(text))
        face.set_world_size(size*100)
    for key,pos in scene['markers'].items():
        actor = spawn(ue.TargetPoint,'BP_'+key,pos,folder='Objectives')
        actor.tags = ['BlackpineGenerated','Blackpine.'+key]
    for i,pos in enumerate(scene['starts'],1):
        spawn(ue.PlayerStart,f'PodHollow_Start_{i}',pos,folder='Pod Hollow')
    for i,(x,y,z,s,yaw) in enumerate(scene['trees']):
        tree = spawn(ue.StaticMeshActor,f'Fir_{i:04}',(x,y,z),yaw,folder='Forest')
        tree.static_mesh_component.set_static_mesh(fir)
        tree.set_actor_scale3d(ue.Vector(s,s,s))
    actors.select_nothing()
    assert levels.save_current_level()
    ue.log('BLACKPINE_OK saved '+MAP)


if __name__ == '__main__':
    assemble()





