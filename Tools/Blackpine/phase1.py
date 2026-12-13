"""Dress and validate the existing Blackpine level. Never reimport source meshes."""
import json
import math
import os
from pathlib import Path
import random
import runpy
import time
import traceback

import unreal as ue

root = Path(__file__).resolve().parents[2]
phase = int(os.environ.get('DREY_BLACKPINE_PHASE','1'))
out = root/f'Saved/Blackpine/Phase{phase}'
if phase >= 2:
    extension = runpy.run_path(str(Path(__file__).with_name('phase2.py')))
if phase >= 3:
    night = runpy.run_path(str(Path(__file__).with_name('night.py')))
if phase >= 4:
    moon = runpy.run_path(str(root/'Tools/Blackpine/moon.py'))
if phase >= 5:
    wilds = runpy.run_path(str(root/'Tools/Blackpine/wilds.py'))
if phase >= 6:
    thicket = runpy.run_path(str(root/'Tools/Blackpine/thicket.py'), init_globals={'wilds':wilds})
if phase >= 7:
    spillway = runpy.run_path(str(Path(__file__).with_name('spillway.py')))
if phase >= 8:
    remnants = runpy.run_path(str(Path(__file__).with_name('remnants.py')))
preview = phase==9 and os.environ['DREY_BLACKPINE_ACTION']=='Preview'
if phase==9:
    weather=runpy.run_path(str(root/'Tools/Blackpine/weather.py'))
    if not preview:
        falls=runpy.run_path(str(root/'Tools/Assets/Spillway/falls.py'))
trim = os.environ['DREY_BLACKPINE_ACTION'] == 'Trim'
apply = os.environ['DREY_BLACKPINE_ACTION'] != 'Verify'
plan = json.loads((root/'Docs/Blackpine/encounters.json').read_text())
check = runpy.run_path(str(Path(__file__).with_name('check.py')))['check']
world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
actors = ue.get_editor_subsystem(ue.EditorActorSubsystem)
levels = ue.get_editor_subsystem(ue.LevelEditorSubsystem)
nav = ue.NavigationSystemV1
v = ue.Vector
rng = random.Random(904)
ph = '/Game/ThirdParty/PolyHaven/'
tag = f'BlackpinePhase{phase}'
scene = json.loads((root/'Saved/Blackpine/scene.json').read_text())
loaded = {}


def at(x,y,z):
    return v(100*x,100*y,100*z)


def asset(path):
    if path not in loaded:
        loaded[path] = ue.load_asset(path)
        assert loaded[path], path
    return loaded[path]


def spawn(cls, label, p, yaw=0):
    a = actors.spawn_actor_from_class(cls,p,ue.Rotator(yaw=yaw))
    assert a, label
    a.set_actor_label(label)
    a.set_folder_path(f'Blackpine/Phase{phase}')
    a.tags = ['BlackpineGenerated',tag]
    return a


def detail(label, path, p, yaw=0, scale=1, collision=False):
    """Seat the actual rotated bounds on the surface, including off-centre vendor pivots."""
    a = spawn(ue.StaticMeshActor,label,p,yaw)
    c = a.static_mesh_component
    c.set_static_mesh(asset(path))
    if not collision:
        c.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)
    a.set_actor_scale3d(v(scale,scale,scale))
    origin,extent = a.get_actor_bounds(False)
    a.set_actor_location(a.get_actor_location()+p-origin+v(0,0,extent.z),False,True)
    return a


def surface(x,y,z):
    hit = ue.SystemLibrary.line_trace_single(world,at(x,y,z+2),at(x,y,z-5),
            ue.TraceTypeQuery.ECC_VISIBILITY,False,[],ue.DrawDebugTrace.NONE,True)
    if hit:
        result = hit.to_tuple()
        if result[7].z > .72:
            return result[5],result[7]
    return None


def forest():
    # Replace only the near stand-ins. Keep their previous transforms in scene.json.
    trees = {a.get_actor_label():a for a in actors.get_all_level_actors()
             if a.get_actor_label().startswith('Fir_')}
    assert len(trees) == len(scene['trees'])
    count = 0
    for i,(x,y,z,s,yaw) in enumerate(scene['trees']):
        distance = min(math.hypot(x,y), math.hypot(x-55,y+73), math.hypot(x-82,y-37))
        if distance > 41:
            continue
        tree = trees[f'Fir_{i:04}']
        if distance <= 25:
            mesh = ph+rng.choice(['fir_tree_01/SM_PH_Fir_A','pine_tree_01/SM_PH_Pine_A'])
        else:
            mesh = '/Game/PN_interactiveSpruceForest/Meshes/full/low/spruce_full_01_low'
        c = tree.static_mesh_component
        c.set_static_mesh(asset(mesh))
        c.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)
        s = min(s,1.1) if distance<=25 else s*1.35
        tree.set_actor_scale3d(v(s,s,s))
        tree.set_actor_location(at(x,y,z-.8),False,True)
        # Masked twig cards must not become impassable walls.
        trunk = spawn(ue.StaticMeshActor,'Trunk collision',at(x,y,z+2.5))
        trunk.static_mesh_component.set_static_mesh(asset('/Engine/BasicShapes/Cylinder'))
        trunk.set_actor_scale3d(v(.45*s,.45*s,7))
        trunk.static_mesh_component.set_visibility(False)
        trunk.set_actor_hidden_in_game(True)
        count += 1
    ue.log(f'PHASE1 replaced {count} near trees')
    snow = asset(ph+'snow_02/M_PH_snow_02')
    # Broken snowbanks follow the clearing rim and both verges. Keep bare tracks.
    points = []
    for i in range(68):
        t = rng.uniform(0,2*math.pi)
        radius = rng.uniform(13.5,21)
        x,y = radius*math.cos(t),radius*math.sin(t)
        if x < 5 or y < -15 or y > 11:
            points.append((x,y,0))
    for key in ('ridge','creek'):
        path = scene['routes'][key]
        for a,b in zip(path[1:3],path[2:4]):
            dx,dy = b[0]-a[0],b[1]-a[1]
            d = math.hypot(dx,dy)
            for j in range(24):
                t = rng.random()
                side = rng.choice([-1,1])*rng.uniform(3.9,6.2)
                points.append((a[0]+t*dx-side*dy/d,a[1]+t*dy+side*dx/d,a[2]+t*(b[2]-a[2])))
    for i,xyz in enumerate(points):
        hit = surface(*xyz)
        if not hit:
            continue
        p,normal = hit
        bank = spawn(ue.StaticMeshActor,'Thaw',p-normal*5)
        c = bank.static_mesh_component
        c.set_static_mesh(asset('/Engine/BasicShapes/Sphere'))
        c.set_material(0,snow)
        c.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)
        bank.set_actor_rotation(ue.MathLibrary.make_rot_from_z(normal),False)
        bank.set_actor_scale3d(v(rng.uniform(1,3),rng.uniform(.8,2.2),rng.uniform(.19,.49)))
        if i%3==0:
            model = rng.choice('ABC')
            detail('Fir sapling',ph+'fir_sapling/SM_PH_Sapling_'+model,
                   p-v(0,0,5),rng.uniform(0,360),rng.uniform(.7,1.5))


def mill():
    saw = '/Game/ThirdParty/Fab/Sawmill/SM_QX_'
    # Dress the collision-backed ends of the log piles and the existing gantry.
    for x,y in [(255,-62),(260,-54),(278,-21)]:
        for i in range(3):
            for side in (-1,1):
                detail('Sawn logs',saw+'LogWall_01',at(x+side*1.66,y-.37+i*.46,6.02+i*.5),180*(i%2))
    for y in [-65,-50]:
        for i in range(4):
            detail('Gantry cross tie',saw+'MetalBeam_02',at(263.4,y,7+i*3),90)
    detail('Hoist','/Game/Meshes/Crane/SM_Crane01',at(263,-57,20.43),0,.82)
    detail('Pressure vessel','/Game/Meshes/SM_Boiler_01',at(277,-59,19.3),90)
    for x,y in [(272,-46),(291,-33)]:
        detail('Switchgear','/Game/Meshes/SM_ElectricalPanel_01',at(x,y+1,6),90,.83)
    for x,y in [(263,-42),(276,-37),(288,-45)]:
        detail('Timber pallet','/Game/Meshes/SM_Pallet01',at(x,y,7.26),90,.92)


def atmosphere():
    for a in actors.get_all_level_actors():
        if a.get_actor_label() == 'Inversion':
            fog = a.get_component_by_class(ue.ExponentialHeightFogComponent)
            fog.set_editor_property('fog_density',.29)
            fog.set_editor_property('fog_height_falloff',.28)
            fog.set_editor_property('start_distance',1150)
            fog.set_editor_property('fog_inscattering_luminance',ue.LinearColor(.12,.19,.245,1))
        if a.get_actor_label() == 'Cloud fill':
            a.get_component_by_class(ue.SkyLightComponent).set_intensity(3.5)
        if a.get_actor_label() == 'Exposure':
            settings = a.get_editor_property('settings')
            settings.set_editor_property('auto_exposure_bias',-.25)
            a.set_editor_property('settings',settings)
    for b in plan['turn']['branches'].values():
        lamp = spawn(ue.PointLight,'Trail break',at(*b['subject'])+v(-135,0,280))
        c = lamp.get_component_by_class(ue.PointLightComponent)
        c.set_mobility(ue.ComponentMobility.MOVABLE)
        c.set_cast_shadows(False)
        c.set_intensity(18)
        c.set_attenuation_radius(560)
        c.set_light_color(ue.LinearColor(1,.73,.48,1))


def navigation():
    # One static nav volume covers the fork, both approaches, the yard and bridge.
    centre = at(162,-40,9)
    bounds = spawn(ue.NavMeshBoundsVolume,'Blackpine approach and mill',centre)
    _,extent = bounds.get_actor_bounds(False)
    ue.log(f'PHASE1 default nav volume extent {extent}')
    assert min(extent.x,extent.y,extent.z)>0, 'Missing brush on NavMeshBoundsVolume'
    bounds.set_actor_scale3d(v(18500/extent.x,11500/extent.y,2350/extent.z))
    bounds.set_actor_location(centre,False,True)
    actors.select_nothing()



def verify():
    check(scene)
    all_actors = actors.get_all_level_actors()
    assert len([a for a in all_actors if isinstance(a,ue.NavMeshBoundsVolume)])==1
    assert any(isinstance(a,ue.RecastNavMesh) for a in all_actors)
    starts = [a for a in all_actors if isinstance(a,ue.PlayerStart)]
    for a,pos in zip(sorted(starts,key=lambda a:a.get_actor_location().y),scene['starts']):
        assert (a.get_actor_location()-at(*pos)).length()<1
    report = {'paths':{}, 'sightlines':0, 'phaseActors':sum(a.actor_has_tag(tag) for a in all_actors)}
    assert report['phaseActors'] > {4:70,6:20,7:6,9:24}.get(phase,100)

    def path(name,start,end):
        route = nav.find_path_to_location_synchronously(world,at(*start),at(*end))
        assert route and route.is_valid() and not route.is_partial(), name+' missing or partial'
        report['paths'][name] = round(route.get_path_length()/100,2)

    for i,(start,end) in enumerate(plan['hollow']['pairs']):
        path('Flee'+str(i),start,end)
    for name,b in plan['turn']['branches'].items():
        path(name+' turn', b['subject'],b['gate'])
        path(name+' from hollow',(0,0,0),b['gate'])
        path(name+' from turn',b['subject'],b['yard'])
        path(name+' yard',b['yard'],(270,-41,6))
        # Test both shoulder and pawn sight in the actual level at every cue.
        yaw = math.radians(b['yaw'])
        forward = v(math.cos(yaw),math.sin(yaw),0)
        right = v(-forward.y,forward.x,0)
        delta = at(*b['subject'])-at(*b['gate'])
        grade = delta.z/math.hypot(delta.x,delta.y)
        for t in [0,1.4,2.4,4.4,4.8]:
            for lane in [-150,0,150]:
                p = at(*b['gate'])+right*lane+(forward+v(0,0,grade))*500*t
                for eye in (p+v(0,0,160), p+v(0,0,176)-forward*260+right*60):
                    hit = ue.SystemLibrary.line_trace_single(world,eye,at(*b['subject'])+v(0,0,24),
                            ue.TraceTypeQuery.ECC_VISIBILITY,False,starts,ue.DrawDebugTrace.NONE,True)
                    assert not hit, (name,t,lane,hit.to_tuple()[9].get_actor_label())
                    report['sightlines'] += 1
    for key in ('stacks','turbine','approaches') if phase>=7 else ('stacks','turbine'):
        for i,p in enumerate(plan['groups'][key]):
            path(key+str(i),p,(270,-41,6))
    if phase >= 2:
        extension['verify'](world, starts, plan, scene, path, report)
    if phase >= 3:
        night['verify'](all_actors,report)
    if phase >= 5:
        wilds['verify'](all_actors,report,'M_Wheelways' if phase>=6 else 'M_ForestFloor')
    if phase==9:
        weather['verify'](all_actors,report,preview)
        if not preview:
            falls['verify'](all_actors,report)
    if phase >= 8:
        remnants['verify'](all_actors,world,report)
    if phase >= 7:
        spillway['verify'](all_actors,path,report)
    if phase >= 6:
        thicket['verify'](all_actors,report)
    if phase >= 4:
        report['moon'] = moon['trim'](all_actors,False)
    ue.log(f'PHASE{phase} '+str(report))
    (out/('apply.json' if apply else 'verified.json')).write_text(json.dumps(report,indent=2))


def finish():
    ue.unregister_slate_post_tick_callback(handle)
    ue.SystemLibrary.quit_editor()


def tick(_):
    global ready, modified, task, camera
    try:
        now = time.monotonic()
        if now-start>300:
            raise TimeoutError('Blackpine editor pass')
        if now<ready:
            return
        if trim and not modified:
            if phase == 8:
                remnants['trim_lamps'](actors.get_all_level_actors())
            elif phase == 7:
                spillway['clear_camera'](actors)
            else:
                moon['trim'](actors.get_all_level_actors(),True)
            modified = True
        if apply and not modified:
            old = [a for a in actors.get_all_level_actors() if a.actor_has_tag(tag)]
            if old:
                assert actors.destroy_actors(old)
            if phase==9:
                weather['dress'](actors,spawn,asset,wilds,thicket,preview)
                if not preview:
                    falls['dress'](actors,spawn,asset)
            elif phase == 8:
                remnants['dress'](actors,spawn,asset,wilds,thicket)
            elif phase == 7:
                spillway['dress'](actors,spawn,asset,wilds['level'])
            elif phase == 6:
                thicket['dress'](actors,spawn,asset)
            elif phase == 5:
                wilds['dress'](actors,spawn,asset)
            elif phase == 4:
                moon['dress'](actors,spawn,detail,scene,asset,plan,at,night['props'])
            elif phase == 3:
                night['dress'](actors,spawn,detail,scene,asset,plan)
            elif phase == 2:
                extension['dress'](actors, spawn, detail, scene, asset)
            else:
                navigation()
                forest()
                mill()
                atmosphere()
            actors.select_nothing()
            if phase < 3 or phase in (7,8):
                ue.SystemLibrary.execute_console_command(world,'BUILDPATHS')
            modified = True
            ready = time.monotonic()+4
            return
        if nav.is_navigation_being_built(world):
            return
        if (not apply or preview) and views:
            if not camera:
                camera = actors.spawn_actor_from_class(ue.CameraActor,v(0,0,185))
                camera.get_component_by_class(ue.CameraComponent).set_field_of_view(85)
            label,p,q = views[0]
            if not task:
                if preview and label in ('DriftOff','DriftA'):
                    for a in actors.get_all_level_actors():
                        if a.get_actor_label().startswith('Wind eddy '):
                            a.static_mesh_component.set_visibility(label=='DriftA')
                if phase==7 and label=='Raised':
                    spillway['pose'](actors,68)
                camera.set_actor_location(at(*p),False,False)
                camera.set_actor_rotation(ue.MathLibrary.find_look_at_rotation(at(*p),at(*q)),False)
                task = ue.AutomationLibrary.take_high_res_screenshot(1152,648,str(out/(label+'.png')),camera=camera,delay=1.5)
            elif task.is_task_done():
                assert (out/(label+'.png')).exists()
                if phase==7 and label=='Side':
                    spillway['pose'](actors,0)
                views.pop(0)
                task = None
                ready = now+.4
            return
        verify()
        if apply and not preview:
            assert levels.save_current_level()
        ue.log(f'BLACKPINE_PHASE{phase}_OK')
        finish()
    except Exception:
        ue.log_error(traceback.format_exc())
        finish()


views = [
    ('Hollow',(-2.6,-1.9,1.76),(14,-1.9,1.76)),
    ('Ridge',(35.62,-62.64,9.57),(63.29,-75.36,11.5)),
    ('Creek',(68.18,31.24,-2.57),(94.46,46.88,-5.1)),
    ('Mill',(254,-43,8),(268,-56,12)),
    ('Bridge',(272,-32,8),(302,-39,9)),
]
if phase == 2:
    views = extension['views']
if phase >= 3:
    views = night['views']
if phase == 5:
    views = wilds['views']
if phase == 6:
    views = thicket['views']
if phase == 7:
    views = spillway['views']
if phase == 8:
    views = remnants['views']
if phase==9:
    views = ([] if preview else list(falls['views'])) + weather['views']
    if preview:
        i=next(j for j,vw in enumerate(views) if vw[0]=='DriftA')
        views.insert(i,('DriftOff',*views[i][1:]))
modified = False
task = camera = None
start = time.monotonic()
ready = start+4
ue.EditorPythonScripting.set_keep_python_script_alive(True)
handle = ue.register_slate_post_tick_callback(tick)



