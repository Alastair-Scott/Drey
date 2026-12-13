"""Render inspection views in the editor. Never save the inspection camera."""
from pathlib import Path
import time
import runpy
import traceback
import unreal as ue

out = Path(__file__).resolve().parents[2]/'Saved/Blackpine'
ue.EditorPythonScripting.set_keep_python_script_alive(True)
check = runpy.run_path(str(Path(__file__).with_name('check.py')))['check']
actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
camera = actors.spawn_actor_from_class(ue.CameraActor,ue.Vector(0,0,200))
camera.get_component_by_class(ue.CameraComponent).set_field_of_view(86)
views = [
    ('Hollow',(0,0,2),(16,-3,2)),
    ('Creek',(94,45,-3),(128,52,-4)),
    ('Mill',(271,-27,10),(300,-48,12)),
    ('Climb',(495,-142,37),(521,-162,40)),
    ('Lab',(531,-162,38),(543,-161,38)),
    ('Exit',(548,-161,38),(550,-151,39)),
    ('Freight',(619,35,10),(625,65,10)),
    ('Ridge',(151,-129,22),(168,-134,22)),
]
start = time.monotonic()
ready = start+6
task = None


def tick(_):
    global ready,task
    try:
        now = time.monotonic()
        if now-start>240:
            raise TimeoutError()
        if now<ready:
            return
        if not views:
            check()
            ue.log('BLACKPINE_OK rendered views')
            ue.unregister_slate_post_tick_callback(handle)
            ue.SystemLibrary.quit_editor()
            return
        name,eye,target = views[0]
        path = out/(name+'View.png')
        if task is None:
            p,q = (ue.Vector(*(k*100 for k in xyz)) for xyz in (eye,target))
            camera.set_actor_location(p,False,False)
            camera.set_actor_rotation(ue.MathLibrary.find_look_at_rotation(p,q),False)
            task = ue.AutomationLibrary.take_high_res_screenshot(1152,648,str(path),camera=camera,delay=1.0)
        elif task.is_task_done():
            if not path.exists():
                raise RuntimeError(name)
            views.pop(0)
            task = None
            ready = now+.35
    except Exception:
        ue.log_error(traceback.format_exc())
        ue.unregister_slate_post_tick_callback(handle)
        ue.SystemLibrary.quit_editor()


handle = ue.register_slate_post_tick_callback(tick)


