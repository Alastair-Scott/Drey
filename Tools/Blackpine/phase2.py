"""Eastern Blackpine pass. Called from the shared editor/backup runner in phase1.py."""
import math
from pathlib import Path
import runpy
import unreal as ue

lab = '/Game/Laboratory/StaticMeshes/SM_'
kit = '/Game/SciFI_Lite_Assets/StaticMeshes/SM_'
spruce = '/Game/PN_interactiveSpruceForest/Meshes/full/low/spruce_full_'
v = ue.Vector
views = [
    ('Climb',(379,-56,12.4),(390,-78,16.3)),
    ('Gate',(505,-157,37.8),(520,-162,39.5)),
    ('Archive',(522,-162,37.9),(539,-164,38.2)),
    ('Service',(545,-162,38),(550,-151,38.8)),
    ('Freight',(620,34,9.5),(625,65,9.5)),
    ('Breach',(620,71,9),(620,99,9)),
]


def at(x,y,z):
    return v(100*x,100*y,100*z)


def dress(actors,spawn,detail,scene,asset):
    existing = actors.get_all_level_actors()
    # The inlaid lights at the south rim are visual trim, not a step for the boss.
    beacons, = [a for a in existing if a.get_actor_label()=='Beacons']
    beacons.static_mesh_component.set_collision_profile_name('NoCollision')
    volume, = [a for a in existing if isinstance(a,ue.NavMeshBoundsVolume)]
    assert volume.actor_has_tag('BlackpinePhase1')
    volume.set_actor_label('Blackpine valley navigation')
    volume.set_actor_location(at(327,-41,18),False,True)
    volume.set_actor_scale3d(v(351,162,35))

    def solid(label,path,x,y,z,yaw=0):
        obj = detail(label,path,at(x,y,z),yaw)
        centre,extent = obj.get_actor_bounds(False)
        block = spawn(ue.StaticMeshActor,label+' collision',centre)
        block.static_mesh_component.set_static_mesh(asset('/Engine/BasicShapes/Cube'))
        block.set_actor_scale3d(extent*.019)
        block.static_mesh_component.set_visibility(False)
        block.set_actor_hidden_in_game(True)

    # Leave the east bank, switchbacks and southern breach free of collision proxies.
    trees = {a.get_actor_label():a for a in existing if a.get_actor_label().startswith('Fir_')}
    for i,(x,y,z,s,yaw) in enumerate(scene['trees']):
        if x < 334 or min(math.hypot(x-u,y-w) for u,w,_ in
                          scene['routes']['bridge']+scene['routes']['freight']) > 54:
            continue
        tree = trees[f'Fir_{i:04}']
        tree.static_mesh_component.set_static_mesh(asset(spruce+('01_low' if i%3 else '02_low')))
        tree.static_mesh_component.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)
        tree.set_actor_scale3d(v(s,s,s)*1.5)
        tree.set_actor_location(at(x,y,z-1.2),False,True)
        trunk = spawn(ue.StaticMeshActor,'Eastern trunk',at(x,y,z+2.5))
        trunk.static_mesh_component.set_static_mesh(asset('/Engine/BasicShapes/Cylinder'))
        trunk.set_actor_scale3d(v(.55*s,.55*s,7))
        trunk.static_mesh_component.set_visibility(False)
        trunk.set_actor_hidden_in_game(True)

    # Dishes on the roof, machinery in the blind recesses, and sagging conduits overhead.
    detail('Uplink',kit+'Satelite_03',at(530,-157,43.35),135)
    detail('Backup uplink',kit+'Satelite_02',at(550,-156,43.35),155)
    solid('Station freight',kit+'Containers_01',511,-174,36,0)
    solid('Station freight',kit+'Containers_01',512,-150,36,90)
    for y in (-171,-153):
        detail('Air intake',lab+'Ventilation',at(519.02,y,38.35),180)
        detail('Outside sensor',lab+'sensor',at(518.9,y,40.5),180)
    for x in (522,552):
        for y in (-169,-155):
            solid('Specimen controls',lab+'control_panel',x,y,36.07,0 if x==522 else 180)
            detail('Instrument',lab+'laptop',at(x,y,37.41),0 if x==522 else 180)
    for x in (524,532,540,548):
        for y in (-166.7,-157.3):
            detail('Hanging loom',lab+'wires',at(x,y,40.88),90)
    for y in (-160,-164):
        for i in range(11):
            detail('Coolant main',kit+'Pipe_Straight_3m_02',at(521.7+i*3,y,41.58))
    for x in (528,534,540,546):
        for y in (-170.9,-153.1):
            detail('Sample canisters',kit+'GasTankHolder_01',at(x,y,36.07),90)
    for y in (-159.3,-164.7):
        detail('Interlock',lab+'switch',at(518.43,y,37.1),180)
    for x in (526,542):
        for y in (-172.58,-151.42):
            detail('Air intake',lab+'Ventilation',at(x,y,39.3),90)
    # Keep the extraction centre, beacon and cardinal entrances open.
    for x,y,yaw in [(595,46,-48),(644,85,-53),(605,98,25),(648,41,46)]:
        solid('Cargo hold',kit+'Containers_01',x,y,7,yaw)
    for i in range(16):
        if i%4:
            angle = i*math.pi/8
            detail('Crash rail',kit+'Fence_01',at(620+26*math.cos(angle),65+26*math.sin(angle),8.49),
                   i*22.5+90)
    for x,y in [(602,65),(610,48),(630,83),(638,65)]:
        detail('Pad equipment',kit+'GasTankHolder_01',at(x,y,8.38))

    # Broken lighting down the outer aisles, readable cold light over the core and exit.
    for a in existing:
        if not isinstance(a,ue.PointLight):
            continue
        pos = a.get_actor_location()
        if 51900 <= pos.x <= 55400 and -17300 <= pos.y <= -15100 and pos.z > 4100:
            c = a.get_component_by_class(ue.PointLightComponent)
            c.set_intensity(7 if pos.y < -16000 else 3)
    for x,y,z,power in [(519,-165,39,42),(528,-168,38,64),(536,-155,38,48),(548,-167,39,75),
                        (552,-148,38,55),(612,48,10,105),(640,76,10,135)]:
        lamp = spawn(ue.PointLight,'Emergency wash',at(x,y,z))
        c = lamp.get_component_by_class(ue.PointLightComponent)
        c.set_mobility(ue.ComponentMobility.MOVABLE)
        c.set_cast_shadows(False)
        c.set_light_color(ue.LinearColor(1,.014,.004,1))
        c.set_intensity(power)
        c.set_attenuation_radius(720)
    for x,y,z,r in [(399,-94,16,26),(498,-152,34,19),(584,-70,22,27),
                    (602,86,5,22),(640,86,5,22),(620,107,6,21)]:
        fog = spawn(ue.LocalFogVolume,'Valley mist',at(x,y,z))
        fog.set_actor_scale3d(v(r/5,r/5,r/5))
        c = fog.get_component_by_class(ue.LocalFogVolumeComponent)
        c.set_editor_property('radial_fog_extinction',.36)
        c.set_editor_property('height_fog_extinction',.9)
        c.set_editor_property('fog_albedo',ue.LinearColor(.41,.53,.64,1))



def verify(world,starts,plan,scene,path,report):
    trace = (ue.TraceTypeQuery.ECC_VISIBILITY,False,starts,ue.DrawDebugTrace.NONE,True)
    points = {'Relay_A':(270,-46,7.1),'Relay_B':(289,-33,7.1),'ArchiveCore':(537,-164,37.17),
              'Beacon':(629.5,65,8.19),'Shuttle':(620,65,8.22)}
    for key in ('Relay_A','Relay_B'):
        x,y,_=scene['markers'][key]
        points[key]=(x-1.08,y,7.1)
    report['interactionCm'] = {}
    for name,xyz in points.items():
        p = at(*xyz)
        target = at(*scene['markers'][name])
        dist = (p-target).length()
        assert dist <= 250 and not ue.SystemLibrary.capsule_trace_single(world,p,p+v(0,0,2),42,96,*trace), name
        assert not ue.SystemLibrary.line_trace_single(world,p+v(0,0,64),target,*trace), name+' occluded'
        report['interactionCm'][name] = round(dist,1)
    core = (537,-164,36.07)
    exit_door = (550,-151,36.07)
    centre = (620,65,7.12)
    path('Mill to station',(*points['Relay_B'][:2],6),core)
    path('Service exit',core,exit_door)
    path('Descent',exit_door,(629.5,65,7.1))
    path('Boarding',(629.5,65,7.1),centre)
    path('Breach',(620,99,7),centre)
    for group,to in [('climb',(370.93,-42.11,8.12)),('archive',core),('service',exit_door),
                     ('west',centre),('east',centre),('north',centre)]:
        for i,feet in enumerate(plan['groups'][group]):
            path(group+str(i),feet,to)
    report['heavyClearance'] = []
    checks = runpy.run_path(str(Path(__file__).with_name('clearance.py')))
    for name,kind,feet in checks['heavy_sites'](plan,scene):
        r,h = checks['capsules'][kind]
        point = at(*feet)
        ground = ue.SystemLibrary.line_trace_single(world,point+v(0,0,165),point-v(0,0,250),*trace)
        assert ground, name
        p = ground.to_tuple()[5]+v(0,0,h+4)
        hit = ue.SystemLibrary.capsule_trace_single(world,p,p+v(0,0,3),r,h,*trace)
        assert not hit, (name,hit.to_tuple()[9].get_actor_label())
        if name=='breach':
            # Allow the small step from the approach onto the pad deck.
            p = point+v(0,0,h+12)
            hit = ue.SystemLibrary.capsule_trace_single(world,p,p+v(0,-1200,14),r,h,*trace)
            assert not hit, (name,hit.to_tuple()[9].get_actor_label())
        report['heavyClearance'].append(name)
