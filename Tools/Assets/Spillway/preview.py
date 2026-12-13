"""Temporary surrogate weir in the isolated editor. Never open or save the game level."""
import traceback,time
import unreal as ue

V,C=ue.Vector,ue.LinearColor
actors=ue.get_editor_subsystem(ue.EditorActorSubsystem)
def spawn(cls,label,pos,yaw=0):
    a=actors.spawn_actor_from_class(cls,pos,ue.Rotator(yaw=yaw))
    a.set_actor_label(label)
    return a


def at(x,y,z):
    return V(x*100,y*100,z*100+4000)


originals=set(actors.get_all_level_actors())
for actor in originals:
    actor.set_is_temporarily_hidden_in_editor(True)
kit['dress'](actors,spawn,ue.load_asset)
report={}
kit['verify'](actors.get_all_level_actors(),report)
log('Dress and verify',report)
for actor in set(actors.get_all_level_actors())-originals:
    actor.set_actor_location(actor.get_actor_location()+V(0,0,4000),False,True)
def box(x,y,z,w,d,h,surface):
    a=spawn(ue.StaticMeshActor,'Test',at(x,y,z))
    a.static_mesh_component.set_static_mesh(ue.load_asset('/Engine/BasicShapes/Cube'))
    a.static_mesh_component.set_material(0,ue.load_asset(surface))
    a.set_actor_scale3d(V(w,d,h))


steel='/Game/Blackpine/Falls/M_Weirs'
for x in (300,306,312,318,324,330):
    box(x,-49,1.5,1.74,14,17,steel)
box(315,-30,-4.66,38,36,1,'/Game/Blackpine/Wilds/M_BlackpineCurrent')
box(315,-57,8,60,2,26,steel)
post=spawn(ue.PostProcessVolume,'Night',at(315,-37,2))
settings=post.get_editor_property('settings')
props(settings,override_auto_exposure_method=True,auto_exposure_method=ue.AutoExposureMethod.AEM_MANUAL,
      override_auto_exposure_apply_physical_camera_exposure=True,auto_exposure_apply_physical_camera_exposure=False,
      override_auto_exposure_bias=True,auto_exposure_bias=-.75)
props(post,unbound=True,settings=settings)
sun=spawn(ue.DirectionalLight,'Moon',at(315,-34,20))
sun.set_actor_rotation(ue.Rotator(pitch=-32,yaw=-144),False)
key=sun.get_component_by_class(ue.DirectionalLightComponent)
key.set_mobility(ue.ComponentMobility.MOVABLE)
key.set_light_color(C(.27,.59,1,1))
key.set_intensity(.45)
for x in (305,325):
    bulb=spawn(ue.PointLight,'Lamp',at(x,-40.65,8.2)).get_component_by_class(ue.PointLightComponent)
    bulb.set_mobility(ue.ComponentMobility.MOVABLE)
    bulb.set_cast_shadows(False)
    props(bulb,intensity_units=ue.LightUnits.CANDELAS,source_radius=95.,specular_scale=.13)
    bulb.set_light_color(C(1,.21,.046,1))
    bulb.set_attenuation_radius(1100)
    bulb.set_intensity(35)
actors.select_nothing()
camera=spawn(ue.CameraActor,'Review',at(312,-30,9))
camera.get_component_by_class(ue.CameraComponent).set_field_of_view(84)
views=[kit['views'][0],('Second',*kit['views'][0][1:]),*kit['views'][1:],
       ('Overall',(315,-22,6.5),(315,-42,2.9))]
task=None
start=time.monotonic()
ready=start+4
def tick(_):
    global task,ready
    try:
        if time.monotonic()<ready:
            return
        if time.monotonic()-start>170:
            raise TimeoutError()
        if not views:
            log('DONE View')
            ue.unregister_slate_post_tick_callback(handle)
            ue.SystemLibrary.quit_editor()
            return
        name,eye,target=views[0]
        path=work/(name+'.png')
        if not task:
            camera.set_actor_location(at(*eye),False,False)
            camera.set_actor_rotation(ue.MathLibrary.find_look_at_rotation(at(*eye),at(*target)),False)
            task=ue.AutomationLibrary.take_high_res_screenshot(1280,720,str(path),camera=camera,delay=1.2)
        elif task.is_task_done():
            assert path.exists()
            log('View',name)
            views.pop(0)
            task=None
            ready=time.monotonic()+.35
    except Exception:
        ue.log_error(traceback.format_exc())
        ue.unregister_slate_post_tick_callback(handle)
        ue.SystemLibrary.quit_editor()


ue.EditorPythonScripting.set_keep_python_script_alive(True)
handle=ue.register_slate_post_tick_callback(tick)
