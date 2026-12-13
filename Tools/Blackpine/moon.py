"""Backlight the two turn lanes and reveal spruce silhouettes without lifting the player camera."""
import math
import random
import unreal as ue


POINT_SCATTER = .03
SHAFT_SCATTER = .645
BANKS = [
        (33,-4,12,23,1),(44,23,8,24,.72),(27,-39,11,20,.76),
        (74,-85,19,19,1.12),(103,-103,21,25,.73),(103,54,4,19,1.06),
        (139,53,5,25,.68),(170,-130,28,26,.72),(203,39,3,26,.68),
        (231,-91,22,24,.65),(408,-96,23,22,.63),(487,-143,40,22,.64),
        (584,-69,28,20,.77),(596,113,21,22,.82),(622,114,23,25,1.08),
        (647,111,20,20,.82),(658,61,16,22,.71),(588,53,17,18,.64)]


def emission(strength):
    return ue.LinearColor(.0104*strength,.027*strength,.043*strength,1)


def trim(actors,write):
    counts = {'canopy':0,'shafts':0,'mist':0}
    # These three unshaded fills should illuminate surfaces without a visible fog source.
    fills = {}
    for a in actors:
        if isinstance(a,ue.PointLight):
            label = a.get_actor_label()
            trail = label.startswith('Trail break')
            pad = label.startswith('Work light') and (a.get_actor_location()-ue.Vector(62000,9400,1400)).length()<1
            if trail or pad:
                c = a.get_component_by_class(ue.PointLightComponent)
                power = c.get_editor_property('intensity')
                assert abs(power-(95 if trail else 350))<.01, (label,power)
                if write and c.get_editor_property('volumetric_scattering_intensity') != 0:
                    c.set_editor_property('volumetric_scattering_intensity',0.0)
                assert c.get_editor_property('volumetric_scattering_intensity') == 0
                assert c.get_editor_property('intensity') == power
                fills[label+' '+a.get_name()] = power
        if not a.actor_has_tag('BlackpinePhase4'):
            continue
        if isinstance(a,ue.LocalFogVolume):
            p = a.get_actor_location()
            strength, = [k for x,y,z,r,k in BANKS if (p-ue.Vector(100*x,100*y,100*z)).length()<1]
            c = a.get_component_by_class(ue.LocalFogVolumeComponent)
            if write and abs(c.get_editor_property('fog_emissive').b-.043*strength)>.00001:
                c.set_editor_property('fog_emissive',emission(strength))
            assert abs(c.get_editor_property('fog_emissive').b-.043*strength)<.00001
            counts['mist'] += 1
        elif isinstance(a,(ue.SpotLight,ue.PointLight)):
            is_spot = isinstance(a,ue.SpotLight)
            c = a.get_component_by_class(ue.PointLightComponent)
            value = SHAFT_SCATTER if is_spot else POINT_SCATTER
            if write and abs(c.get_editor_property('volumetric_scattering_intensity')-value)>.00001:
                c.set_editor_property('volumetric_scattering_intensity',value)
            assert abs(c.get_editor_property('volumetric_scattering_intensity')-value)<.00001
            counts['shafts' if is_spot else 'canopy'] += 1
    assert counts==dict(canopy=19,shafts=12,mist=18),counts
    assert sorted(fills.values()) == [95,95,350], fills
    counts['surfaceOnlyCd'] = fills
    return counts


def dress(actors,spawn,detail,scene,asset,plan,at,props):
    rng = random.Random(1709)
    V = ue.Vector
    C = ue.LinearColor
    moon = C(.34,.63,1,1)
    existing = actors.get_all_level_actors()
    labels = {a.get_actor_label():a for a in existing}
    assert labels['Valley'].static_mesh_component.get_material(0).get_name()=='M_RainGround'
    key = labels['First light'].get_component_by_class(ue.DirectionalLightComponent)
    key.set_intensity(1.25)
    props(key,volumetric_scattering_intensity=1.65,specular_scale=.42)
    sky = labels['Cloud fill'].get_component_by_class(ue.SkyLightComponent)
    sky.set_intensity(1.55)
    fog = labels['Inversion'].get_component_by_class(ue.ExponentialHeightFogComponent)
    props(fog,fog_inscattering_luminance=C(.04,.095,.155,1))
    for a in existing:
        if a.get_actor_label().startswith('Trail break'):
            c = a.get_component_by_class(ue.PointLightComponent)
            c.set_intensity(95)
            c.set_light_color(C(.51,.74,1,1))

    def pool(x,y,z,power,r):
        light = spawn(ue.PointLight,'Canopy bounce',at(x,y,z))
        c = light.get_component_by_class(ue.PointLightComponent)
        c.set_mobility(ue.ComponentMobility.MOVABLE)
        c.set_cast_shadows(False)
        props(c,intensity_units=ue.LightUnits.CANDELAS,source_radius=120,specular_scale=.13,
              volumetric_scattering_intensity=POINT_SCATTER)
        c.set_light_color(moon)
        c.set_attenuation_radius(100*r)
        c.set_intensity(power)

    def shaft(x,y,z,dx,dy,power,cone):
        target = at(x,y,z)
        origin = at(x+dx,y+dy,z+23)
        lamp = spawn(ue.SpotLight,'Moon shaft',origin)
        lamp.set_actor_rotation(ue.MathLibrary.find_look_at_rotation(origin,target),False)
        c = lamp.get_component_by_class(ue.SpotLightComponent)
        c.set_mobility(ue.ComponentMobility.MOVABLE)
        c.set_cast_shadows(False)
        props(c,intensity_units=ue.LightUnits.CANDELAS,inner_cone_angle=cone*.24,outer_cone_angle=cone,
              volumetric_scattering_intensity=SHAFT_SCATTER,specular_scale=.19,source_radius=62)
        c.set_light_color(C(.41,.7,1,1))
        c.set_attenuation_radius(4250)
        c.set_intensity(power)

    # Sources above the tree line share a slant. Catch the backs of the animals on both trails.
    for x,y,z,power,cone in [(10,2,.2,1900,15),(16,-12,1,1300,8),(34,12,1,1350,9),
                             (45,-67,9,1250,10),(63,-75,11,2650,12),(93,47,-5,2600,12),
                             (74,31,-4,1150,8),(155,-131,20,1850,14),(175,47,-4,1700,11),
                             (617,91,8,3200,13),(626,85,8,1700,7),(610,58,7,1350,13)]:
        shaft(x,y,z,11,14,power,cone)
    for b in plan['turn']['branches'].values():
        x,y,z = b['subject']
        angle = math.radians(b['yaw'])
        pool(x+3*math.cos(angle),y+3*math.sin(angle),z+2.7,160,10)
    for p in [(21,-4,9,630,24),(26,18,13,485,24),(32,-44,12,435,25),
              (58,-85,19,680,23),(83,53,5,560,26),(112,46,4,420,22),
              (122,-116,29,470,24),(198,-126,27,420,22),(218,31,3,370,23),
              (403,-92,24,460,25),(477,-136,39,370,21),(582,-73,32,465,26),
              (600,99,17,920,28),(640,105,18,960,27),(620,108,23,1040,28),
              (619,81,14,260,18),(647,52,19,490,21)]:
        pool(*p)

    # Layer luminous blue air behind dark foreground crowns. Keep near-field contrast.
    for x,y,z,r,strength in BANKS:
        bank = spawn(ue.LocalFogVolume,'Moon mist',at(x,y,z))
        bank.set_actor_scale3d(V(r/5,r/5,r/5))
        props(bank.get_component_by_class(ue.LocalFogVolumeComponent),
              radial_fog_extinction=.9,height_fog_extinction=.14,fog_start_distance=1100,
              fog_albedo=C(.36,.58,.78,1),fog_emissive=emission(strength))

    trim(actors.get_all_level_actors(),True)

    # Seat two uneven bands outside the pad and its navigable southern lane.
    mesh = '/Game/PN_interactiveSpruceForest/Meshes/full/low/spruce_full_0'
    world = ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    for j in range(65):
        x = 583 + (j%33)*2.3 + rng.uniform(-.8,.8)
        y = (105 if j<33 else 112) + rng.uniform(-2.5,2.5)
        if abs(x-620)<5 and y<108:
            continue
        hit = ue.SystemLibrary.line_trace_single(world,at(x,y,62),at(x,y,2),ue.TraceTypeQuery.ECC_VISIBILITY,
                                                False,[],ue.DrawDebugTrace.NONE,True)
        if not hit or hit.to_tuple()[5].z>3000:
            continue
        p = hit.to_tuple()[5]
        tree = spawn(ue.StaticMeshActor,'South stand',p-V(0,0,115),rng.uniform(0,360))
        c = tree.static_mesh_component
        c.set_static_mesh(asset(mesh+str(1+j%2)+'_low'))
        c.set_collision_enabled(ue.CollisionEnabled.NO_COLLISION)
        s = rng.uniform(.53,1.05) if j<33 else rng.uniform(.94,1.51)
        tree.set_actor_scale3d(V(s,s,s))
