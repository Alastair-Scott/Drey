"""Capture actual UE renders after shader, groom and texture resources settle."""
from pathlib import Path
import json,time,traceback
import unreal
unreal.EditorPythonScripting.set_keep_python_script_alive(True)
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'Assets/Creatures/NibblerV2/Previews'
levels=unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors=unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
levels.load_level('/Game/NibblerV2/NibblerReview')
world=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
creatures=[a for a in actors.get_all_level_actors() if isinstance(a,unreal.NibblerReviewActor)]
for a in creatures:a.loop_mutation_preview=False
camera=actors.spawn_actor_from_class(unreal.CameraActor,unreal.Vector(200,200,100),unreal.Rotator())
camera.set_actor_label('Nibbler capture camera')
camera.get_component_by_class(unreal.CameraComponent).set_field_of_view(30)
cam_component=camera.get_component_by_class(unreal.CameraComponent)
cam_component.set_aspect_ratio(1600/1300)
settings=cam_component.get_editor_property('post_process_settings')
for name,value in {'override_auto_exposure_method':True,'auto_exposure_method':unreal.AutoExposureMethod.AEM_MANUAL,'override_auto_exposure_apply_physical_camera_exposure':True,'auto_exposure_apply_physical_camera_exposure':False,'override_auto_exposure_bias':True,'auto_exposure_bias':-6}.items():settings.set_editor_property(name,value)
cam_component.set_editor_property('post_process_settings',settings)
cam_component.set_editor_property('post_process_blend_weight',1)
for cmd in ['r.Streaming.PoolSize 3000','r.HairStrands.Strands 1','r.HairStrands.Cards 0','r.ScreenPercentage 100','r.MotionBlurQuality 0','r.AntiAliasingMethod 2','r.TemporalAA.Upsampling 0','r.HairStrands.Visibility.MSAA.SamplePerPixel 8','r.HighResScreenshotDelay 64']:
 unreal.SystemLibrary.execute_console_command(world,cmd)
state={'index':0,'started':time.monotonic(),'prepared':False,'task':None,'ready':0,'report':[]}
shots=[('Base',0),('Transform',0),('Transform',1.5),('Transform',3),('Mutant',0)]

def tick(delta):
 try:
  now=time.monotonic()
  if now-state['started']>900:raise RuntimeError('Capture timed out')
  if state['index']>=len(shots):
   (ROOT/'Saved/NibblerRenderReport.json').write_text(json.dumps(state['report'],indent=2))
   unreal.EditorAssetLibrary.save_directory('/Game/NibblerV2',only_if_is_dirty=True,recursive=True)
   unreal.unregister_slate_post_tick_callback(handle);unreal.SystemLibrary.quit_editor();return
  label,position=shots[state['index']]
  if not state['prepared']:
   actor=next(a for a in creatures if a.get_actor_label()=='Nibbler '+label)
   for a in creatures:
    hidden=a!=actor;a.set_is_temporarily_hidden_in_editor(hidden);a.set_actor_hidden_in_game(hidden)
   actor.apply_preview();actor.set_review_time(position)
   origin,extent=actor.get_actor_bounds(False)
   direction=unreal.Vector(3.5,2.6,.85);direction=direction.normal()
   cam_pos=origin+direction*(extent.length()*4.5)
   camera.set_actor_location(cam_pos,False,False);camera.set_actor_rotation(unreal.MathLibrary.find_look_at_rotation(cam_pos,origin),False)
   state['prepared']=True;state['ready']=now+12
   state['current']={'state':label,'seconds':position,'origin':str(origin),'extent':str(extent),'head':str(actor.creature.get_socket_location('head')),'mutation_curve':actor.creature.get_anim_instance().get_curve_value('Mutation') if actor.creature.get_anim_instance() else None,'mutation_morph':actor.creature.get_morph_target('Mutation')}
   unreal.log('NIBBLER_CAPTURE_PREPARED '+str(state['current']))
  elif state['task'] is None and now>=state['ready']:
   file=OUT/('UE-'+label+'-'+str(position).replace('.','_')+'.png')
   state['task']=unreal.AutomationLibrary.take_high_res_screenshot(1600,1300,str(file),camera=camera,delay=2.0)
   state['current']['file']=str(file)
  elif state['task'] is not None and state['task'].is_task_done():
   if not Path(state['current']['file']).exists():raise RuntimeError('Screenshot missing')
   state['report'].append(state['current']);state['index']+=1;state['prepared']=False;state['task']=None
 except Exception:
  (ROOT/'Saved/NibblerCaptureError.txt').write_text(traceback.format_exc())
  unreal.unregister_slate_post_tick_callback(handle);unreal.SystemLibrary.quit_editor()

handle=unreal.register_slate_post_tick_callback(tick)
unreal.log('NIBBLER_CAPTURE_REGISTERED')
