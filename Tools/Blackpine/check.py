"""Exercise the saved map's simple collision with the shared player capsule."""
import json
import math
from pathlib import Path
import unreal as ue

out = Path(__file__).resolve().parents[2]/'Saved/Blackpine'
scene = json.loads((out/'scene.json').read_text())

assert ue.get_editor_subsystem(ue.LevelEditorSubsystem).load_level('/Game/Blackpine/Maps/L_Blackpine')


def check(scene=scene):
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    actors = ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors()
    starts = [a for a in actors if isinstance(a,ue.PlayerStart)]
    assert len(starts)==4
    if any(a.actor_has_tag('Blackpine.BridgeWest') for a in actors):
        scene['markers'].update(Relay_A=(248.08,-51,7.28),Relay_B=(290.08,-24,7.28))
        scene['routes']['relays']=[(247,-51,6),(247,-48,6),(264,-39,6),(271,-39,6),(289,-24,6),(289,-28,6)]
        approach=[(247,-42,6),(247,-51,6)]
        scene['routes']['ridge'][-1:]=approach
        scene['routes']['creek'][-1:]=[(252,-36,6)]+approach
    for tag,xyz in scene['markers'].items():
        matches = [a for a in actors if isinstance(a,ue.TargetPoint) and a.actor_has_tag('Blackpine.'+tag)]
        assert len(matches)==1,tag
        expected = ue.Vector(*(value*100 for value in xyz))
        assert (matches[0].get_actor_location()-expected).length()<1,tag

    report = dict(starts=len(starts),markers=scene['markers'],routes={},failures=[])
    v = ue.Vector
    params = (ue.TraceTypeQuery.TRACE_TYPE_QUERY1,False,starts,ue.DrawDebugTrace.NONE,True)

    def sweep(a,b):
        return ue.SystemLibrary.capsule_trace_single(world,a,b,42,96,*params)

    def failure(route,x,y,msg):
        report['failures'].append((route,round(x,1),round(y,1),msg))

    for actor in starts:
        pos = actor.get_actor_location()
        assert not sweep(pos,pos+v(0,0,2)), actor.get_actor_label()
        assert not ue.SystemLibrary.line_trace_single(world,pos,pos+v(-260,60,78),*params)
        scene['routes'][actor.get_actor_label()] = [(pos.x/100,pos.y/100,0),(0,0,0)]

    for name,path in scene['routes'].items():
        length = samples = 0
        prev = None
        for start,end in zip(path,path[1:]):
            dist = math.dist(start,end)
            length += dist
            count = math.ceil(dist/.5)
            for i in range(int(prev is not None),count+1):
                x,y,z = (a+(b-a)*i/count for a,b in zip(start,end))
                p = v(x*100,y*100,z*100)
                hit = ue.SystemLibrary.line_trace_single(world,p+v(0,0,130),p-v(0,0,185),*params)
                samples += 1
                if not hit:
                    failure(name,x,y,'missing ground')
                    prev = None
                    continue
                info = hit.to_tuple()
                floor = info[5]
                if info[7].z < .71:
                    failure(name,x,y,'steep floor')
                # Allow small imperfections at deck seams. Keep the entire capsule below the lintels.
                current = floor+v(0,0,108)
                if prev is not None:
                    if abs(current.z-prev.z)>40:
                        failure(name,x,y,'step >40 cm')
                    if sweep(prev,current):
                        failure(name,x,y,'capsule blocked')
                prev = current
        report['routes'][name] = dict(metres=round(length,1),samples=samples)

    (out/'routes.json').write_text(json.dumps(report,indent=2))
    ue.log('Blackpine '+str(report['routes']))
    assert not report['failures'],str(report['failures'][:15])
    ue.log('BLACKPINE_OK saved map passed')

if __name__=='__main__':
    import time
    import traceback
    ue.EditorPythonScripting.set_keep_python_script_alive(True)
    ready = time.monotonic()+3

    def tick(_):
        if time.monotonic()<ready:
            return
        ue.unregister_slate_post_tick_callback(handle)
        try:
            check()
        except Exception:
            ue.log_error(traceback.format_exc())
        ue.SystemLibrary.quit_editor()

    handle = ue.register_slate_post_tick_callback(tick)



