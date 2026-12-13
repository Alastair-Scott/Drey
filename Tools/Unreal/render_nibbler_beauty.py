"""Render accumulated UE stills of the actual creature assets through Movie Render Queue."""
from pathlib import Path
import json,traceback
import unreal
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'Assets/Creatures/NibblerV2/Previews/EngineBeauty';OUT.mkdir(exist_ok=True)
ASSET='/Game/NibblerV2/Beauty'
LIB=unreal.EditorAssetLibrary
levels=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem);actors=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
queue_subsystem=unreal.get_editor_subsystem(unreal.MoviePipelineQueueSubsystem)
queue=queue_subsystem.get_queue();queue.delete_all_jobs()
tools=unreal.AssetToolsHelpers.get_asset_tools()
report=[]
error_file=ROOT/'Saved/NibblerBeautyError.txt'
if error_file.exists():error_file.unlink()

def prop(obj,**values):
    for name,value in values.items():obj.set_editor_property(name,value)


def build_shot(label,time,form):
    map_name='MAP_'+label;map_path=ASSET+'/'+map_name
    membrane=unreal.load_asset('/Game/NibblerV2/Materials/M_Nibbler_WetTissue_PBR')
    if membrane and not membrane.get_editor_property('two_sided'):
        membrane.set_editor_property('two_sided',True);unreal.MaterialEditingLibrary.recompile_material(membrane);LIB.save_loaded_asset(membrane,False)
    existing_map=LIB.does_asset_exist(map_path)
    levels.load_level(map_path if existing_map else '/Game/NibblerV2/NibblerReview')
    world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    creatures=[a for a in actors.get_all_level_actors() if isinstance(a,unreal.NibblerReviewActor)]
    actor=next(a for a in creatures if a.get_actor_label()=='Nibbler '+('Transform' if label.startswith('Mutation') else 'Mutant' if label.startswith('Mutant') else 'Base' if label.startswith('Base') else label))
    default=unreal.get_default_object(unreal.load_asset('/Game/NibblerV2/BP_NibblerReview').generated_class())
    for a in creatures:
        if a!=actor:
            actors.destroy_actor(a)
            continue
        a.unmutated=default.unmutated;a.mutating=default.mutating;a.mutated=default.mutated
        a.set_actor_hidden_in_game(False);a.freeze_preview=True;a.loop_mutation_preview=False;a.reference_pose_preview=not label.startswith('Mutation')
    for a in actors.get_all_level_actors():
        if isinstance(a,(unreal.TextRenderActor,unreal.SkeletalMeshActor)):a.set_actor_hidden_in_game(True)
        if isinstance(a,unreal.CameraActor):actors.destroy_actor(a)
        if isinstance(a,unreal.DirectionalLight):a.get_component_by_class(unreal.DirectionalLightComponent).set_intensity(1)
        if isinstance(a,unreal.RectLight):actors.destroy_actor(a)
        if isinstance(a,unreal.SkyLight):
            c=a.get_component_by_class(unreal.SkyLightComponent)
            cube=unreal.load_asset('/Engine/MapTemplates/Sky/DaylightAmbientCubemap')
            if cube:prop(c,source_type=unreal.SkyLightSourceType.SLS_SPECIFIED_CUBEMAP,cubemap=cube,lower_hemisphere_is_black=False)
            c.set_intensity(.8)
    actor.preview_form=form;actor.preview_time=time;actor.apply_preview()
    location=actor.get_actor_location();small=label.startswith('Base');center=location+unreal.Vector(0,0,30 if small else 78)
    camera=actors.spawn_actor_from_class(unreal.CameraActor,unreal.Vector(0,0,0),unreal.Rotator())
    camera.set_actor_label('Nibbler beauty camera');component=camera.get_component_by_class(unreal.CameraComponent)
    component.set_field_of_view(30);component.set_aspect_ratio(1600/1300)
    direction=unreal.Vector(3.5,2.6,.7).normal();camera_location=center+direction*(190 if small else 500)
    camera.set_actor_location(camera_location,False,False);camera.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(camera_location,center),False)
    settings=component.get_editor_property('post_process_settings')
    prop(settings,override_auto_exposure_method=True,auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL,
         override_auto_exposure_apply_physical_camera_exposure=True,auto_exposure_apply_physical_camera_exposure=False,
         override_auto_exposure_bias=True,auto_exposure_bias=-5,override_motion_blur_amount=True,motion_blur_amount=0)
    prop(component,post_process_settings=settings,post_process_blend_weight=1)
    for name,offset,intensity,color in [('Key',(180,140,240),6000,(1,.90,.80)),('Fill',(-180,100,100),3000,(.70,.80,1)),('Rim',(0,-220,220),7000,(.80,.87,1)),('Bounce',(160,180,5),1200,(1,.94,.85))]:
        pos=location+unreal.Vector(*offset);light=actors.spawn_actor_from_class(unreal.RectLight,pos,unreal.MathLibrary.find_look_at_rotation(pos,center))
        light.set_actor_label('Beauty '+name);c=light.get_component_by_class(unreal.RectLightComponent)
        prop(c,intensity_units=unreal.LightUnits.LUMENS,cast_deep_shadow=True)
        c.set_intensity(intensity);c.set_source_width(150);c.set_source_height(150);c.set_light_color(unreal.LinearColor(*color,1))
    saved=levels.save_current_level() if existing_map else unreal.EditorLoadingAndSavingUtils.save_map(world,map_path)
    if not saved:raise RuntimeError('Could not save '+map_path)
    levels.load_level(map_path)
    camera=next(a for a in actors.get_all_level_actors() if isinstance(a,unreal.CameraActor) and a.get_actor_label()=='Nibbler beauty camera')
    seq_name='LS_'+label;seq_path=ASSET+'/'+seq_name
    sequence=unreal.load_asset(seq_path)
    if sequence:
        for track in sequence.get_tracks():sequence.remove_track(track)
        for binding in sequence.get_bindings():binding.remove()
    else:sequence=tools.create_asset(seq_name,ASSET,unreal.LevelSequence,unreal.LevelSequenceFactoryNew())
    sequence.set_display_rate(unreal.FrameRate(24,1));sequence.set_playback_start(0);sequence.set_playback_end(1)
    binding=sequence.add_possessable(camera);track=sequence.add_track(unreal.MovieSceneCameraCutTrack);section=track.add_section();section.set_range(-1,1)
    binding_id=unreal.MovieSceneObjectBindingID();binding_id.set_editor_property('guid',binding.get_id());section.set_editor_property('camera_binding_id',binding_id)
    LIB.save_loaded_asset(sequence,False)
    job=queue.allocate_new_job(unreal.MoviePipelineExecutorJob);job.job_name=label;job.map=unreal.SoftObjectPath(map_path+'.'+map_name);job.sequence=unreal.SoftObjectPath(seq_path+'.'+seq_name)
    config=job.get_configuration();output=config.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting)
    prop(output,output_directory=unreal.DirectoryPath(str(OUT)),file_name_format='UE-Beauty-'+label+'.{frame_number}',output_resolution=unreal.IntPoint(1600,1300),flush_disk_writes_per_shot=True)
    config.find_or_add_setting_by_class(unreal.MoviePipelineDeferredPassBase)
    config.find_or_add_setting_by_class(unreal.MoviePipelineImageSequenceOutput_PNG)
    aa=config.find_or_add_setting_by_class(unreal.MoviePipelineAntiAliasingSetting)
    prop(aa,spatial_sample_count=64,temporal_sample_count=1,override_anti_aliasing=True,anti_aliasing_method=unreal.AntiAliasingMethod.AAM_NONE,engine_warm_up_count=32,render_warm_up_count=16)
    console=config.find_or_add_setting_by_class(unreal.MoviePipelineConsoleVariableSetting)
    for name,value in {'r.HairStrands.Visibility.MSAA.SamplePerPixel':8,'r.MotionBlurQuality':0,'r.Streaming.PoolSize':3000,'r.HairStrands.SkyLighting.IntegrationType':1}.items():console.add_or_update_console_variable(name,value)
    report.append({'state':label,'seconds':time,'map':map_path,'sequence':seq_path,'spatial_samples':64})


def finished(executor,success):
    (ROOT/'Saved/NibblerBeautyReport.json').write_text(json.dumps({'pipeline_success':success,'image_validation':'pending','shots':report},indent=2))
    global shutdown_ticks,shutdown_handle
    shutdown_ticks=0
    shutdown_handle=unreal.register_slate_post_tick_callback(close_after_pie)


def close_after_pie(delta):
    global shutdown_ticks
    shutdown_ticks+=1
    if shutdown_ticks>=30:
        unreal.unregister_slate_post_tick_callback(shutdown_handle)
        unreal.SystemLibrary.quit_editor()


def main():
    try:
        build_shot('Base',0,unreal.NibblerForm.UNMUTATED)
        build_shot('MutationOnset',.9,unreal.NibblerForm.MUTATING)
        build_shot('MutationMiddle',1.5,unreal.NibblerForm.MUTATING)
        build_shot('MutationEnd',3,unreal.NibblerForm.MUTATING)
        build_shot('Mutant',0,unreal.NibblerForm.MUTATED)
        executor=unreal.MoviePipelinePIEExecutor(queue_subsystem)
        executor.on_executor_finished_delegate.add_callable_unique(finished)
        queue_subsystem.render_queue_with_executor_instance(executor)
    except Exception:
        (ROOT/'Saved/NibblerBeautyError.txt').write_text(traceback.format_exc());unreal.SystemLibrary.quit_editor()

if __name__=='__main__':main()
