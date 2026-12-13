"""Phase 8. Replace baked trail furniture, including its collision and signal mesh."""
from pathlib import Path
import json
import unreal as ue

out=Path(__file__).resolve().parents[2]/'Saved/Blackpine/Phase8'
dest='/Game/Blackpine/Remnants'
retired=json.loads((out/'retired.json').read_text())
plan=json.loads((out/'runs.json').read_text())
fence='/Game/ThirdParty/PolyHaven/Remnants/SM_Fence_'
base='Ind_Ware_Light_Bulkhead_Metal_Caged_01'
lamp='/Game/DerelictCorridor/Assets/Fab/Megascans/3D/'+base+'/SM_'+base+'_'
fixtures={'Dark':lamp+'A','Live':lamp+'B'}
replace={'HollowAndTrails':'SM_DropZone','SpillwayMill':'SM_MillYard','Station09':'SM_ArchiveStation',
         'FreightPad':'SM_FreightDeck','Beacons':'SM_FacilityLights'}
remove=['Sign '+name for name in retired['signs']]+['Trail furniture','Lamp_04','Lamp_05']
light_tag='Blackpine.FaultyLamp'
bulb_tag='Blackpine.FaultyEmitter'
V,C=ue.Vector,ue.LinearColor


def at(x,y,z):
    return V(x*100,y*100,z*100)


def glass_material(wilds):
    g=wilds['Graph']('M_CagedGlass',dest)
    wilds['props'](g.m,used_with_nanite=True,two_sided=True)
    power=g.node('ScalarParameter',-490,170,parameter_name='Power',default_value=1.)
    g.feed('BASE_COLOR',g.node('Constant3Vector',-270,-140,constant=C(.36,.245,.127,1)))
    g.feed('ROUGHNESS',g.node('Constant',-270,-55,r=.32))
    g.feed('EMISSIVE_COLOR',g.code(-235,145,3,'Filament','return float3(12.,3.75,.58)*P;',P=power))
    return g.save()


def trim_lamps(all_actors):
    # Use the original cage material on the conventional mesh, including the unlit variant.
    labels={a.get_actor_label():a for a in all_actors if a.actor_has_tag('BlackpinePhase8')}
    for run in plan['runs']:
        for i,(kind,*_) in enumerate(run['objects']):
            if kind in fixtures:
                c=labels[f"{run['name']} {kind} {i}"].static_mesh_component
                assert c.static_mesh.get_path_name().split('.')[0]==fixtures[kind]
                c.set_editor_property('disallow_nanite',True)


def dress(actors,spawn,asset,wilds,thicket):
    level=wilds['level']
    labels={a.get_actor_label():a for a in actors.get_all_level_actors()}
    old=[labels[key] for key in remove if key in labels]
    if old:
        assert actors.destroy_actors(old)
    def install(name,material,visual):
        package=out.parents[2]/'Content/Blackpine/Remnants'/(name+'.uasset')
        if package.exists() and package.stat().st_mtime>(out/(name+'.fbx')).stat().st_mtime:
            return asset(dest+'/'+name)
        mesh=level['import_mesh'](name,out,dest,visual)
        mesh.set_material(0,material)
        assert ue.EditorAssetLibrary.save_loaded_asset(mesh,only_if_is_dirty=False)
        return mesh

    for label,name in replace.items():
        c=labels[label].static_mesh_component
        mat=c.get_material(0)
        c.set_static_mesh(install(name,mat,label=='Beacons'))
        c.set_material(0,mat)
        c.set_visibility(True)
        if label!='Beacons':
            c.set_cast_shadow(True)
    steel=labels['SpillwayMill'].static_mesh_component.get_material(0)
    # The editor enables these flags in memory. Persist both local materials for cooked Nanite meshes.
    for material in (steel,labels['Beacons'].static_mesh_component.get_material(0)):
        if material.get_name() in ('M_Signal','M_RainSteel'):
            material.set_editor_property('used_with_nanite',True)
            assert ue.EditorAssetLibrary.save_loaded_asset(material,only_if_is_dirty=False)
    cables=spawn(ue.StaticMeshActor,'Slack cables',V(0,0,0)).static_mesh_component
    cables.set_static_mesh(install('SM_LooseFeeds',steel,True))
    cables.set_collision_profile_name('NoCollision')
    glass=glass_material(wilds)
    props={key:asset(fence+key) for key in ('Sag','Torn','Post')}
    props.update({kind:asset(path) for kind,path in fixtures.items()})

    def light(label,p,power,radius,moon=False):
        a=spawn(ue.PointLight,label,at(*p))
        c=a.get_component_by_class(ue.PointLightComponent)
        c.set_mobility(ue.ComponentMobility.MOVABLE)
        c.set_cast_shadows(False)
        wilds['props'](c,intensity_units=ue.LightUnits.CANDELAS,source_radius=55 if moon else 8,
                       specular_scale=.4 if moon else .8,volumetric_scattering_intensity=0 if moon else .08,
                       max_draw_distance=6900,max_distance_fade_range=1500)
        c.set_light_color(C(.28,.56,1,1) if moon else C(1,.225,.039,1))
        c.set_intensity(power)
        c.set_attenuation_radius(radius*100)
        return a

    # Blue reflections on each set of wheel ruts, no point sources visible in the mist.
    for x,y,z,power,r in [(12,-9,4.9,98,10),(15,4,4.4,89,10),(162,-131,25,112,12),
                          (408,-93,23,115,13),(473,-137,36,100,12),(589,-41,25,111,13)]:
        light('Moon through the trees',(x,y,z),power,r,True)
    for run in plan['runs']:
        key=run['name']
        for i,(kind,xyz,rot,k) in enumerate(run['objects']):
            actor=spawn(ue.StaticMeshActor,f'{key} {kind} {i}',at(*xyz))
            actor.set_actor_rotation(ue.Rotator(pitch=rot[0],yaw=rot[1],roll=rot[2]),False)
            actor.set_actor_scale3d(V(k,k,k))
            c=actor.static_mesh_component
            c.set_collision_profile_name('NoCollision')
            if kind in fixtures:
                c.set_editor_property('disallow_nanite',True)
            c.set_static_mesh(props[kind])
            c.set_editor_property('ld_max_draw_distance',9200.)
            if kind=='Live':
                assert c.get_num_materials()==2
                c.set_material(1,glass)
                point=light(key+' light',run['light'],run['cd'],7 if run['state'].islower() else 11)
                if run['state'].lower()=='fault':
                    point.tags=list(point.tags)+[light_tag]
                    actor.tags=list(actor.tags)+[bulb_tag]
    def growth_actor(cls,name,p):
        return spawn(cls,name.replace('Woodland ','Fence line '),p)
    for kind,rows in plan['growth'].items():
        thicket['instance_layer'](growth_actor,asset,kind,rows)


def verify(all_actors,world,report):
    labels={a.get_actor_label():a for a in all_actors}
    assert not set(labels).intersection(remove)
    assert all('Sign '+text in labels for text in ('A','B','STATION    09','09','EXIT   /   PAD'))
    for label,name in replace.items():
        c=labels[label].static_mesh_component
        proxy=label=='SpillwayMill' and 'Open headworks' in labels
        assert c.static_mesh.get_name()==name and c.get_editor_property('visible')!=proxy,label
    # Probe the top 4 cm of each former 1.30 m post, above the 1.26 m supply crate lid.
    ignores=[a for a in all_actors if a.get_actor_label() in ('Outcrops','Valley')]
    for x,y,z in list(retired['signs'].values())+retired['posts']:
        hit=ue.SystemLibrary.line_trace_single(world,at(x-.35,y,z+1.28),at(x+.35,y,z+1.28),
                    ue.TraceTypeQuery.ECC_VISIBILITY,False,ignores,ue.DrawDebugTrace.NONE,True)
        if hit:
            old=hit.to_tuple()[9].get_actor_label()
            assert old not in replace,(old,x,y,z)
    for actor in all_actors:
        if actor.actor_has_tag('BlackpinePhase8'):
            for c in actor.get_components_by_class(ue.StaticMeshComponent):
                assert c.get_collision_enabled()==ue.CollisionEnabled.NO_COLLISION,actor.get_actor_label()
    # Report existing blockers at three off-trail spawn probes separately from the post test.
    for xyz in [(165,-136,20),(168.98,42.76,-5.62),(219.15,29.88,-3.14)]:
        pos=at(*xyz)
        for height in (98,119,150,215):
            p=pos+V(0,0,height)
            hits=ue.SystemLibrary.capsule_trace_multi_by_profile(world,p,p+V(0,0,1),42,96,'Pawn',
                          False,[],ue.DrawDebugTrace.NONE,True)
            blockers=[]
            for hit in hits or []:
                info=hit.to_tuple()
                if info[0]:
                    owner=info[9]
                    blockers.append((owner.get_actor_label(),str(info[7]),str(info[5])))
                    assert not owner.actor_has_tag('BlackpinePhase8')
            ue.log(f'Blackpine clearance {xyz} +{height} cm {blockers}')
    counts={}
    for run in plan['runs']:
        for i,(kind,xyz,rot,k) in enumerate(run['objects']):
            a=labels[f"{run['name']} {kind} {i}"]
            assert (a.get_actor_location()-at(*xyz)).length()<.2
            counts[kind]=counts.get(kind,0)+1
            if kind in fixtures:
                c=a.static_mesh_component
                assert c.static_mesh.get_path_name().split('.')[0]==fixtures[kind]
                assert c.get_editor_property('disallow_nanite'),a.get_actor_label()
                assert c.get_material(0).get_name()=='MI_'+base
            if kind=='Live':
                assert a.static_mesh_component.get_material(1).get_name()=='M_CagedGlass'
                point=labels[run['name']+' light']
                assert (point.get_actor_location()-at(*run['light'])).length()<.2
                assert (a.get_actor_location()-point.get_actor_location()).length()<25
                assert point.get_component_by_class(ue.PointLightComponent).get_editor_property('mobility')==ue.ComponentMobility.MOVABLE
                assert point.actor_has_tag(light_tag)==a.actor_has_tag(bulb_tag)==(run['state'].lower()=='fault')
    assert sum(a.actor_has_tag(light_tag) for a in all_actors)==sum(a.actor_has_tag(bulb_tag) for a in all_actors)==5
    for kind,rows in plan['growth'].items():
        c=labels['Fence line '+kind].get_component_by_class(ue.HierarchicalInstancedStaticMeshComponent)
        assert c.get_instance_count()==len(rows)
    assert counts['Live']==22 and counts['Dark']==14
    report['remnants']=dict(fallbackCages=counts['Live']+counts['Dark'],retiredSigns=len(retired['signs']),retiredPosts=len(retired['posts']),meshes=counts,
                             units=len(plan['runs']),faults=5,plants=sum(map(len,plan['growth'].values())))


views=[('CageLive',(149.07,-131.45,21.49),(148.78,-131.81,21.45)),
       ('CageDead',(130,-122.18,21.07),(130.25,-121.79,21.01)),
       ('Fork',(4.3,-.6,1.72),(17,-2,1.45)),
       ('RidgeTurn',(35.62,-62.64,9.57),(63.29,-75.36,11.05)),
       ('CreekTurn',(68.18,31.24,-2.57),(94.46,46.88,-5.59)),
       ('Mill',(255,-39,7.72),(279,-35,8)),('Station',(502,-159,37.7),(521,-162,39)),
       ('Pad',(620,23,8.73),(620,64,9))]
for run in plan['runs']:
    if run['name'] in ('Ridge50','Ridge151','Ridge213','Ridge321','Creek134','Creek189','Creek244','Climb144','Freight55','Freight101'):
        views.append((run['name'],*run['camera']))
